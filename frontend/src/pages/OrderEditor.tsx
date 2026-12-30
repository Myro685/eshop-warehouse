import { Trash2 } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router";
import { api } from "../api/client";
import { useCustomer, useCustomers, useOrder, useProducts, useSave } from "../api/hooks";
import type { Order, OrderLineInput, ProductOverview } from "../api/types";
import { Combobox } from "../components/Combobox";
import { CustomerDialog } from "../components/CustomerForm";
import { useToast } from "../components/Toast";
import { ErrorBox, Field, Loaded, PageHeader } from "../components/ui";
import { formatMoney } from "../format";

interface Line {
  productId: number;
  name: string;
  quantity: number;
  price: string;
  /** Cena, která platí, když ji uživatel nezmění (ceník, nebo cena v objednávce). */
  defaultPrice: string;
  /** Kolik kusů už tahle objednávka drží. */
  held: number;
}

const toInput = (lines: Line[]): OrderLineInput[] =>
  lines.map((line) => ({
    product_id: line.productId,
    quantity: line.quantity,
    unit_price: line.price === line.defaultPrice ? null : line.price,
  }));

const total = (lines: Line[]) =>
  lines.reduce((sum, line) => sum + (line.quantity || 0) * Number(line.price), 0);

/** Tabulka položek, společná pro novou i měněnou objednávku. */
function LinesEditor({
  lines,
  setLines,
  products,
}: {
  lines: Line[];
  setLines: (lines: Line[]) => void;
  products: ProductOverview[];
}) {
  const byId = new Map(products.map((overview) => [overview.product.id, overview]));
  const update = (id: number, change: Partial<Line>) =>
    setLines(lines.map((line) => (line.productId === id ? { ...line, ...change } : line)));

  const add = (id: number) => {
    const product = byId.get(id)!.product;
    const price = product.sale_price;
    setLines([
      ...lines,
      { productId: id, name: product.name, quantity: 1, price, defaultPrice: price, held: 0 },
    ]);
  };

  return (
    <>
      <Combobox
        label="Přidat produkt"
        placeholder="Přidat produkt: název nebo kód"
        options={products
          .filter(({ product }) => !lines.some((line) => line.productId === product.id))
          .map(({ product, available }) => ({
            id: product.id,
            label: product.name,
            hint: `${product.code}, volných ${Math.max(available, 0)}`,
          }))}
        onSelect={add}
      />
      {lines.length > 0 && (
        <table className="stack">
          <thead>
            <tr>
              <th>Produkt</th>
              <th>Počet</th>
              <th>Cena za kus</th>
              <th className="num">Celkem</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {lines.map((line) => {
              const overview = byId.get(line.productId);
              const free = Math.max((overview?.available ?? 0) + line.held, 0);
              const tooMany = line.quantity > line.held && line.quantity > free;
              return (
                <tr key={line.productId}>
                  <td className="lead">
                    {line.name}
                    <small className={tooMany ? "problem" : undefined}>
                      {tooMany ? `Málo zboží, volných je jen ${free}` : `Volných ${free}`}
                    </small>
                  </td>
                  <td data-label="Počet">
                    <input
                      type="number"
                      className="short"
                      required
                      min={1}
                      max={100000}
                      aria-label={`Počet: ${line.name}`}
                      value={Number.isNaN(line.quantity) ? "" : line.quantity}
                      onChange={(e) => update(line.productId, { quantity: e.target.valueAsNumber })}
                    />
                  </td>
                  <td data-label="Cena za kus">
                    <input
                      type="number"
                      className="short"
                      required
                      min={0}
                      step="0.01"
                      aria-label={`Cena za kus: ${line.name}`}
                      value={line.price}
                      onChange={(e) => update(line.productId, { price: e.target.value })}
                    />
                  </td>
                  <td data-label="Celkem" className="num">
                    {formatMoney((line.quantity || 0) * Number(line.price))}
                  </td>
                  <td>
                    <button
                      type="button"
                      aria-label={`Odebrat ${line.name}`}
                      onClick={() => setLines(lines.filter((l) => l.productId !== line.productId))}
                    >
                      <Trash2 size={18} aria-hidden />
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
      <p className="total">
        Celkem <strong>{formatMoney(total(lines))}</strong>
      </p>
    </>
  );
}

export function OrderNewPage() {
  const [params, setParams] = useSearchParams();
  const customerId = params.get("zakaznik");
  const [lines, setLines] = useState<Line[]>([]);
  const [note, setNote] = useState("");
  const [addingCustomer, setAddingCustomer] = useState(false);
  const products = useProducts();
  const customers = useCustomers();
  const navigate = useNavigate();
  const toast = useToast();
  const chooseCustomer = (id: number) => setParams({ zakaznik: String(id) }, { replace: true });

  const save = useSave(() =>
    api.post<Order>("/orders", {
      customer_id: Number(customerId),
      items: toInput(lines),
      note,
    }),
  );
  const submit = (event: FormEvent) => {
    event.preventDefault();
    save.mutate(undefined, {
      onSuccess: (order) => {
        toast(`Objednávka ${order.number} přijatá`);
        navigate(`/objednavky/${order.id}`, { replace: true });
      },
    });
  };

  return (
    <>
      <PageHeader title="Nová objednávka" />
      <form onSubmit={submit}>
        <section className="panel">
          <h2>Zákazník</h2>
          {customerId ? (
            <SelectedCustomer id={customerId} onChange={() => setParams({}, { replace: true })} />
          ) : (
            <div className="row">
              <Combobox
                label="Zákazník"
                placeholder="Jméno nebo e-mail"
                options={(customers.data ?? []).map((c) => ({ id: c.id, label: c.name, hint: c.email }))}
                onSelect={chooseCustomer}
              />
              <button type="button" onClick={() => setAddingCustomer(true)}>
                Nový zákazník
              </button>
            </div>
          )}
        </section>
        <section className="panel">
          <h2>Položky</h2>
          <Loaded query={products}>
            {(data) => <LinesEditor lines={lines} setLines={setLines} products={data} />}
          </Loaded>
        </section>
        <section className="panel">
          <Field label="Poznámka (nepovinná)">
            <textarea rows={2} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
          </Field>
          <ErrorBox error={save.error} />
          <div className="actions">
            <button className="primary" disabled={save.isPending || !customerId || lines.length === 0}>
              Přijmout objednávku
            </button>
            {(!customerId || lines.length === 0) && (
              <span className="muted">Vyberte zákazníka a aspoň jeden produkt.</span>
            )}
          </div>
        </section>
      </form>
      {addingCustomer && (
        <CustomerDialog
          onClose={() => setAddingCustomer(false)}
          onSaved={(customer) => {
            setAddingCustomer(false);
            chooseCustomer(customer.id);
          }}
        />
      )}
    </>
  );
}

function SelectedCustomer({ id, onChange }: { id: string; onChange: () => void }) {
  const query = useCustomer(id);
  return (
    <Loaded query={query}>
      {(customer) => (
        <div className="selected">
          <span>
            <strong>{customer.name}</strong>
            <small>{customer.email}</small>
          </span>
          <button type="button" onClick={onChange}>
            Změnit
          </button>
        </div>
      )}
    </Loaded>
  );
}

export function OrderEditPage() {
  const order = useOrder(useParams().id!);
  const products = useProducts();
  return (
    <Loaded query={order}>
      {(orderData) => (
        <Loaded query={products}>
          {(productsData) => <OrderChange order={orderData} products={productsData} />}
        </Loaded>
      )}
    </Loaded>
  );
}

function OrderChange({ order, products }: { order: Order; products: ProductOverview[] }) {
  const [lines, setLines] = useState<Line[]>(() =>
    order.items.map(({ product, quantity, unit_price }) => ({
      productId: product.id,
      name: product.name,
      quantity,
      price: unit_price,
      defaultPrice: unit_price,
      held: quantity,
    })),
  );
  const [reason, setReason] = useState("");
  const navigate = useNavigate();
  const toast = useToast();
  const isPaid = order.status === "paid";
  const difference = total(lines) - Number(order.paid_amount);
  const save = useSave(() =>
    api.put<Order>(`/orders/${order.id}/items`, { items: toInput(lines), reason }),
  );
  const submit = (event: FormEvent) => {
    event.preventDefault();
    save.mutate(undefined, {
      onSuccess: () => {
        toast("Objednávka změněná");
        navigate(`/objednavky/${order.id}`, { replace: true });
      },
    });
  };

  return (
    <>
      <PageHeader title={`Změnit ${order.number}`} />
      <form onSubmit={submit}>
        <section className="panel">
          <h2>Položky</h2>
          <LinesEditor lines={lines} setLines={setLines} products={products} />
          {isPaid && Math.abs(difference) >= 0.005 && (
            <p className="notice">
              {difference > 0
                ? `Zákazník doplatí ${formatMoney(difference)}.`
                : `Zákazníkovi se vrátí ${formatMoney(-difference)}.`}
            </p>
          )}
        </section>
        <section className="panel">
          <Field label={isPaid ? "Důvod změny" : "Důvod změny (nepovinný)"} hint={isPaid ? "Objednávka je zaplacená, proto je důvod povinný." : undefined}>
            <input required={isPaid} maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} />
          </Field>
          <ErrorBox error={save.error} />
          <div className="actions">
            <button className="primary" disabled={save.isPending || lines.length === 0}>
              Uložit změnu
            </button>
            <button type="button" onClick={() => navigate(-1)}>
              Zpět
            </button>
          </div>
        </section>
      </form>
    </>
  );
}
