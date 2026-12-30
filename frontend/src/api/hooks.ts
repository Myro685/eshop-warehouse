import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./client";
import type {
  CategoryWithCount,
  Customer,
  Movement,
  MovementType,
  Order,
  OrderStatus,
  OrderSummary,
  Page,
  PickingPlan,
  ProductOverview,
  StockStatus,
  Turnover,
  Warehouse,
} from "./types";

export interface ProductFilters {
  search?: string;
  category_id?: string;
  status?: StockStatus | "";
  include_inactive?: boolean;
}

export interface OrderFilters {
  search?: string;
  status?: OrderStatus[];
  customer_id?: number;
  product_id?: number;
  limit?: number;
}

export interface MovementFilters {
  product_id?: string | number;
  warehouse_id?: string;
  order_id?: number;
  type?: MovementType | "";
  date_from?: string;
  date_to?: string;
  limit?: number;
}

export const useProducts = (filters: ProductFilters = {}) =>
  useQuery({
    queryKey: ["products", filters],
    queryFn: () => api.get<ProductOverview[]>("/products", { ...filters }),
    placeholderData: keepPreviousData,
  });

export const useToReorder = () =>
  useQuery({
    queryKey: ["products", "to-reorder"],
    queryFn: () => api.get<ProductOverview[]>("/products/to-reorder"),
  });

export const useProduct = (id: string) =>
  useQuery({
    queryKey: ["products", id],
    queryFn: () => api.get<ProductOverview>(`/products/${id}`),
  });

export const useVariants = (id: string) =>
  useQuery({
    queryKey: ["products", id, "variants"],
    queryFn: () => api.get<ProductOverview[]>(`/products/${id}/variants`),
  });

export const useCategories = () =>
  useQuery({
    queryKey: ["categories"],
    queryFn: () => api.get<CategoryWithCount[]>("/categories"),
  });

export const useWarehouses = () =>
  useQuery({
    queryKey: ["warehouses"],
    queryFn: () => api.get<Warehouse[]>("/warehouses"),
    staleTime: Infinity,
  });

export const useMovements = (filters: MovementFilters) =>
  useQuery({
    queryKey: ["movements", filters],
    queryFn: () => api.get<Page<Movement>>("/stock/movements", { ...filters }),
    placeholderData: keepPreviousData,
  });

export const useCustomers = (filters: { search?: string; include_inactive?: boolean } = {}) =>
  useQuery({
    queryKey: ["customers", filters],
    queryFn: () => api.get<Customer[]>("/customers", filters),
    placeholderData: keepPreviousData,
  });

export const useCustomer = (id: string) =>
  useQuery({
    queryKey: ["customers", id],
    queryFn: () => api.get<Customer>(`/customers/${id}`),
  });

export const useOrders = (filters: OrderFilters = {}) =>
  useQuery({
    queryKey: ["orders", filters],
    queryFn: () => api.get<Page<OrderSummary>>("/orders", { ...filters }),
    placeholderData: keepPreviousData,
  });

export const useOrder = (id: string) =>
  useQuery({
    queryKey: ["orders", id],
    queryFn: () => api.get<Order>(`/orders/${id}`),
  });

export const usePickingPlan = (id: number) =>
  useQuery({
    queryKey: ["orders", id, "picking-plan"],
    queryFn: () => api.get<PickingPlan>(`/orders/${id}/picking-plan`),
    retry: false,
    gcTime: 0,
  });

export const useTurnover = (year: number, month: number) =>
  useQuery({
    queryKey: ["turnover", year, month],
    queryFn: () => api.get<Turnover>("/reports/turnover", { year, month }),
    placeholderData: keepPreviousData,
  });

/**
 * Uložení změny. Po úspěchu se znovu načtou všechna data na obrazovce:
 * jedna akce (třeba expedice) mění objednávku, zásobu, pohyby i obrat naráz.
 */
export function useSave<Input, Result>(save: (input: Input) => Promise<Result>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: save,
    onSuccess: () => queryClient.invalidateQueries(),
  });
}
