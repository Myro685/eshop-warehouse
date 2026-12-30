import { type FormEvent, useState } from "react";
import { useNavigate } from "react-router";
import { api } from "../api/client";
import { useProducts, useSave, useWarehouses } from "../api/hooks";
import type { Warehouse } from "../api/types";
import { useToast } from "../components/Toast";
import { ErrorBox, Field, Loaded, PageHeader } from "../components/ui";
import { plural, signed } from "../format";

export function StocktakePage() {
  const warehouses = useWarehouses();
  return (
    <>
      <PageHeader title="Inventura" />
      <p>
        Spočítejte zboží v regálu a napište skutečný počet. Co necháte prázdné, to se nezmění.
        Rozdíly se zapíšou do historie pohybů.
      </p>
      <Loaded query={warehouses}>{(list) => <StocktakeForm warehouses={list} />}</Loaded>
    </>
  );
}

function StocktakeForm({ warehouses }: { warehouses: Warehouse[] }) {
  const [warehouseId, setWarehouseId] = useState(warehouses.at(-1)!.id);
  const [search, setSearch] = useState("");
  const [counts, setCounts] = useState<Record<number, string>>({});
  const [note, setNote] = useState("");
  const all = useProducts({ include_inactive: true });
  const visible = useProducts({ include_inactive: true, search });
  const navigate = useNavigate();
  const toast = useToast();

  const expected = new Map(
    all.data?.map(({ product, stock }) => [
      product.id,
      stock.find((s) => s.warehouse.id === warehouseId)?.quantity ?? 0,
    ]),
  );
  const filled = Object.entries(counts)
    .filter(([, value]) => value !== "")
    .map(([id, value]) => ({ product_id: Number(id), quantity: Number(value) }));
  const differences = filled.filter((line) => line.quantity !== expected.get(line.product_id)).length;

  const save = useSave(() =>
    api.post<{ checked: number; differences: number }>("/stock/stocktakes", {
      warehouse_id: warehouseId,
      lines: filled,
      note,
    }),
  );
  const submit = (event: FormEvent) => {
    event.preventDefault();
    save.mutate(undefined, {
      onSuccess: (result) => {
        toast(
          result.differences === 0
            ? "Inventura uložená, všechno sedí"
            : `Inventura uložená, ${plural(result.differences, "rozdíl", "rozdíly", "rozdílů")}`,
        );
        navigate("/sklad/pohyby?typ=stocktake");
      },
    });
  };

  return (
    <form onSubmit={submit}>
      <div className="filters">
        <div className="segments" role="group" aria-label="Sklad">
          {warehouses.map((warehouse) => (
            <button
              key={warehouse.id}
              type="button"
              aria-pressed={warehouse.id === warehouseId}
              onClick={() => {
                // Počty patří k jednomu skladu, při přepnutí se začíná znovu.
                setWarehouseId(warehouse.id);
                setCounts({});
              }}
            >
              {warehouse.name}
            </button>
          ))}
        </div>
        <input
          type="search"
          aria-label="Hledat produkt"
          placeholder="Název nebo kód"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
      </div>
      <Loaded query={visible}>
        {(products) => (
          <ul className="line-list panel">
            {products.map(({ product }) => {
              const inSystem = expected.get(product.id) ?? 0;
              const value = counts[product.id] ?? "";
              const difference = value === "" ? 0 : Number(value) - inSystem;
              return (
                <li key={product.id}>
                  <span>
                    {product.name}
                    <small>
                      {product.code}, v systému {inSystem}
                    </small>
                  </span>
                  <span className={`num ${difference > 0 ? "plus" : "minus"}`}>
                    {value !== "" && (difference === 0 ? "sedí" : signed(difference))}
                  </span>
                  <input
                    type="number"
                    inputMode="numeric"
                    className="short"
                    min={0}
                    max={100000}
                    aria-label={`Skutečný počet: ${product.name}`}
                    value={value}
                    onChange={(event) => setCounts({ ...counts, [product.id]: event.target.value })}
                  />
                </li>
              );
            })}
          </ul>
        )}
      </Loaded>
      <div className="sticky-bar">
        <Field label="Poznámka (nepovinná)">
          <input maxLength={500} placeholder="Třeba proč kusy chybí" value={note} onChange={(e) => setNote(e.target.value)} />
        </Field>
        <button className="primary" disabled={save.isPending || filled.length === 0}>
          Uložit inventuru
        </button>
        <span className="muted">
          {filled.length === 0
            ? "Zatím nic spočítaného"
            : `Spočítáno: ${filled.length}, rozdílů: ${differences}`}
        </span>
        <ErrorBox error={save.error} />
      </div>
    </form>
  );
}
