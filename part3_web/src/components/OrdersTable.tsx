import type { Order } from "../api/orders";

const amountFormat = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });

export function OrdersTable({ orders }: { orders: Order[] }) {
  return (
    <table>
      <thead>
        <tr>
          <th scope="col">ID</th>
          <th scope="col">Supplier</th>
          <th scope="col" className="numeric">Amount</th>
          <th scope="col">Status</th>
          <th scope="col">Order date</th>
          <th scope="col">Due date</th>
          <th scope="col">Delivered date</th>
        </tr>
      </thead>
      <tbody>
        {orders.map((order) => (
          <tr key={order.id}>
            <td className="muted">{order.id}</td>
            <td>{order.supplier_name}</td>
            <td className="numeric">{amountFormat.format(order.amount)}</td>
            <td>
              <span className={`badge badge-${order.status}`}>{order.status}</span>
            </td>
            <td>{order.order_date}</td>
            <td>{order.due_date}</td>
            <td className={order.delivered_date ? undefined : "muted"}>{order.delivered_date ?? "—"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
