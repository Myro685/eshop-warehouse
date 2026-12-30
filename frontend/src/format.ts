import type { MovementType, OrderEventType, OrderStatus, StockStatus } from "./api/types";

const money = new Intl.NumberFormat("cs-CZ", {
  style: "currency",
  currency: "CZK",
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
});
const day = new Intl.DateTimeFormat("cs-CZ", { day: "numeric", month: "numeric", year: "numeric" });
const dayAndTime = new Intl.DateTimeFormat("cs-CZ", {
  day: "numeric",
  month: "numeric",
  year: "numeric",
  hour: "numeric",
  minute: "2-digit",
});
const monthName = new Intl.DateTimeFormat("cs-CZ", { month: "long", year: "numeric" });

export const formatMoney = (amount: string | number) => money.format(Number(amount));
export const formatDate = (value: string) => day.format(new Date(value));
export const formatDateTime = (value: string) => dayAndTime.format(new Date(value));
export const formatMonth = (year: number, month: number) =>
  monthName.format(new Date(year, month - 1, 1));

/** 1 kus, 2 kusy, 5 kusů */
export function plural(count: number, one: string, few: string, many: string): string {
  const n = Math.abs(count);
  const word = n === 1 ? one : n >= 2 && n <= 4 ? few : many;
  return `${count.toLocaleString("cs-CZ")} ${word}`;
}

export const pieces = (count: number) => plural(count, "kus", "kusy", "kusů");
export const signed = (count: number) =>
  count > 0 ? `+${count}` : count < 0 ? `−${-count}` : "0";

export const ORDER_STATUS: Record<OrderStatus, string> = {
  new: "Čeká na platbu",
  paid: "K odeslání",
  shipped: "Odeslaná",
  cancelled: "Zrušená",
};

export const STOCK_STATUS: Record<StockStatus, string> = {
  ok: "Dost",
  low: "Pod minimem",
  out: "Není co prodat",
};

export const MOVEMENT_TYPE: Record<MovementType, string> = {
  receipt: "Příjem",
  issue: "Výdej",
  transfer_out: "Přesun, odchod",
  transfer_in: "Přesun, příchod",
  stocktake: "Inventura",
};

export const ORDER_EVENT: Record<OrderEventType, string> = {
  created: "Přijatá, zboží rezervované",
  changed: "Změněná",
  paid: "Zaplacená",
  settled: "Vyrovnaná",
  shipped: "Odeslaná",
  cancelled: "Zrušená, rezervace uvolněná",
};
