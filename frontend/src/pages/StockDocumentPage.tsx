import { ArrowUpDown, Trash2 } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { api } from "../api/client";
import { useProducts, useSave, useWarehouses } from "../api/hooks";
import type { ProductOverview, Warehouse } from "../api/types";
import { Combobox } from "../components/Combobox";
import { useToast } from "../components/Toast";
import { ErrorBox, Field, Loaded, PageHeader } from "../components/ui";
import { pieces } from "../format";

type Mode = "receipt" | "transfer";

const TEXTS = {
  receipt: { title: "Příjem na sklad", button: "Přijmout na sklad", note: "Dodavatel, číslo faktury" },
  transfer: { title: "Přesun mezi sklady", button: "Přesunout", note: "Proč se zboží vozí" },
};

/** Příjem a přesun mají stejný formulář, liší se jen výběrem skladů. */
export function StockDocumentPage({ mode }: { mode: Mode }) {
  const warehouses = useWarehouses();
  const products = useProducts({ include_inactive: true });
  return (
    <>
      <PageHeader title={TEXTS[mode].title} />
      <Loaded query={warehouses}>
        {(warehouseList) => (
          <Loaded query={products}>
            {(productList) => (
              <DocumentForm mode={mode} warehouses={warehouseList} products={productList} />
            )}
          </Loaded>
        )}
      </Loaded>
    </>
  );
}

function DocumentForm({
  mode,
  warehouses,
  products,
}: {
  mode: Mode;
  warehouses: Warehouse[];
  products: ProductOverview[];
}) {
  const [params] = useSearchParams();
  const byId = new Map(products.map((overview) => [overview.product.id, overview]));
  const preselected = byId.get(Number(params.get("produkt")));
  const main = warehouses[0]!.id;
  const second = warehouses[1]?.id ?? main;

  // Nejčastější přesun je z garáže do Hradce, proto je předvyplněný.
  const [from, setFrom] = useState(second);
  const [to, setTo] = useState(main);
  const [lines, setLines] = useState<{ id: number; quantity: number }[]>(
    preselected ? [{ id: preselected.product.id, quantity: 1 }] : [],
  );
  const [note, setNote] = useState("");
  const navigate = useNavigate();
  const toast = useToast();

  const stockIn = (productId: number, warehouseId: number) =>
    byId.get(productId)?.stock.find((s) => s.warehouse.id === warehouseId)?.quantity ?? 0;

  const save = useSave(() => {
    const body = {
      lines: lines.map(({ id, quantity }) => ({ product_id: id, quantity })),
      note,
    };
    return mode === "receipt"
      ? api.post("/stock/receipts", { ...body, warehouse_id: to })
      : api.post("/stock/transfers", { ...body, from_warehouse_id: from, to_warehouse_id: to });
  });

  const submit = (event: FormEvent) => {
    event.preventDefault();
    save.mutate(undefined, {
      onSuccess: () => {
        const count = lines.reduce((sum, line) => sum + line.quantity, 0);
        toast(mode === "receipt" ? `Přijato: ${pieces(count)}` : `Přesunuto: ${pieces(count)}`);
        navigate(lines.length === 1 ? `/produkty/${lines[0]!.id}` : "/sklad/pohyby");
      },
    });
  };

  const select = (label: string, value: number, onChange: (id: number) => void) => (
    <Field label={label}>
      <select value={value} onChange={(event) => onChange(Number(event.target.value))}>
        {warehouses.map((warehouse) => (
          <option key={warehouse.id} value={warehouse.id}>
            {warehouse.name}
          </option>
        ))}
      </select>
    </Field>
  );

  return (
    <form className="panel form" onSubmit={submit}>
      <div className="row">
        {mode === "transfer" && (
          <>
            {select("Odkud", from, setFrom)}
            <button
              type="button"
              aria-label="Prohodit sklady"
              onClick={() => {
                setFrom(to);
                setTo(from);
              }}
            >
              <ArrowUpDown size={18} aria-hidden />
            </button>
          </>
        )}
        {select(mode === "receipt" ? "Do skladu" : "Kam", to, setTo)}
      </div>
      <Combobox
        label="Přidat produkt"
        placeholder="Přidat produkt: název nebo kód"
        options={products
          .filter(({ product }) => !lines.some((line) => line.id === product.id))
          .map(({ product }) => ({
            id: product.id,
            label: product.name,
            hint:
              mode === "transfer"
                ? `${product.code}, ve skladu ${stockIn(product.id, from)}`
                : product.code,
          }))}
        onSelect={(id) => setLines([...lines, { id, quantity: 1 }])}
      />
      <ul className="line-list">
        {lines.map((line) => {
          const name = byId.get(line.id)!.product.name;
          const inStock = stockIn(line.id, mode === "transfer" ? from : to);
          const tooMany = mode === "transfer" && line.quantity > inStock;
          return (
            <li key={line.id}>
              <span>
                {name}
                <small className={tooMany ? "problem" : undefined}>
                  {tooMany ? `Ve skladu je jen ${inStock}` : `Ve skladu teď ${inStock}`}
                </small>
              </span>
              <input
                type="number"
                className="short"
                required
                min={1}
                max={100000}
                aria-label={`Počet: ${name}`}
                value={Number.isNaN(line.quantity) ? "" : line.quantity}
                onChange={(event) =>
                  setLines(
                    lines.map((l) =>
                      l.id === line.id ? { ...l, quantity: event.target.valueAsNumber } : l,
                    ),
                  )
                }
              />
              <button
                type="button"
                aria-label={`Odebrat ${name}`}
                onClick={() => setLines(lines.filter((l) => l.id !== line.id))}
              >
                <Trash2 size={18} aria-hidden />
              </button>
            </li>
          );
        })}
      </ul>
      <Field label="Poznámka (nepovinná)">
        <input maxLength={500} placeholder={TEXTS[mode].note} value={note} onChange={(e) => setNote(e.target.value)} />
      </Field>
      <ErrorBox error={save.error} />
      <div className="actions">
        <button className="primary" disabled={save.isPending || lines.length === 0}>
          {TEXTS[mode].button}
        </button>
        {lines.length === 0 && <span className="muted">Přidejte aspoň jeden produkt.</span>}
      </div>
    </form>
  );
}
