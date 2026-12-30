import { type FormEvent, useState } from "react";
import { api } from "../api/client";
import { useSave } from "../api/hooks";
import type { Customer, CustomerInput } from "../api/types";
import { Dialog, ErrorBox, Field } from "./ui";

/** Nový zákazník, nebo úprava stávajícího. */
export function CustomerDialog({
  customer,
  onClose,
  onSaved,
}: {
  customer?: Customer;
  onClose: () => void;
  onSaved: (customer: Customer) => void;
}) {
  const [form, setForm] = useState<CustomerInput>({
    name: customer?.name ?? "",
    email: customer?.email ?? "",
    phone: customer?.phone ?? "",
    address: customer?.address ?? "",
    active: customer?.active ?? true,
  });
  const save = useSave((input: CustomerInput) =>
    customer
      ? api.put<Customer>(`/customers/${customer.id}`, input)
      : api.post<Customer>("/customers", input),
  );
  const set = (key: keyof CustomerInput, value: string | boolean) =>
    setForm((current) => ({ ...current, [key]: value }));

  const submit = (event: FormEvent) => {
    event.preventDefault();
    event.stopPropagation(); // dialog může být otevřený nad formulářem objednávky
    save.mutate(form, { onSuccess: onSaved });
  };

  return (
    <Dialog title={customer ? "Upravit zákazníka" : "Nový zákazník"} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <Field label="Jméno nebo firma">
          <input required maxLength={160} value={form.name} onChange={(e) => set("name", e.target.value)} />
        </Field>
        <Field label="E-mail">
          <input type="email" required value={form.email} onChange={(e) => set("email", e.target.value)} />
        </Field>
        <Field label="Telefon">
          <input type="tel" maxLength={30} value={form.phone} onChange={(e) => set("phone", e.target.value)} />
        </Field>
        <Field label="Adresa">
          <textarea rows={2} maxLength={500} value={form.address} onChange={(e) => set("address", e.target.value)} />
        </Field>
        {customer && (
          <label className="check">
            <input type="checkbox" checked={form.active} onChange={(e) => set("active", e.target.checked)} />
            Aktivní (neaktivnímu nejde založit objednávka)
          </label>
        )}
        <ErrorBox error={save.error} />
        <div className="actions">
          <button className="primary" disabled={save.isPending}>
            {customer ? "Uložit zákazníka" : "Založit zákazníka"}
          </button>
          <button type="button" onClick={onClose}>
            Zpět
          </button>
        </div>
      </form>
    </Dialog>
  );
}
