using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using SupplierOrders.Api.Infrastructure;

namespace SupplierOrders.Api.Tests;

/// <summary>
/// End-to-end tests over HTTP. Each test gets its own in-memory database
/// seeded from task_data.json, so tests can't affect each other.
/// </summary>
public sealed class OrdersApiTests : IDisposable
{
    private readonly WebApplicationFactory<Program> _factory;
    private readonly HttpClient _client;

    public OrdersApiTests()
    {
        _factory = new WebApplicationFactory<Program>().WithWebHostBuilder(builder =>
            builder.UseSetting("ConnectionStrings:Orders",
                $"Data Source=tests-{Guid.NewGuid():N};Mode=Memory;Cache=Shared"));
        _client = _factory.CreateClient();
    }

    public void Dispose()
    {
        _client.Dispose();
        _factory.Dispose();
    }

    // ---- GET /api/orders ----------------------------------------------------

    [Fact]
    public async Task GetOrders_FiltersByStatusAndSupplier()
    {
        var page = await GetJson("/api/orders?status=open&supplier_id=4");

        Assert.Equal(new[] { 110, 112 }, Ids(page));
        Assert.Equal(2, page.GetProperty("total_count").GetInt32());
        Assert.Equal("Delta Electronics", page.GetProperty("items")[0].GetProperty("supplier_name").GetString());
    }

    [Fact]
    public async Task GetOrders_ReturnsRequestedPage()
    {
        var page = await GetJson("/api/orders?page=2&page_size=5");

        Assert.Equal(new[] { 106, 107, 108, 109, 110 }, Ids(page));
        Assert.Equal(12, page.GetProperty("total_count").GetInt32());
        Assert.Equal(3, page.GetProperty("total_pages").GetInt32());
    }

    [Fact]
    public async Task GetOrders_PageBeyondLastPage_ReturnsEmptyItems()
    {
        var page = await GetJson("/api/orders?page=2147483647&page_size=100");

        Assert.Empty(Ids(page));
        Assert.Equal(12, page.GetProperty("total_count").GetInt32());
    }

    [Theory]
    [InlineData("status=shipped", "status")]
    [InlineData("status=1", "status")]
    [InlineData("page=0", "page")]
    [InlineData("page=abc", "page")]
    [InlineData("page_size=101", "page_size")]
    [InlineData("supplier_id=abc", "supplier_id")]
    public async Task GetOrders_InvalidQuery_Returns400ForThatField(string queryString, string field)
    {
        var response = await _client.GetAsync($"/api/orders?{queryString}");

        var errors = (await AssertProblem(response, HttpStatusCode.BadRequest)).GetProperty("errors");
        Assert.True(errors.TryGetProperty(field, out _), $"expected an error for '{field}', got {errors}");
    }

    // ---- POST /api/orders/{id}/deliver --------------------------------------

    [Fact]
    public async Task Deliver_OpenOrder_MarksItDelivered()
    {
        var response = await Deliver(103, "2026-11-25");

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        var order = await response.Content.ReadFromJsonAsync<JsonElement>();
        Assert.Equal("delivered", order.GetProperty("status").GetString());
        Assert.Equal("2026-11-25", order.GetProperty("delivered_date").GetString());

        var open = await GetJson("/api/orders?status=open");
        Assert.DoesNotContain(103, Ids(open));
    }

    [Theory]
    [InlineData(101)] // delivered
    [InlineData(106)] // cancelled
    public async Task Deliver_OrderThatIsNotOpen_Returns409(int orderId)
    {
        var response = await Deliver(orderId, "2026-11-25");

        var problem = await AssertProblem(response, HttpStatusCode.Conflict);
        Assert.Contains("only open orders", problem.GetProperty("detail").GetString());
    }

    [Fact]
    public async Task Deliver_DateBeforeOrderDate_Returns400()
    {
        var response = await Deliver(103, "2026-10-31"); // ordered 2026-11-01

        var problem = await AssertProblem(response, HttpStatusCode.BadRequest);
        Assert.Contains("cannot be before order_date", problem.GetProperty("detail").GetString());
    }

    [Fact]
    public async Task Deliver_UnknownOrder_Returns404()
    {
        var response = await Deliver(999, "2026-11-25");

        var problem = await AssertProblem(response, HttpStatusCode.NotFound);
        Assert.Contains("999 was not found", problem.GetProperty("detail").GetString());
    }

    [Fact]
    public async Task Deliver_NonNumericId_Returns400()
    {
        var response = await _client.PostAsJsonAsync("/api/orders/abc/deliver", new { delivered_date = "2026-11-25" });

        await AssertProblem(response, HttpStatusCode.BadRequest);
    }

    [Theory]
    [InlineData("{}")]
    [InlineData("""{ "delivered_date": null }""")]
    [InlineData("""{ "delivered_date": "25/11/2026" }""")]
    [InlineData("""{ "delivered_date": "2026-02-30" }""")]
    public async Task Deliver_MissingOrMalformedDate_Returns400(string body)
    {
        var response = await _client.PostAsync("/api/orders/103/deliver",
            new StringContent(body, System.Text.Encoding.UTF8, "application/json"));

        var problem = await AssertProblem(response, HttpStatusCode.BadRequest);
        Assert.Contains("YYYY-MM-DD", problem.GetProperty("errors").ToString());
    }

    [Fact]
    public async Task UnknownRoute_Returns404ProblemDetails()
    {
        var response = await _client.GetAsync("/api/does-not-exist");

        await AssertProblem(response, HttpStatusCode.NotFound);
    }

    [Fact]
    public async Task Deliver_ConcurrentUpdate_SecondSaveIsRejected()
    {
        // Two requests read order 103 while it is still open.
        using var scope1 = _factory.Services.CreateScope();
        using var scope2 = _factory.Services.CreateScope();
        var db1 = scope1.ServiceProvider.GetRequiredService<AppDbContext>();
        var db2 = scope2.ServiceProvider.GetRequiredService<AppDbContext>();
        var first = await db1.Orders.SingleAsync(o => o.Id == 103);
        var second = await db2.Orders.SingleAsync(o => o.Id == 103);

        Assert.Null(first.Deliver(new DateOnly(2026, 11, 25)));
        Assert.Null(second.Deliver(new DateOnly(2026, 11, 26)));

        await db1.SaveChangesAsync();
        await Assert.ThrowsAsync<DbUpdateConcurrencyException>(() => db2.SaveChangesAsync());
    }

    // ---- helpers -------------------------------------------------------------

    private async Task<JsonElement> GetJson(string url)
    {
        var response = await _client.GetAsync(url);
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        return await response.Content.ReadFromJsonAsync<JsonElement>();
    }

    private Task<HttpResponseMessage> Deliver(int orderId, string date) =>
        _client.PostAsJsonAsync($"/api/orders/{orderId}/deliver", new { delivered_date = date });

    private static int[] Ids(JsonElement page) =>
        page.GetProperty("items").EnumerateArray().Select(o => o.GetProperty("id").GetInt32()).ToArray();

    /// <summary>Asserts a ProblemDetails response with the expected status and returns its body.</summary>
    private static async Task<JsonElement> AssertProblem(HttpResponseMessage response, HttpStatusCode expected)
    {
        Assert.Equal(expected, response.StatusCode);
        Assert.Equal("application/problem+json", response.Content.Headers.ContentType?.MediaType);
        var body = JsonDocument.Parse(await response.Content.ReadAsStringAsync()).RootElement;
        Assert.Equal((int)expected, body.GetProperty("status").GetInt32());
        return body;
    }
}
