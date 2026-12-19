using System.ComponentModel.DataAnnotations;
using System.Linq.Expressions;
using Microsoft.AspNetCore.Mvc;
using SupplierOrders.Api.Domain;

namespace SupplierOrders.Api.Contracts;

public sealed class OrderQuery
{
    // Bound as text so only the documented names are accepted (an enum would also accept "1").
    [FromQuery(Name = "status")]
    [AllowedValues("open", "delivered", "cancelled", null,
        ErrorMessage = "status must be one of: open, delivered, cancelled.")]
    public string? Status { get; init; }

    public OrderStatus? ParsedStatus() => Status is null ? null : Enum.Parse<OrderStatus>(Status, true);

    [FromQuery(Name = "supplier_id")]
    [Range(1, int.MaxValue, ErrorMessage = "supplier_id must be a positive number.")]
    public int? SupplierId { get; init; }

    [FromQuery(Name = "page")]
    [Range(1, int.MaxValue, ErrorMessage = "page must be 1 or greater.")]
    public int Page { get; init; } = 1;

    [FromQuery(Name = "page_size")]
    [Range(1, 100, ErrorMessage = "page_size must be between 1 and 100.")]
    public int PageSize { get; init; } = 20;
}

public sealed class DeliverOrderRequest
{
    [Required(ErrorMessage = "delivered_date is required (format YYYY-MM-DD).")]
    public DateOnly? DeliveredDate { get; init; }
}

public sealed record OrderDto(
    int Id,
    int SupplierId,
    string SupplierName,
    decimal Amount,
    OrderStatus Status,
    DateOnly OrderDate,
    DateOnly DueDate,
    DateOnly? DeliveredDate)
{
    // One mapping, used both in EF queries (translated to SQL) and in memory.
    public static readonly Expression<Func<Order, OrderDto>> Projection = o => new OrderDto(
        o.Id, o.SupplierId, o.Supplier.Name, o.Amount, o.Status, o.OrderDate, o.DueDate, o.DeliveredDate);

    private static readonly Func<Order, OrderDto> Map = Projection.Compile();

    public static OrderDto From(Order order) => Map(order);
}

public sealed record PagedResult<T>(IReadOnlyList<T> Items, int Page, int PageSize, int TotalCount)
{
    public int TotalPages => (int)Math.Ceiling(TotalCount / (double)PageSize);
}
