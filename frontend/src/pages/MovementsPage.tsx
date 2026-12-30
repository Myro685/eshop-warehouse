import { useState } from "react";
import { useSearchParams } from "react-router";
import { useMovements, useProducts, useWarehouses } from "../api/hooks";
import type { MovementType } from "../api/types";
import { MovementsTable } from "../components/MovementsTable";
import { Empty, Field, Loaded, PageHeader } from "../components/ui";
import { MOVEMENT_TYPE, plural } from "../format";

export function MovementsPage() {
  const [params, setParams] = useSearchParams();
  const [limit, setLimit] = useState(50);
  const value = (name: string) => params.get(name) ?? "";
  const set = (name: string, text: string) =>
    setParams(
      (current) => {
        if (text) current.set(name, text);
        else current.delete(name);
        return current;
      },
      { replace: true },
    );
  const products = useProducts({ include_inactive: true });
  const warehouses = useWarehouses();
  const movements = useMovements({
    product_id: value("produkt"),
    warehouse_id: value("sklad"),
    type: value("typ") as MovementType | "",
    date_from: value("od"),
    date_to: value("do"),
    limit,
  });

  return (
    <>
      <PageHeader title="Pohyby zásob" />
      <div className="filters labelled">
        <Field label="Produkt">
          <select value={value("produkt")} onChange={(e) => set("produkt", e.target.value)}>
            <option value="">Všechny</option>
            {products.data?.map(({ product }) => (
              <option key={product.id} value={product.id}>
                {product.name}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Sklad">
          <select value={value("sklad")} onChange={(e) => set("sklad", e.target.value)}>
            <option value="">Všechny</option>
            {warehouses.data?.map((warehouse) => (
              <option key={warehouse.id} value={warehouse.id}>
                {warehouse.name}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Co se stalo">
          <select value={value("typ")} onChange={(e) => set("typ", e.target.value)}>
            <option value="">Cokoliv</option>
            {Object.entries(MOVEMENT_TYPE).map(([type, label]) => (
              <option key={type} value={type}>
                {label}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Od">
          <input type="date" value={value("od")} onChange={(e) => set("od", e.target.value)} />
        </Field>
        <Field label="Do">
          <input type="date" value={value("do")} onChange={(e) => set("do", e.target.value)} />
        </Field>
      </div>
      <Loaded query={movements}>
        {(page) =>
          page.total === 0 ? (
            <Empty>Žádný pohyb tomu neodpovídá.</Empty>
          ) : (
            <>
              <p className="muted">{plural(page.total, "pohyb", "pohyby", "pohybů")}, nejnovější nahoře</p>
              <MovementsTable movements={page.items} />
              {page.total > page.items.length && (
                <button type="button" onClick={() => setLimit(limit + 50)}>
                  Načíst starší
                </button>
              )}
            </>
          )
        }
      </Loaded>
    </>
  );
}
