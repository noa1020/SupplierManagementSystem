import { ORDER_STATUSES, type OrderStatus } from "../api/orders";

interface Props {
  value: OrderStatus | undefined;
  onChange: (status: OrderStatus | undefined) => void;
}

export function StatusFilter({ value, onChange }: Props) {
  return (
    <label className="filter">
      Status
      <select
        value={value ?? ""}
        onChange={(e) => onChange((e.target.value || undefined) as OrderStatus | undefined)}
      >
        <option value="">All</option>
        {ORDER_STATUSES.map((status) => (
          <option key={status} value={status}>
            {status[0].toUpperCase() + status.slice(1)}
          </option>
        ))}
      </select>
    </label>
  );
}
