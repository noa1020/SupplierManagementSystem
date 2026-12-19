using System.Text.Json;
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using SupplierOrders.Api.Domain;

namespace SupplierOrders.Api.Infrastructure;

public static class DatabaseSetup
{
    public static IServiceCollection AddOrdersDatabase(this IServiceCollection services)
    {
        // An in-memory SQLite database exists only while a connection to it is open,
        // so one connection is kept open for the lifetime of the app.
        services.AddSingleton(sp => OpenConnection(sp.GetRequiredService<IConfiguration>()));
        services.AddDbContext<AppDbContext>((sp, options) =>
            options.UseSqlite(sp.GetRequiredService<IConfiguration>().GetConnectionString("Orders")));
        return services;
    }

    /// <summary>Creates the schema and loads suppliers and orders from task_data.json.</summary>
    public static async Task InitializeOrdersDatabaseAsync(this WebApplication app)
    {
        app.Services.GetRequiredService<SqliteConnection>();

        using var scope = app.Services.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
        if (!await db.Database.EnsureCreatedAsync())
            return;

        var path = Path.Combine(app.Environment.ContentRootPath, app.Configuration["SeedDataPath"]!);
        var data = await ReadSeedDataAsync(path);

        db.Suppliers.AddRange(data.Suppliers.Select(s => new Supplier(s.Id, s.Name.Trim())));
        db.Orders.AddRange(data.Orders.Select(o => new Order(
            o.Id, o.SupplierId, o.Amount, Enum.Parse<OrderStatus>(o.Status, true),
            o.OrderDate, o.DueDate, o.DeliveredDate)));
        await db.SaveChangesAsync();
    }

    private static SqliteConnection OpenConnection(IConfiguration configuration)
    {
        var connection = new SqliteConnection(configuration.GetConnectionString("Orders"));
        connection.Open();
        return connection;
    }

    private static async Task<SeedData> ReadSeedDataAsync(string path)
    {
        await using var stream = File.OpenRead(path);
        var options = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower };
        return await JsonSerializer.DeserializeAsync<SeedData>(stream, options)
               ?? throw new InvalidDataException($"Seed file '{path}' is empty.");
    }

    private sealed record SeedData(List<SupplierRecord> Suppliers, List<OrderRecord> Orders);
    private sealed record SupplierRecord(int Id, string Name);
    private sealed record OrderRecord(int Id, int SupplierId, decimal Amount, string Status,
                                      DateOnly OrderDate, DateOnly DueDate, DateOnly? DeliveredDate);
}
