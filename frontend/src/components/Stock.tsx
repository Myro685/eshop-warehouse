import type { CSSProperties } from "react";
import type { ProductOverview } from "../api/types";
import { pieces } from "../format";

/** Barvy skladů v pořadí, v jakém chodí z API: Hradec modrý, garáž žlutá. */
const COLORS = ["var(--blue)", "var(--yellow)", "var(--violet)", "var(--teal)"];
export const warehouseColor = (index: number) => COLORS[index % COLORS.length];

const PIECE = 4; // šířka jednoho kusu v pixelech
const MAX_PIECES = 70; // delší řada se ořízne a za ní je, kolik kusů se nevešlo

/**
 * Zásoba jako řada kostek, jedna kostka = jeden kus. Barva říká sklad, vybledlé
 * kostky jsou zamluvené v objednávkách a svislá čára je minimální zásoba.
 */
export function StockBar({ overview }: { overview: ProductOverview }) {
  const { stock, on_hand, reserved, product } = overview;
  const free = Math.max(on_hand - reserved, 0);
  return (
    <div className="stock">
      <div className="stock-bar" aria-hidden>
        {stock.map(({ warehouse, quantity }, index) => (
          <i
            key={warehouse.id}
            style={{ width: quantity * PIECE, "--color": warehouseColor(index) } as CSSProperties}
          />
        ))}
        {reserved > 0 && (
          <b
            className="reserved"
            style={{ left: free * PIECE, width: Math.min(reserved, on_hand) * PIECE }}
          />
        )}
        {product.min_stock > 0 && product.min_stock <= MAX_PIECES && (
          <b className="minimum" style={{ left: product.min_stock * PIECE - 1 }} />
        )}
        {on_hand > MAX_PIECES && <em>+{on_hand - MAX_PIECES}</em>}
      </div>
      <p className="stock-legend">
        {stock.map(({ warehouse, quantity }, index) => (
          <span key={warehouse.id}>
            <i style={{ background: warehouseColor(index) }} aria-hidden />
            {warehouse.name} {quantity}
          </span>
        ))}
        {reserved > 0 && <span>zamluveno {reserved}</span>}
      </p>
    </div>
  );
}

/** Velký pohled na detailu produktu: regál v každém skladu, kostka za každý kus. */
export function Shelves({ overview }: { overview: ProductOverview }) {
  return (
    <div className="shelves">
      {overview.stock.map(({ warehouse, quantity }, index) => {
        const shown = Math.min(quantity, 120);
        return (
          <section key={warehouse.id}>
            <h3>
              {warehouse.name} <strong>{pieces(quantity)}</strong>
            </h3>
            <div className="shelf" aria-hidden>
              {Array.from({ length: shown }, (_, i) => (
                <i key={i} style={{ background: warehouseColor(index) }} />
              ))}
              {quantity > shown && <span>a dalších {quantity - shown}</span>}
              {quantity === 0 && <span>prázdný regál</span>}
            </div>
          </section>
        );
      })}
    </div>
  );
}
