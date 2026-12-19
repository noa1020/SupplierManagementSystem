using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Mvc.ModelBinding.Metadata;
using SupplierOrders.Api.Common;
using SupplierOrders.Api.Infrastructure;
using SupplierOrders.Api.Services;

var builder = WebApplication.CreateBuilder(args);

builder.Services
    .AddControllers(options =>
    {
        // Validation errors use the JSON names (delivered_date).
        options.ModelMetadataDetailsProviders.Add(
            new SystemTextJsonValidationMetadataProvider(JsonNamingPolicy.SnakeCaseLower));
        // Invalid JSON shouldn't also produce a "request is required" error.
        options.SuppressImplicitRequiredAttributeForNonNullableReferenceTypes = true;
        options.ModelBindingMessageProvider.SetAttemptedValueIsInvalidAccessor(
            (value, _) => $"'{value}' is not a valid value.");
    })
    .AddJsonOptions(options =>
    {
        options.JsonSerializerOptions.PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower;
        options.JsonSerializerOptions.Converters.Add(new JsonStringEnumConverter(JsonNamingPolicy.SnakeCaseLower));
        options.JsonSerializerOptions.Converters.Add(new StrictDateOnlyConverter());
    });

builder.Services.AddProblemDetails();
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen(options =>
{
    options.SwaggerDoc("v1", new() { Title = "Supplier Orders API", Version = "v1" });
    options.IncludeXmlComments(Path.Combine(AppContext.BaseDirectory, "SupplierOrders.Api.xml"));
});

builder.Services.AddOrdersDatabase();
builder.Services.AddScoped<IOrderService, OrderService>();

var app = builder.Build();

await app.InitializeOrdersDatabaseAsync();

app.UseExceptionHandler();   // 500 as ProblemDetails, without a stack trace
app.UseStatusCodePages();    // ProblemDetails body for empty 404/405 responses

if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
}

app.MapControllers();

app.Run();

public partial class Program;   // for WebApplicationFactory in the tests
