import { useState } from "react";
import type { OrderStatus } from "../api/orders";
import { OrdersTable } from "../components/OrdersTable";
import { Pagination } from "../components/Pagination";
import { StatusFilter } from "../components/StatusFilter";
import { useOrders } from "../hooks/useOrders";

const PAGE_SIZE = 20;

export function OrdersPage() {
  const [status, setStatus] = useState<OrderStatus | undefined>();
  const [page, setPage] = useState(1);
  const { state, reload } = useOrders({ status, page, pageSize: PAGE_SIZE });

  const changeStatus = (next: OrderStatus | undefined) => {
    setStatus(next);
    setPage(1); // a new filter starts from the first page
  };

  return (
    <main className="page">
      <header className="page-header">
        <div>
          <h1>Orders</h1>
          <p>Purchase orders from all suppliers</p>
        </div>
        <StatusFilter value={status} onChange={changeStatus} />
      </header>

      {state.kind === "loading" && (
        <div className="card state" role="status">
          <span className="spinner" aria-hidden="true" />
          Loading orders…
        </div>
      )}

      {state.kind === "error" && (
        <div className="card state state-error" role="alert">
          <p>Could not load orders: {state.message}</p>
          <button className="primary" onClick={reload}>
            Retry
          </button>
        </div>
      )}

      {state.kind === "success" && state.data.items.length === 0 && (
        <div className="card state">{status ? `No ${status} orders found.` : "No orders found."}</div>
      )}

      {state.kind === "success" && state.data.items.length > 0 && (
        <>
          <div className="card">
            <OrdersTable orders={state.data.items} />
          </div>
          <Pagination page={page} totalPages={state.data.total_pages} onPageChange={setPage} />
        </>
      )}
    </main>
  );
}
