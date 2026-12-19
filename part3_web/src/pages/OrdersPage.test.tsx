import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { Order, PagedOrders } from "../api/orders";
import { OrdersPage } from "./OrdersPage";

const order = (id: number, status: Order["status"]): Order => ({
  id,
  supplier_id: 1,
  supplier_name: "Alpha Components",
  amount: 12000,
  status,
  order_date: "2026-08-03",
  due_date: "2026-08-20",
  delivered_date: status === "delivered" ? "2026-08-18" : null,
});

const page = (items: Order[], extra: Partial<PagedOrders> = {}): PagedOrders => ({
  items,
  page: 1,
  page_size: 20,
  total_count: items.length,
  total_pages: items.length ? 1 : 0,
  ...extra,
});

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

const mockFetch = () => vi.spyOn(globalThis, "fetch");

describe("OrdersPage", () => {
  it("shows a loading message, then the orders in a table", async () => {
    mockFetch().mockResolvedValue(json(page([order(101, "delivered"), order(103, "open")])));
    render(<OrdersPage />);

    expect(screen.getByRole("status")).toHaveTextContent("Loading orders");

    const rows = within(await screen.findByRole("table")).getAllByRole("row");
    expect(rows).toHaveLength(3); // header + 2 orders
    expect(rows[1]).toHaveTextContent("101");
    expect(rows[1]).toHaveTextContent("12,000");
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  it("requests the selected status and starts again from page 1", async () => {
    const fetchSpy = mockFetch().mockImplementation(async () =>
      json(page([order(103, "open")], { total_count: 25, total_pages: 2 })),
    );
    render(<OrdersPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Next" }));
    await waitFor(() => expect(String(fetchSpy.mock.calls.at(-1)![0])).toContain("page=2"));

    await userEvent.selectOptions(screen.getByLabelText(/status/i), "open");

    await waitFor(() => {
      const lastUrl = String(fetchSpy.mock.calls.at(-1)![0]);
      expect(lastUrl).toContain("status=open");
      expect(lastUrl).toContain("page=1");
    });
  });

  it("ignores a slow response that arrives after the filter changed", async () => {
    let resolveSlow!: (response: Response) => void;
    mockFetch()
      .mockImplementationOnce(() => new Promise<Response>((resolve) => (resolveSlow = resolve)))
      .mockImplementationOnce(async () => json(page([order(103, "open")])));
    render(<OrdersPage />);

    await userEvent.selectOptions(screen.getByLabelText(/status/i), "open");
    await screen.findByRole("table");
    resolveSlow(json(page([order(101, "delivered")]))); // the old "All" request finishes last

    await new Promise((resolve) => setTimeout(resolve, 50));
    const rows = within(screen.getByRole("table")).getAllByRole("row");
    expect(rows).toHaveLength(2);
    expect(rows[1]).toHaveTextContent("103");
  });

  it("shows a clear message when there are no results", async () => {
    mockFetch().mockResolvedValue(json(page([])));
    render(<OrdersPage />);

    expect(await screen.findByText("No orders found.")).toBeInTheDocument();
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });

  it("shows the API error message and can retry", async () => {
    mockFetch()
      .mockResolvedValueOnce(json({ title: "Bad request", status: 400, errors: { status: ["status must be one of: open, delivered, cancelled."] } }, 400))
      .mockResolvedValueOnce(json(page([order(101, "delivered")])));
    render(<OrdersPage />);

    expect(await screen.findByRole("alert")).toHaveTextContent("status must be one of");

    await userEvent.click(screen.getByRole("button", { name: "Retry" }));

    expect(await screen.findByRole("table")).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it.each([
    ["a network error", () => Promise.reject(new TypeError("Failed to fetch"))],
    ["a 502 from the dev proxy", async () => new Response("", { status: 502 })],
  ])("shows a connection error when the API is unreachable (%s)", async (_, failure) => {
    mockFetch().mockImplementation(failure);
    render(<OrdersPage />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Could not reach the server");
  });

  it("moves between pages", async () => {
    const fetchSpy = mockFetch().mockImplementation(async (input) => {
      const current = Number(new URL(String(input), "http://x").searchParams.get("page"));
      return json(page([order(100 + current, "open")], { page: current, total_count: 25, total_pages: 2 }));
    });
    render(<OrdersPage />);
    expect(await screen.findByText("Page 1 of 2", { exact: false })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Previous" })).toBeDisabled();

    await userEvent.click(screen.getByRole("button", { name: "Next" }));

    expect(await screen.findByText("Page 2 of 2", { exact: false })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Next" })).toBeDisabled();
    expect(String(fetchSpy.mock.calls.at(-1)![0])).toContain("page=2");
  });
});
