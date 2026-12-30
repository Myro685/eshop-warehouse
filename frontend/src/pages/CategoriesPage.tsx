import { Pencil, Trash2 } from "lucide-react";
import { type FormEvent, useState } from "react";
import { Link } from "react-router";
import { api } from "../api/client";
import { useCategories, useSave } from "../api/hooks";
import type { Category, CategoryWithCount } from "../api/types";
import { useToast } from "../components/Toast";
import { Dialog, Empty, ErrorBox, Field, Loaded, PageHeader } from "../components/ui";
import { plural } from "../format";

export function CategoriesPage() {
  const categories = useCategories();
  const [name, setName] = useState("");
  const [renamed, setRenamed] = useState<CategoryWithCount>();
  const toast = useToast();
  const create = useSave((input: { name: string }) => api.post<Category>("/categories", input));
  const remove = useSave((id: number) => api.delete(`/categories/${id}`));

  const submit = (event: FormEvent) => {
    event.preventDefault();
    remove.reset();
    create.mutate(
      { name },
      {
        onSuccess: () => {
          setName("");
          toast("Kategorie založená");
        },
      },
    );
  };

  return (
    <>
      <PageHeader title="Kategorie" />
      <form className="inline-form" onSubmit={submit}>
        <Field label="Nová kategorie">
          <input required maxLength={80} value={name} onChange={(e) => setName(e.target.value)} />
        </Field>
        <button className="primary" disabled={create.isPending}>
          Založit kategorii
        </button>
      </form>
      <ErrorBox error={create.error ?? remove.error} />
      <Loaded query={categories}>
        {(items) =>
          items.length === 0 ? (
            <Empty>Zatím tu žádná kategorie není.</Empty>
          ) : (
            <ul className="plain-list panel">
              {items.map((category) => (
                <li key={category.id}>
                  <Link to={`/produkty?kategorie=${category.id}`}>{category.name}</Link>
                  <span>{plural(category.product_count, "produkt", "produkty", "produktů")}</span>
                  <span className="actions">
                    <button type="button" aria-label={`Přejmenovat ${category.name}`} onClick={() => setRenamed(category)}>
                      <Pencil size={18} aria-hidden />
                    </button>
                    <button
                      type="button"
                      aria-label={`Smazat ${category.name}`}
                      disabled={category.product_count > 0}
                      title={category.product_count > 0 ? "Smazat jde jen prázdnou kategorii" : undefined}
                      onClick={() => remove.mutate(category.id, { onSuccess: () => toast("Kategorie smazaná") })}
                    >
                      <Trash2 size={18} aria-hidden />
                    </button>
                  </span>
                </li>
              ))}
            </ul>
          )
        }
      </Loaded>
      {renamed && <RenameDialog category={renamed} onClose={() => setRenamed(undefined)} />}
    </>
  );
}

function RenameDialog({ category, onClose }: { category: Category; onClose: () => void }) {
  const [name, setName] = useState(category.name);
  const toast = useToast();
  const save = useSave(() => api.put<Category>(`/categories/${category.id}`, { name }));
  return (
    <Dialog title="Přejmenovat kategorii" onClose={onClose}>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          save.mutate(undefined, {
            onSuccess: () => {
              toast("Kategorie přejmenovaná");
              onClose();
            },
          });
        }}
      >
        <Field label="Název">
          <input required maxLength={80} value={name} onChange={(e) => setName(e.target.value)} />
        </Field>
        <ErrorBox error={save.error} />
        <div className="actions">
          <button className="primary">Přejmenovat</button>
          <button type="button" onClick={onClose}>
            Zpět
          </button>
        </div>
      </form>
    </Dialog>
  );
}
