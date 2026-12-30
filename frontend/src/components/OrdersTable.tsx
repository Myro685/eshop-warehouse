import { Link } from "react-router";
import type { OrderSummary } from "../api/types";
import { formatDate, formatMoney } from "../format";
import { OrderTag } from "./ui";

export function OrdersTable({ orders, showCustomer = true }: { orders: OrderSummary[]; showCustomer?: boolean }) {
  return (
    <table className="stack">
      <thead>
        <tr>
          <th>Číslo</th>
          {showCustomer && <th>Zákazník</th>}
          <th>Přijatá</th>
          <th>Stav</th>
          <th className="num">Celkem</th>
        </tr>
      </thead>
      <tbody>
        {orders.map((order) => (
          <tr key={order.id}>
            <td className="lead">
              <Link to={`/objednavky/${order.id}`}>{order.number}</Link>
            </td>
            {showCustomer && <td data-label="Zákazník">{order.customer.name}</td>}
            <td data-label="Přijatá">{formatDate(order.created_at)}</td>
            <td data-label="Stav">
              <OrderTag status={order.status} />
              {Number(order.balance) !== 0 && <span className="tag balance">Nevyrovnaná</span>}
            </td>
            <td data-label="Celkem" className="num">
              {formatMoney(order.total)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
