import { type ReactNode, useEffect, useRef } from "react";
import { ApiError } from "../api/client";
import type { OrderStatus, StockStatus } from "../api/types";
import { ORDER_STATUS, STOCK_STATUS } from "../format";

export function PageHeader({ title, children }: { title: ReactNode; children?: ReactNode }) {
  return (
    <header className="page-header">
      <h1>{title}</h1>
      {children && <div className="actions">{children}</div>}
    </header>
  );
}

export function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: ReactNode;
  children: ReactNode;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
      {hint && <small>{hint}</small>}
    </label>
  );
}

/** Chyba ze serveru. Když chybí zboží, vypíše u každého produktu, kolik ho je. */
export function ErrorBox({ error }: { error: unknown }) {
  if (!error) return null;
  const shortages = error instanceof ApiError ? error.shortages : [];
  return (
    <div className="error-box" role="alert">
      <strong>{error instanceof Error ? error.message : "Něco se nepovedlo."}</strong>
      {shortages.length > 0 && (
        <ul>
          {shortages.map((s) => (
            <li key={s.product_id}>
              {s.product_name}: potřeba {s.requested}, k dispozici {s.available}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** Ukáže načítání nebo chybu, a teprve pak obsah. */
export function Loaded<T>({
  query,
  children,
}: {
  query: { data: T | undefined; error: unknown };
  children: (data: T) => ReactNode;
}) {
  if (query.data !== undefined) return <>{children(query.data)}</>;
  if (query.error) return <ErrorBox error={query.error} />;
  return <p className="muted">Načítám…</p>;
}

export const Empty = ({ children }: { children: ReactNode }) => (
  <div className="empty">{children}</div>
);

export const StockTag = ({ status }: { status: StockStatus }) => (
  <span className={`tag stock-${status}`}>{STOCK_STATUS[status]}</span>
);

export const OrderTag = ({ status }: { status: OrderStatus }) => (
  <span className={`tag order-${status}`}>{ORDER_STATUS[status]}</span>
);

export function Dialog({
  title,
  onClose,
  children,
}: {
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);

  return (
    <dialog
      ref={ref}
      aria-label={title}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
    >
      <h2>{title}</h2>
      {children}
    </dialog>
  );
}
