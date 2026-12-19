using Microsoft.AspNetCore.Mvc;
using SupplierOrders.Api.Common;
using SupplierOrders.Api.Contracts;
using SupplierOrders.Api.Services;

namespace SupplierOrders.Api.Controllers;

[ApiController]
[Route("api/orders")]
public sealed class OrdersController(IOrderService orders) : ControllerBase
{
    /// <summary>Lists orders, optionally filtered by status and supplier, with paging.</summary>
    [HttpGet]
    [ProducesResponseType<PagedResult<OrderDto>>(StatusCodes.Status200OK)]
    [ProducesResponseType<ValidationProblemDetails>(StatusCodes.Status400BadRequest)]
    public async Task<ActionResult<PagedResult<OrderDto>>> GetOrders(
        [FromQuery] OrderQuery query, CancellationToken ct)
        => Ok(await orders.GetOrdersAsync(query, ct));

    /// <summary>Marks an open order as delivered on the given date.</summary>
    // No ":int" route constraint: a non-numeric id gets a 400 with a message instead of an empty 404.
    [HttpPost("{id}/deliver")]
    [ProducesResponseType<OrderDto>(StatusCodes.Status200OK)]
    [ProducesResponseType<ProblemDetails>(StatusCodes.Status400BadRequest)]
    [ProducesResponseType<ProblemDetails>(StatusCodes.Status404NotFound)]
    [ProducesResponseType<ProblemDetails>(StatusCodes.Status409Conflict)]
    public async Task<ActionResult<OrderDto>> Deliver(
        int id, DeliverOrderRequest request, CancellationToken ct)
    {
        // [ApiController] has already returned 400 if delivered_date is missing or malformed.
        var result = await orders.DeliverAsync(id, request.DeliveredDate!.Value, ct);
        return result.IsSuccess ? Ok(result.Value) : ToProblem(result.Error!);
    }

    private ObjectResult ToProblem(Error error) => error.Type switch
    {
        ErrorType.NotFound => Problem(error.Message, statusCode: StatusCodes.Status404NotFound, title: "Not found"),
        ErrorType.Conflict => Problem(error.Message, statusCode: StatusCodes.Status409Conflict, title: "Invalid order state"),
        _ => Problem(error.Message, statusCode: StatusCodes.Status400BadRequest, title: "Invalid request"),
    };
}
