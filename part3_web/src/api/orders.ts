export const ORDER_STATUSES = ["open", "delivered", "cancelled"] as const;
export type OrderStatus = (typeof ORDER_STATUSES)[number];

export interface Order {
  id: number;
  supplier_id: number;
  supplier_name: string;
  amount: number;
  status: OrderStatus;
  order_date: string;
  due_date: string;
  delivered_date: string | null;
}

export interface PagedOrders {
  items: Order[];
  page: number;
  page_size: number;
  total_count: number;
  total_pages: number;
}

export interface OrdersQuery {
  status?: OrderStatus;
  page: number;
  pageSize: number;
}

export class ApiError extends Error {}

const UNREACHABLE = "Could not reach the server. Check that the API is running.";
// What a proxy in front of the API returns when the API is down.
const GATEWAY_ERRORS = [502, 503, 504];

export async function fetchOrders(query: OrdersQuery, signal?: AbortSignal): Promise<PagedOrders> {
  const params = new URLSearchParams({ page: String(query.page), page_size: String(query.pageSize) });
  if (query.status) params.set("status", query.status);

  let response: Response;
  try {
    response = await fetch(`/api/orders?${params}`, { signal });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError(UNREACHABLE);
  }

  if (GATEWAY_ERRORS.includes(response.status)) throw new ApiError(UNREACHABLE);
  if (!response.ok) throw new ApiError(await problemMessage(response));
  return (await response.json()) as PagedOrders;
}

async function problemMessage(response: Response): Promise<string> {
  const fallback = `Request failed (HTTP ${response.status}).`;
  try {
    const problem = await response.json();
    const fieldErrors = problem.errors ? Object.values(problem.errors).flat().join(" ") : "";
    return problem.detail || fieldErrors || problem.title || fallback;
  } catch {
    return fallback;
  }
}
