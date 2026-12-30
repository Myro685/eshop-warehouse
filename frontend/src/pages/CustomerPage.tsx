import { Pencil, Plus } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router";
import { useCustomer, useOrders } from "../api/hooks";
import { CustomerDialog } from "../components/CustomerForm";
import { OrdersTable } from "../components/OrdersTable";
import { useToast } from "../components/Toast";
import { Loaded, PageHeader } from "../components/ui";

export function CustomerPage() {
  const id = useParams().id!;
  const [editing, setEditing] = useState(false);
  const customer = useCustomer(id);
  const orders = useOrders({ customer_id: Number(id), limit: 200 });
  const toast = useToast();

  return (
    <Loaded query={customer}>
      {(data) => (
        <>
          <PageHeader title={data.name}>
            <button type="button" onClick={() => setEditing(true)}>
              <Pencil size={18} aria-hidden /> Upravit
            </button>
            {data.active && (
              <Link className="button primary" to={`/objednavky/nova?zakaznik=${id}`}>
                <Plus size={18} aria-hidden /> Nová objednávka
              </Link>
            )}
          </PageHeader>
          {!data.active && <p className="notice">Zákazník je neaktivní. Jeho objednávky zůstávají.</p>}
          <section className="panel">
            <dl>
              <dt>E-mail</dt>
              <dd>{data.email}</dd>
              <dt>Telefon</dt>
              <dd>{data.phone || "Nevyplněný"}</dd>
              <dt>Adresa</dt>
              <dd>{data.address || "Nevyplněná"}</dd>
            </dl>
          </section>
          <section className="panel">
            <h2>Objednávky</h2>
            <Loaded query={orders}>
              {(page) =>
                page.total === 0 ? (
                  <p className="muted">Zatím nic neobjednal.</p>
                ) : (
                  <OrdersTable orders={page.items} showCustomer={false} />
                )
              }
            </Loaded>
          </section>
          {editing && (
            <CustomerDialog
              customer={data}
              onClose={() => setEditing(false)}
              onSaved={() => {
                setEditing(false);
                toast("Zákazník uložený");
              }}
            />
          )}
        </>
      )}
    </Loaded>
  );
}
