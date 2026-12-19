using SupplierOrders.Api.Common;

namespace SupplierOrders.Api.Domain;

public enum OrderStatus
{
    Open,
    Delivered,
    Cancelled,
}

public class Order
{
    public Order(int id, int supplierId, decimal amount, OrderStatus status,
                 DateOnly orderDate, DateOnly dueDate, DateOnly? deliveredDate)
    {
        Id = id;
        SupplierId = supplierId;
        Amount = amount;
        Status = status;
        OrderDate = orderDate;
        DueDate = dueDate;
        DeliveredDate = deliveredDate;
    }

    public int Id { get; private set; }
    public int SupplierId { get; private set; }
    public Supplier Supplier { get; private set; } = null!;
    public decimal Amount { get; private set; }
    public OrderStatus Status { get; private set; }
    public DateOnly OrderDate { get; private set; }
    public DateOnly DueDate { get; private set; }
    public DateOnly? DeliveredDate { get; private set; }

    /// <summary>Returns an error if the order can't be delivered on that date.</summary>
    public Error? Deliver(DateOnly deliveredDate)
    {
        if (Status != OrderStatus.Open)
            return Error.Conflict(
                $"Order {Id} is {Status.ToString().ToLowerInvariant()}; only open orders can be delivered.");

        if (deliveredDate < OrderDate)
            return Error.Validation(
                $"delivered_date ({deliveredDate:yyyy-MM-dd}) cannot be before order_date ({OrderDate:yyyy-MM-dd}).");

        Status = OrderStatus.Delivered;
        DeliveredDate = deliveredDate;
        return null;
    }
}
