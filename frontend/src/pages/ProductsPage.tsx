import { Plus } from "lucide-react";
import { Link, useSearchParams } from "react-router";
import { useCategories, useProducts } from "../api/hooks";
import type { StockStatus } from "../api/types";
import { StockBar } from "../components/Stock";
import { Empty, Loaded, PageHeader, StockTag } from "../components/ui";
import { formatMoney, plural } from "../format";

export function ProductsPage() {
  // Filtry jsou v adrese, takže přežijí návrat zpět a dají se poslat odkazem.
  const [params, setParams] = useSearchParams();
  const set = (name: string, value: string) =>
    setParams(
      (current) => {
        if (value) current.set(name, value);
        else current.delete(name);
        return current;
      },
      { replace: true },
    );
  const categories = useCategories();
  const products = useProducts({
    search: params.get("hledat") ?? "",
    category_id: params.get("kategorie") ?? "",
    status: (params.get("stav") ?? "") as StockStatus | "",
    include_inactive: params.has("vyrazene"),
  });

  return (
    <>
      <PageHeader title="Produkty">
        <Link className="button primary" to="/produkty/novy">
          <Plus size={18} aria-hidden /> Nový produkt
        </Link>
      </PageHeader>

      <div className="filters">
        <input
          type="search"
          aria-label="Hledat produkt"
          placeholder="Název nebo kód"
          value={params.get("hledat") ?? ""}
          onChange={(event) => set("hledat", event.target.value)}
        />
        <select
          aria-label="Kategorie"
          value={params.get("kategorie") ?? ""}
          onChange={(event) => set("kategorie", event.target.value)}
        >
          <option value="">Všechny kategorie</option>
          {categories.data?.map((category) => (
            <option key={category.id} value={category.id}>
              {category.name}
            </option>
          ))}
        </select>
        <select
          aria-label="Stav zásoby"
          value={params.get("stav") ?? ""}
          onChange={(event) => set("stav", event.target.value)}
        >
          <option value="">Jakákoliv zásoba</option>
          <option value="ok">Dost</option>
          <option value="low">Pod minimem</option>
          <option value="out">Není co prodat</option>
        </select>
        <label className="check">
          <input
            type="checkbox"
            checked={params.has("vyrazene")}
            onChange={(event) => set("vyrazene", event.target.checked ? "1" : "")}
          />
          I vyřazené
        </label>
      </div>

      <Loaded query={products}>
        {(items) =>
          items.length === 0 ? (
            <Empty>Tomuhle výběru nic neodpovídá. Zkuste změnit filtr.</Empty>
          ) : (
            <>
              <p className="muted">
                {plural(items.length, "produkt", "produkty", "produktů")}. Jedna kostka je jeden kus,
                vybledlé jsou zamluvené v objednávkách, svislá čára je minimum.
              </p>
              <table className="stack products">
                <thead>
                  <tr>
                    <th>Produkt</th>
                    <th>Zásoba</th>
                    <th className="num">Volných</th>
                    <th className="num">Cena</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((overview) => (
                    <tr key={overview.product.id}>
                      <td className="lead">
                        <Link to={`/produkty/${overview.product.id}`}>{overview.product.name}</Link>
                        <small>
                          {overview.product.code}
                          {!overview.product.active && ", vyřazený"}
                        </small>
                      </td>
                      <td>
                        <StockBar overview={overview} />
                      </td>
                      <td data-label="Volných" className="num">
                        <strong>{overview.available}</strong>
                        {overview.status !== "ok" && <StockTag status={overview.status} />}
                      </td>
                      <td data-label="Cena" className="num">
                        {formatMoney(overview.product.sale_price)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )
        }
      </Loaded>
    </>
  );
}
