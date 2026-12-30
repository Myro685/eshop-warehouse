import { PackagePlus, Plus } from "lucide-react";
import { Link } from "react-router";
import { useOrders, useToReorder, useTurnover } from "../api/hooks";
import type { OrderSummary } from "../api/types";
import { StockBar } from "../components/Stock";
import { Empty, Loaded, PageHeader, StockTag } from "../components/ui";
import { formatMoney, formatMonth, pieces, plural } from "../format";

function OrderList({ orders, empty }: { orders: OrderSummary[]; empty: string }) {
  if (orders.length === 0) return <p className="muted">{empty}</p>;
  return (
    <ul className="plain-list order-list">
      {orders.map((order) => (
        <li key={order.id}>
          <Link to={`/objednavky/${order.id}`}>{order.number}</Link>
          <span className="num">{formatMoney(order.total)}</span>
          <span>{order.customer.name}</span>
        </li>
      ))}
    </ul>
  );
}

export function OverviewPage() {
  const now = new Date();
  const toReorder = useToReorder();
  const toShip = useOrders({ status: ["paid"] });
  const toPay = useOrders({ status: ["new"] });
  const turnover = useTurnover(now.getFullYear(), now.getMonth() + 1);

  return (
    <>
      <PageHeader title="Přehled">
        <Link className="button primary" to="/objednavky/nova">
          <Plus size={18} aria-hidden /> Nová objednávka
        </Link>
      </PageHeader>

      <div className="columns">
        <section className="panel">
          <h2>Co doobjednat</h2>
          <Loaded query={toReorder}>
            {(products) =>
              products.length === 0 ? (
                <Empty>Všechno je nad minimem, není co objednávat.</Empty>
              ) : (
                <ul className="reorder-list">
                  {products.map((overview) => (
                    <li key={overview.product.id} className={`edge-${overview.status}`}>
                      <div>
                        <div className="name-and-tag">
                          <Link to={`/produkty/${overview.product.id}`}>{overview.product.name}</Link>
                          <StockTag status={overview.status} />
                        </div>
                        <p>
                          Volných {Math.max(overview.available, 0)}, minimum{" "}
                          {overview.product.min_stock}. Chybí{" "}
                          {pieces(overview.product.min_stock - overview.available)}.
                        </p>
                      </div>
                      <StockBar overview={overview} />
                      <Link
                        className="button"
                        to={`/sklad/prijem?produkt=${overview.product.id}`}
                        aria-label={`Přijmout na sklad: ${overview.product.name}`}
                      >
                        <PackagePlus size={18} aria-hidden /> Přijmout
                      </Link>
                    </li>
                  ))}
                </ul>
              )
            }
          </Loaded>
        </section>

        <div>
          <section className="panel">
            <h2>K odeslání</h2>
            <Loaded query={toShip}>
              {(page) => <OrderList orders={page.items} empty="Nic nečeká na odeslání." />}
            </Loaded>
          </section>
          <section className="panel">
            <h2>Čeká na platbu</h2>
            <Loaded query={toPay}>
              {(page) => <OrderList orders={page.items} empty="Všechno je zaplacené." />}
            </Loaded>
          </section>
          <section className="panel">
            <h2>Obrat, {formatMonth(now.getFullYear(), now.getMonth() + 1)}</h2>
            <Loaded query={turnover}>
              {(data) => (
                <p>
                  <strong className="amount">{formatMoney(data.total)}</strong>
                  {plural(data.orders, "odeslaná objednávka", "odeslané objednávky", "odeslaných objednávek")}.{" "}
                  <Link to="/obrat">Podle kategorií</Link>
                </p>
              )}
            </Loaded>
          </section>
        </div>
      </div>
    </>
  );
}
