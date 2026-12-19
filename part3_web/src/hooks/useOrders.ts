import { useCallback, useEffect, useState } from "react";
import { fetchOrders, type OrdersQuery, type PagedOrders } from "../api/orders";

export type OrdersState =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "success"; data: PagedOrders };

export function useOrders(query: OrdersQuery) {
  const [state, setState] = useState<OrdersState>({ kind: "loading" });
  const [reloadKey, setReloadKey] = useState(0);
  const { status, page, pageSize } = query;

  useEffect(() => {
    // Cancel the previous request so a slow old response can't overwrite a newer one.
    const controller = new AbortController();
    const isStale = () => controller.signal.aborted;
    setState({ kind: "loading" });

    fetchOrders({ status, page, pageSize }, controller.signal)
      .then((data) => {
        if (!isStale()) setState({ kind: "success", data });
      })
      .catch((error: unknown) => {
        if (!isStale())
          setState({ kind: "error", message: error instanceof Error ? error.message : String(error) });
      });

    return () => controller.abort();
  }, [status, page, pageSize, reloadKey]);

  const reload = useCallback(() => setReloadKey((key) => key + 1), []);

  return { state, reload };
}
