using Microsoft.EntityFrameworkCore;
using SupplierOrders.Api.Common;
using SupplierOrders.Api.Contracts;
using SupplierOrders.Api.Infrastructure;

namespace SupplierOrders.Api.Services;

public interface IOrderService
{
    Task<PagedResult<OrderDto>> GetOrdersAsync(OrderQuery query, CancellationToken ct);
    Task<Result<OrderDto>> DeliverAsync(int orderId, DateOnly deliveredDate, CancellationToken ct);
}

public sealed class OrderService(AppDbContext db, ILogger<OrderService> logger) : IOrderService
{
    public async Task<PagedResult<OrderDto>> GetOrdersAsync(OrderQuery query, CancellationToken ct)
    {
        var orders = db.Orders.AsNoTracking();

        if (query.ParsedStatus() is { } status)
            orders = orders.Where(o => o.Status == status);
        if (query.SupplierId is { } supplierId)
            orders = orders.Where(o => o.SupplierId == supplierId);

        var totalCount = await orders.CountAsync(ct);

        // long: (page - 1) * page_size can overflow int for very large page numbers.
        var offset = (long)(query.Page - 1) * query.PageSize;
        List<OrderDto> items = offset >= totalCount
            ? []
            : await orders
                .OrderBy(o => o.Id)                   // stable order for paging
                .Skip((int)offset)
                .Take(query.PageSize)
                .Select(OrderDto.Projection)          // supplier name via JOIN, no N+1
                .ToListAsync(ct);

        return new PagedResult<OrderDto>(items, query.Page, query.PageSize, totalCount);
    }

    public async Task<Result<OrderDto>> DeliverAsync(int orderId, DateOnly deliveredDate, CancellationToken ct)
    {
        var order = await db.Orders
            .Include(o => o.Supplier)
            .SingleOrDefaultAsync(o => o.Id == orderId, ct);

        if (order is null)
            return Error.NotFound($"Order {orderId} was not found.");

        if (order.Deliver(deliveredDate) is { } error)
            return error;

        try
        {
            await db.SaveChangesAsync(ct);
        }
        catch (DbUpdateConcurrencyException)
        {
            // Another request changed the order's status after we read it (see AppDbContext).
            return Error.Conflict($"Order {orderId} was modified by another request. Reload it and try again.");
        }

        logger.LogInformation("Order {OrderId} marked as delivered on {DeliveredDate}", orderId, deliveredDate);
        return OrderDto.From(order);
    }
}
