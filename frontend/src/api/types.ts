// Tvary dat z API. Odpovídají souboru backend/app/api/schemas.py.
// Částky chodí jako text ("149.00"), aby se neztratila přesnost.

export type StockStatus = "ok" | "low" | "out";
export type OrderStatus = "new" | "paid" | "shipped" | "cancelled";
export type MovementType = "receipt" | "issue" | "transfer_out" | "transfer_in" | "stocktake";
export type OrderEventType = "created" | "changed" | "paid" | "settled" | "shipped" | "cancelled";

export interface Page<T> {
  items: T[];
  total: number;
}

export interface Category {
  id: number;
  name: string;
}

export interface CategoryWithCount extends Category {
  product_count: number;
}

export interface Warehouse {
  id: number;
  code: string;
  name: string;
}

export interface Product {
  id: number;
  code: string;
  name: string;
  description: string;
  purchase_price: string;
  sale_price: string;
  min_stock: number;
  variant_group: string | null;
  active: boolean;
  categories: Category[];
}

export interface ProductOverview {
  product: Product;
  stock: { warehouse: Warehouse; quantity: number }[];
  on_hand: number;
  reserved: number;
  available: number;
  status: StockStatus;
}

export interface ProductInput {
  code: string;
  name: string;
  description: string;
  purchase_price: string;
  sale_price: string;
  min_stock: number;
  variant_group: string | null;
  category_ids: number[];
  active: boolean;
}

export interface ProductRef {
  id: number;
  code: string;
  name: string;
}

export interface Movement {
  id: number;
  created_at: string;
  type: MovementType;
  product: ProductRef;
  warehouse: Warehouse;
  other_warehouse: Warehouse | null;
  order_id: number | null;
  change: number;
  balance_after: number;
  note: string;
}

export interface CustomerInput {
  name: string;
  email: string;
  phone: string;
  address: string;
  active: boolean;
}

export interface Customer extends CustomerInput {
  id: number;
}

export interface OrderSummary {
  id: number;
  number: string;
  status: OrderStatus;
  customer: Customer;
  total: string;
  balance: string;
  created_at: string;
  shipped_at: string | null;
}

export interface Order extends OrderSummary {
  note: string;
  paid_amount: string;
  items: { product: ProductRef; quantity: number; unit_price: string }[];
  events: { type: OrderEventType; note: string; created_at: string }[];
}

export interface OrderLineInput {
  product_id: number;
  quantity: number;
  unit_price: string | null;
}

export interface PickingPlan {
  warehouses: Warehouse[];
  rows: { product_id: number; warehouse_id: number; in_stock: number; suggested: number }[];
  is_split: boolean;
}

export interface Turnover {
  year: number;
  month: number;
  total: string;
  pieces: number;
  orders: number;
  categories: {
    category_id: number | null;
    category_name: string | null;
    amount: string;
    pieces: number;
  }[];
}

export interface Shortage {
  product_id: number;
  product_name: string;
  requested: number;
  available: number;
}
