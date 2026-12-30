import { Plus } from "lucide-react";
import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import { useOrders } from "../api/hooks";
import type { OrderStatus } from "../api/types";
import { OrdersTable } from "../components/OrdersTable";
import { Empty, Loaded, PageHeader } from "../components/ui";
import { ORDER_STATUS } from "../format";

export function OrdersPage() {
  const [params, setParams] = useSearchParams();
  const status = params.get("stav") as OrderStatus | null;
  const [search, setSearch] = useState("");
  const [limit, setLimit] = useState(50);
  const orders = useOrders({ search, status: status ? [status] : [], limit });

  return (
    <>
      <PageHeader title="Objednávky">
        <Link className="button primary" to="/objednavky/nova">
          <Plus size={18} aria-hidden /> Nová objednávka
        </Link>
      </PageHeader>
      <div className="filters">
        <input
          type="search"
          aria-label="Hledat objednávku"
          placeholder="Číslo nebo zákazník"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
        <div className="segments" role="group" aria-label="Stav objednávky">
          {[null, ...(Object.keys(ORDER_STATUS) as OrderStatus[])].map((value) => (
            <button
              key={value ?? "all"}
              type="button"
              aria-pressed={status === value}
              onClick={() => setParams(value ? { stav: value } : {}, { replace: true })}
            >
              {value ? ORDER_STATUS[value] : "Všechny"}
            </button>
          ))}
        </div>
      </div>
      <Loaded query={orders}>
        {(page) =>
          page.total === 0 ? (
            <Empty>Žádná objednávka tomu neodpovídá.</Empty>
          ) : (
            <>
              <OrdersTable orders={page.items} />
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
