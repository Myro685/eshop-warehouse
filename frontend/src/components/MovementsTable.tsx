import { Link } from "react-router";
import type { Movement } from "../api/types";
import { formatDateTime, MOVEMENT_TYPE, signed } from "../format";

function Reason({ movement }: { movement: Movement }) {
  if (movement.order_id) {
    return (
      <Link to={`/objednavky/${movement.order_id}`}>
        OBJ-{String(movement.order_id).padStart(5, "0")}
      </Link>
    );
  }
  if (movement.other_warehouse) {
    const direction = movement.type === "transfer_out" ? "Do skladu" : "Ze skladu";
    return (
      <>
        {direction} {movement.other_warehouse.name}
        {movement.note && `. ${movement.note}`}
      </>
    );
  }
  return <>{movement.note}</>;
}

export function MovementsTable({ movements, showProduct = true }: { movements: Movement[]; showProduct?: boolean }) {
  return (
    <table className="stack">
      <thead>
        <tr>
          <th>Kdy</th>
          {showProduct && <th>Produkt</th>}
          <th>Co se stalo</th>
          <th>Sklad</th>
          <th className="num">Změna</th>
          <th className="num">Stav po</th>
          <th>Proč</th>
        </tr>
      </thead>
      <tbody>
        {movements.map((movement) => (
          <tr key={movement.id}>
            <td data-label="Kdy">{formatDateTime(movement.created_at)}</td>
            {showProduct && (
              <td className="lead">
                <Link to={`/produkty/${movement.product.id}`}>{movement.product.name}</Link>
              </td>
            )}
            <td data-label="Co se stalo">{MOVEMENT_TYPE[movement.type]}</td>
            <td data-label="Sklad">{movement.warehouse.name}</td>
            <td
              data-label="Změna"
              className={`num ${movement.change > 0 ? "plus" : movement.change < 0 ? "minus" : ""}`}
            >
              {signed(movement.change)}
            </td>
            <td data-label="Stav po" className="num">
              {movement.balance_after}
            </td>
            <td data-label="Proč">
              <Reason movement={movement} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
