import { ArrowLeftRight, PackagePlus, Pencil } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router";
import { useMovements, useOrders, useProduct, useVariants } from "../api/hooks";
import { MovementsTable } from "../components/MovementsTable";
import { OrdersTable } from "../components/OrdersTable";
import { Shelves } from "../components/Stock";
import { Loaded, PageHeader, StockTag } from "../components/ui";
import { formatMoney, pieces } from "../format";

export function ProductPage() {
  const id = useParams().id!;
  const [limit, setLimit] = useState(20);
  const query = useProduct(id);
  const variants = useVariants(id);
  const openOrders = useOrders({ product_id: Number(id), status: ["new", "paid"] });
  const movements = useMovements({ product_id: id, limit });

  return (
    <Loaded query={query}>
      {(overview) => {
        const { product } = overview;
        return (
          <>
            <PageHeader title={product.name}>
              <Link className="button" to={`/sklad/prijem?produkt=${id}`}>
                <PackagePlus size={18} aria-hidden /> Přijmout
              </Link>
              <Link className="button" to={`/sklad/presun?produkt=${id}`}>
                <ArrowLeftRight size={18} aria-hidden /> Přesunout
              </Link>
              <Link className="button" to={`/produkty/${id}/upravit`}>
                <Pencil size={18} aria-hidden /> Upravit
              </Link>
            </PageHeader>
            {!product.active && <p className="notice">Produkt je vyřazený, nejde ho objednat.</p>}

            <section className="panel">
              <h2>
                Kde zboží leží <StockTag status={overview.status} />
              </h2>
              <Shelves overview={overview} />
              <p>
                Celkem {pieces(overview.on_hand)}, z toho zamluveno {overview.reserved}. K prodeji
                zbývá <strong>{overview.available}</strong>, minimum je {product.min_stock}.
              </p>
            </section>

            <div className="columns even">
              <section className="panel">
                <h2>Údaje</h2>
                {product.description && <p>{product.description}</p>}
                <dl>
                  <dt>Kód</dt>
                  <dd>{product.code}</dd>
                  <dt>Prodejní cena</dt>
                  <dd>{formatMoney(product.sale_price)}</dd>
                  <dt>Nákupní cena</dt>
                  <dd>{formatMoney(product.purchase_price)}</dd>
                  <dt>Kategorie</dt>
                  <dd>
                    {product.categories.length === 0 && "Žádná"}
                    {product.categories.map((category) => (
                      <Link key={category.id} className="chip" to={`/produkty?kategorie=${category.id}`}>
                        {category.name}
                      </Link>
                    ))}
                  </dd>
                </dl>
              </section>
              <section className="panel">
                <h2>Další varianty{product.variant_group && `: ${product.variant_group}`}</h2>
                <ul className="plain-list">
                  {variants.data?.map((variant) => (
                    <li key={variant.product.id}>
                      <Link to={`/produkty/${variant.product.id}`}>{variant.product.name}</Link>
                      <span className="num">volných {variant.available}</span>
                    </li>
                  ))}
                </ul>
                {variants.data?.length === 0 && (
                  <p className="muted">Produkt nemá jinou barvu ani velikost.</p>
                )}
                <Link className="button" to={`/produkty/novy?varianta=${id}`}>
                  Přidat variantu
                </Link>
              </section>
            </div>

            {openOrders.data && openOrders.data.total > 0 && (
              <section className="panel">
                <h2>Kdo ho má zamluvený</h2>
                <OrdersTable orders={openOrders.data.items} />
              </section>
            )}

            <section className="panel">
              <h2>Historie pohybů</h2>
              <Loaded query={movements}>
                {(page) =>
                  page.total === 0 ? (
                    <p className="muted">Zatím se nic nestalo. Začněte příjmem na sklad.</p>
                  ) : (
                    <>
                      <MovementsTable movements={page.items} showProduct={false} />
                      {page.total > page.items.length && (
                        <button type="button" onClick={() => setLimit(limit + 50)}>
                          Načíst starší
                        </button>
                      )}
                    </>
                  )
                }
              </Loaded>
            </section>
          </>
        );
      }}
    </Loaded>
  );
}
