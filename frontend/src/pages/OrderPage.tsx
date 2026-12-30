import { type FormEvent, useState } from "react";
import { Link, useParams } from "react-router";
import { api } from "../api/client";
import { useMovements, useOrder, usePickingPlan, useSave } from "../api/hooks";
import type { Order, PickingPlan } from "../api/types";
import { useToast } from "../components/Toast";
import { Dialog, ErrorBox, Field, Loaded, OrderTag, PageHeader } from "../components/ui";
import { formatDateTime, formatMoney, ORDER_EVENT, pieces } from "../format";

export function OrderPage() {
  const query = useOrder(useParams().id!);
  return <Loaded query={query}>{(order) => <OrderDetail order={order} />}</Loaded>;
}

function OrderDetail({ order }: { order: Order }) {
  const [dialog, setDialog] = useState<"ship" | "cancel">();
  const toast = useToast();
  const pay = useSave(() => api.post<Order>(`/orders/${order.id}/pay`));
  const settle = useSave(() => api.post<Order>(`/orders/${order.id}/settle`));
  const isOpen = order.status === "new" || order.status === "paid";
  const balance = Number(order.balance);

  return (
    <>
      <PageHeader
        title={
          <>
            {order.number} <OrderTag status={order.status} />
          </>
        }
      >
        {order.status === "new" && (
          <button
            type="button"
            className="primary"
            disabled={pay.isPending}
            onClick={() => pay.mutate(undefined, { onSuccess: () => toast("Platba zapsaná") })}
          >
            Označit jako zaplacenou
          </button>
        )}
        {order.status === "paid" && balance === 0 && (
          <button type="button" className="primary" onClick={() => setDialog("ship")}>
            Odeslat
          </button>
        )}
        {isOpen && (
          <>
            <Link className="button" to={`/objednavky/${order.id}/upravit`}>
              Změnit položky
            </Link>
            <button type="button" onClick={() => setDialog("cancel")}>
              Zrušit objednávku
            </button>
          </>
        )}
      </PageHeader>
      <ErrorBox error={pay.error ?? settle.error} />

      {balance !== 0 && (
        <div className="notice">
          <span>
            {balance > 0
              ? `Zákazník má doplatit ${formatMoney(balance)}. Do té doby objednávku nejde odeslat.`
              : `Zákazníkovi je potřeba vrátit ${formatMoney(-balance)}.`}
          </span>
          <button
            type="button"
            disabled={settle.isPending}
            onClick={() => settle.mutate(undefined, { onSuccess: () => toast("Vyrovnáno") })}
          >
            {balance > 0 ? "Doplatek dorazil" : "Peníze jsou vrácené"}
          </button>
        </div>
      )}

      <div className="columns">
        <div>
          <section className="panel">
            <h2>Položky</h2>
            <table className="stack">
              <thead>
                <tr>
                  <th>Produkt</th>
                  <th className="num">Počet</th>
                  <th className="num">Cena za kus</th>
                  <th className="num">Celkem</th>
                </tr>
              </thead>
              <tbody>
                {order.items.map((item) => (
                  <tr key={item.product.id}>
                    <td className="lead">
                      <Link to={`/produkty/${item.product.id}`}>{item.product.name}</Link>
                      <small>{item.product.code}</small>
                    </td>
                    <td data-label="Počet" className="num">
                      {item.quantity}
                    </td>
                    <td data-label="Cena za kus" className="num">
                      {formatMoney(item.unit_price)}
                    </td>
                    <td data-label="Celkem" className="num">
                      {formatMoney(item.quantity * Number(item.unit_price))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="total">
              Celkem <strong>{formatMoney(order.total)}</strong>
            </p>
          </section>
          {order.status === "shipped" && <IssuedFrom orderId={order.id} />}
        </div>

        <div>
          <section className="panel">
            <h2>Zákazník</h2>
            <p>
              <Link to={`/zakaznici/${order.customer.id}`}>{order.customer.name}</Link>
              <br />
              {order.customer.address}
              <br />
              {order.customer.email}
            </p>
            {order.note && <p>Poznámka: {order.note}</p>}
          </section>
          <section className="panel">
            <h2>Průběh</h2>
            <ol className="timeline">
              {order.events.map((event, index) => (
                <li key={index}>
                  <strong>{ORDER_EVENT[event.type]}</strong>
                  <time dateTime={event.created_at}>{formatDateTime(event.created_at)}</time>
                  {event.note && <p>{event.note}</p>}
                </li>
              ))}
            </ol>
          </section>
        </div>
      </div>

      {dialog === "ship" && <ShipDialog order={order} onClose={() => setDialog(undefined)} />}
      {dialog === "cancel" && <CancelDialog order={order} onClose={() => setDialog(undefined)} />}
    </>
  );
}

function IssuedFrom({ orderId }: { orderId: number }) {
  const movements = useMovements({ order_id: orderId, limit: 200 });
  return (
    <section className="panel">
      <h2>Odkud se vydalo</h2>
      <Loaded query={movements}>
        {(page) => (
          <ul className="plain-list">
            {page.items.map((movement) => (
              <li key={movement.id}>
                <span>{movement.product.name}</span>
                <span>{movement.warehouse.name}</span>
                <span className="num">{pieces(-movement.change)}</span>
              </li>
            ))}
          </ul>
        )}
      </Loaded>
    </section>
  );
}

function CancelDialog({ order, onClose }: { order: Order; onClose: () => void }) {
  const [reason, setReason] = useState("");
  const toast = useToast();
  const cancel = useSave(() => api.post<Order>(`/orders/${order.id}/cancel`, { reason }));
  const submit = (event: FormEvent) => {
    event.preventDefault();
    cancel.mutate(undefined, {
      onSuccess: () => {
        toast("Objednávka zrušená");
        onClose();
      },
    });
  };
  return (
    <Dialog title={`Zrušit ${order.number}`} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <p>Zboží se uvolní pro ostatní. Objednávka zůstane v evidenci, ale nepůjde obnovit.</p>
        <Field label="Důvod (nepovinný)">
          <input maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} />
        </Field>
        <ErrorBox error={cancel.error} />
        <div className="actions">
          <button className="danger" disabled={cancel.isPending}>
            Zrušit objednávku
          </button>
          <button type="button" onClick={onClose}>
            Zpět
          </button>
        </div>
      </form>
    </Dialog>
  );
}

function ShipDialog({ order, onClose }: { order: Order; onClose: () => void }) {
  const plan = usePickingPlan(order.id);
  return (
    <Dialog title={`Odeslat ${order.number}`} onClose={onClose}>
      <Loaded query={plan}>
        {(data) => <ShipForm order={order} plan={data} onClose={onClose} />}
      </Loaded>
      {plan.error && (
        <div className="actions">
          <button type="button" onClick={onClose}>
            Zpět
          </button>
        </div>
      )}
    </Dialog>
  );
}

/** Návrh výdeje. Obsluha může počty mezi sklady přehodit, součet musí sedět. */
function ShipForm({ order, plan, onClose }: { order: Order; plan: PickingPlan; onClose: () => void }) {
  const key = (product: number, warehouse: number) => `${product}-${warehouse}`;
  const [picks, setPicks] = useState<Record<string, number>>(() =>
    Object.fromEntries(plan.rows.map((r) => [key(r.product_id, r.warehouse_id), r.suggested])),
  );
  const toast = useToast();
  const ship = useSave(() =>
    api.post<Order>(`/orders/${order.id}/ship`, {
      picks: plan.rows
        .map(({ product_id, warehouse_id }) => ({
          product_id,
          warehouse_id,
          quantity: picks[key(product_id, warehouse_id)] ?? 0,
        }))
        .filter((pick) => pick.quantity > 0),
    }),
  );
  const picked = (productId: number) =>
    plan.warehouses.reduce((sum, w) => sum + (picks[key(productId, w.id)] || 0), 0);
  const complete = order.items.every((item) => picked(item.product.id) === item.quantity);
  const used = plan.warehouses.filter((w) =>
    order.items.some((item) => (picks[key(item.product.id, w.id)] ?? 0) > 0),
  );

  const submit = (event: FormEvent) => {
    event.preventDefault();
    ship.mutate(undefined, {
      onSuccess: () => {
        toast("Objednávka odeslaná");
        onClose();
      },
    });
  };

  return (
    <form className="form" onSubmit={submit}>
      <p>Kolik kusů vzít ze kterého skladu. Návrh můžete změnit.</p>
      <table className="picking">
        <thead>
          <tr>
            <th>Produkt</th>
            {plan.warehouses.map((warehouse) => (
              <th key={warehouse.id}>{warehouse.name}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {order.items.map((item) => (
            <tr key={item.product.id}>
              <td>
                {item.product.name}
                <small className={picked(item.product.id) === item.quantity ? undefined : "problem"}>
                  vybráno {picked(item.product.id)} z {item.quantity}
                </small>
              </td>
              {plan.warehouses.map((warehouse) => {
                const row = plan.rows.find(
                  (r) => r.product_id === item.product.id && r.warehouse_id === warehouse.id,
                )!;
                const id = key(item.product.id, warehouse.id);
                return (
                  <td key={warehouse.id}>
                    <input
                      type="number"
                      className="short"
                      min={0}
                      max={row.in_stock}
                      aria-label={`${item.product.name}, ${warehouse.name}`}
                      value={Number.isNaN(picks[id]) ? "" : picks[id]}
                      onChange={(e) => setPicks({ ...picks, [id]: e.target.valueAsNumber })}
                    />
                    <small>leží tam {row.in_stock}</small>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      {used.length > 1 && (
        <p className="notice">Zboží jde z více skladů, bude to víc balíků i víc poštovného.</p>
      )}
      <ErrorBox error={ship.error} />
      <div className="actions">
        <button className="primary" disabled={ship.isPending || !complete}>
          Odeslat a odečíst ze skladu
        </button>
        <button type="button" onClick={onClose}>
          Zpět
        </button>
      </div>
    </form>
  );
}
