import { Plus } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { useCustomers } from "../api/hooks";
import { CustomerDialog } from "../components/CustomerForm";
import { useToast } from "../components/Toast";
import { Empty, Loaded, PageHeader } from "../components/ui";

export function CustomersPage() {
  const [search, setSearch] = useState("");
  const [inactive, setInactive] = useState(false);
  const [adding, setAdding] = useState(false);
  const customers = useCustomers({ search, include_inactive: inactive });
  const toast = useToast();

  return (
    <>
      <PageHeader title="Zákazníci">
        <button type="button" className="primary" onClick={() => setAdding(true)}>
          <Plus size={18} aria-hidden /> Nový zákazník
        </button>
      </PageHeader>
      <div className="filters">
        <input
          type="search"
          aria-label="Hledat zákazníka"
          placeholder="Jméno, e-mail nebo telefon"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
        <label className="check">
          <input type="checkbox" checked={inactive} onChange={(e) => setInactive(e.target.checked)} />
          I neaktivní
        </label>
      </div>
      <Loaded query={customers}>
        {(items) =>
          items.length === 0 ? (
            <Empty>Žádný zákazník tomu neodpovídá.</Empty>
          ) : (
            <table className="stack">
              <thead>
                <tr>
                  <th>Jméno</th>
                  <th>E-mail</th>
                  <th>Telefon</th>
                  <th>Adresa</th>
                </tr>
              </thead>
              <tbody>
                {items.map((customer) => (
                  <tr key={customer.id}>
                    <td className="lead">
                      <Link to={`/zakaznici/${customer.id}`}>{customer.name}</Link>
                      {!customer.active && <small>neaktivní</small>}
                    </td>
                    <td data-label="E-mail">{customer.email}</td>
                    <td data-label="Telefon">{customer.phone}</td>
                    <td data-label="Adresa">{customer.address}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )
        }
      </Loaded>
      {adding && (
        <CustomerDialog
          onClose={() => setAdding(false)}
          onSaved={() => {
            setAdding(false);
            toast("Zákazník založený");
          }}
        />
      )}
    </>
  );
}
