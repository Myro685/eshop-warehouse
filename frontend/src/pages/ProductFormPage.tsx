import { type FormEvent, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { api } from "../api/client";
import { useCategories, useProduct, useSave } from "../api/hooks";
import type { Product, ProductInput, ProductOverview } from "../api/types";
import { useToast } from "../components/Toast";
import { ErrorBox, Field, Loaded, PageHeader } from "../components/ui";

const EMPTY: ProductInput = {
  code: "",
  name: "",
  description: "",
  purchase_price: "",
  sale_price: "",
  min_stock: 0,
  variant_group: null,
  category_ids: [],
  active: true,
};

const toInput = ({ id: _id, categories, ...rest }: Product): ProductInput => ({
  ...rest,
  category_ids: categories.map((category) => category.id),
});

/** Nový produkt, úprava, nebo nová varianta (?varianta=ID předvyplní údaje podle vzoru). */
export function ProductFormPage() {
  const { id } = useParams();
  const [params] = useSearchParams();
  const template = params.get("varianta");
  if (id) return <FromProduct id={id} build={toInput} editedId={id} />;
  if (template) {
    return (
      <FromProduct
        id={template}
        build={(product) => ({
          ...toInput(product),
          code: "",
          variant_group: product.variant_group ?? product.name,
          active: true,
        })}
      />
    );
  }
  return <ProductForm initial={EMPTY} />;
}

function FromProduct({
  id,
  build,
  editedId,
}: {
  id: string;
  build: (product: Product) => ProductInput;
  editedId?: string;
}) {
  const query = useProduct(id);
  return (
    <Loaded query={query}>
      {({ product }) => <ProductForm initial={build(product)} editedId={editedId} />}
    </Loaded>
  );
}

function ProductForm({ initial, editedId }: { initial: ProductInput; editedId?: string }) {
  const [form, setForm] = useState(initial);
  const categories = useCategories();
  const navigate = useNavigate();
  const toast = useToast();
  const save = useSave((input: ProductInput) =>
    editedId
      ? api.put<ProductOverview>(`/products/${editedId}`, input)
      : api.post<ProductOverview>("/products", input),
  );

  const set = <K extends keyof ProductInput>(key: K, value: ProductInput[K]) =>
    setForm((current) => ({ ...current, [key]: value }));

  const toggleCategory = (id: number) =>
    set(
      "category_ids",
      form.category_ids.includes(id)
        ? form.category_ids.filter((other) => other !== id)
        : [...form.category_ids, id],
    );

  const submit = (event: FormEvent) => {
    event.preventDefault();
    save.mutate(form, {
      onSuccess: ({ product }) => {
        toast(editedId ? "Produkt uložený" : "Produkt založený");
        navigate(`/produkty/${product.id}`, { replace: true });
      },
    });
  };

  return (
    <>
      <PageHeader title={editedId ? `Upravit: ${initial.name}` : "Nový produkt"} />
      <form className="panel form" onSubmit={submit}>
        <div className="row">
          <Field label="Název">
            <input required maxLength={160} value={form.name} onChange={(e) => set("name", e.target.value)} />
          </Field>
          <Field label="Kód">
            <input required maxLength={40} value={form.code} onChange={(e) => set("code", e.target.value)} />
          </Field>
        </div>
        <Field label="Popis">
          <textarea rows={3} maxLength={2000} value={form.description} onChange={(e) => set("description", e.target.value)} />
        </Field>
        <div className="row">
          <Field label="Nákupní cena (Kč)">
            <input type="number" required min={0} step="0.01" value={form.purchase_price} onChange={(e) => set("purchase_price", e.target.value)} />
          </Field>
          <Field label="Prodejní cena (Kč)" hint="Změna platí jen pro nové objednávky.">
            <input type="number" required min={0} step="0.01" value={form.sale_price} onChange={(e) => set("sale_price", e.target.value)} />
          </Field>
          <Field label="Minimální zásoba" hint="Pod ní se objeví na přehledu.">
            <input type="number" required min={0} max={100000} value={form.min_stock} onChange={(e) => set("min_stock", e.target.valueAsNumber || 0)} />
          </Field>
        </div>
        <fieldset>
          <legend>Kategorie</legend>
          {categories.data?.map((category) => (
            <label key={category.id} className="check">
              <input
                type="checkbox"
                checked={form.category_ids.includes(category.id)}
                onChange={() => toggleCategory(category.id)}
              />
              {category.name}
            </label>
          ))}
          {categories.data?.length === 0 && <Link to="/kategorie">Nejdřív založte kategorii</Link>}
        </fieldset>
        <Field label="Řada (nepovinné)" hint="Stejná řada spojí varianty, třeba Káča červená a modrá.">
          <input maxLength={80} value={form.variant_group ?? ""} onChange={(e) => set("variant_group", e.target.value || null)} />
        </Field>
        {editedId && (
          <label className="check">
            <input type="checkbox" checked={form.active} onChange={(e) => set("active", e.target.checked)} />
            Produkt se prodává (odškrtnutím ho vyřadíte, historie zůstane)
          </label>
        )}
        <ErrorBox error={save.error} />
        <div className="actions">
          <button className="primary" disabled={save.isPending}>
            {editedId ? "Uložit produkt" : "Založit produkt"}
          </button>
          <button type="button" onClick={() => navigate(-1)}>
            Zpět
          </button>
        </div>
      </form>
    </>
  );
}
