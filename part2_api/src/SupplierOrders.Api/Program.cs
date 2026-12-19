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
        // Validation errors use the JSON names (delivered_date), not the C# names.
        options.ModelMetadataDetailsProviders.Add(
            new SystemTextJsonValidationMetadataProvider(JsonNamingPolicy.SnakeCaseLower));
        // Report only the real problem when the body can't be parsed, not an extra "request is required".
        options.SuppressImplicitRequiredAttributeForNonNullableReferenceTypes = true;
        // The error is already keyed by the parameter name (e.g. "page"); don't repeat the C# name.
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

app.UseExceptionHandler();   // first: unexpected errors -> 500 ProblemDetails, no stack trace
app.UseStatusCodePages();    // empty 404/405/415 responses also get a ProblemDetails body

if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
}

app.MapControllers();

app.Run();

public partial class Program;   // exposed for WebApplicationFactory in tests
