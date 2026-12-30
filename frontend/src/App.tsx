import { Route, Routes } from "react-router";
import { Layout, MenuPage } from "./components/Layout";
import { CategoriesPage } from "./pages/CategoriesPage";
import { CustomerPage } from "./pages/CustomerPage";
import { CustomersPage } from "./pages/CustomersPage";
import { MovementsPage } from "./pages/MovementsPage";
import { OrderEditPage, OrderNewPage } from "./pages/OrderEditor";
import { OrderPage } from "./pages/OrderPage";
import { OrdersPage } from "./pages/OrdersPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ProductFormPage } from "./pages/ProductFormPage";
import { ProductPage } from "./pages/ProductPage";
import { ProductsPage } from "./pages/ProductsPage";
import { StockDocumentPage } from "./pages/StockDocumentPage";
import { StocktakePage } from "./pages/StocktakePage";
import { TurnoverPage } from "./pages/TurnoverPage";

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<OverviewPage />} />
        <Route path="objednavky" element={<OrdersPage />} />
        <Route path="objednavky/nova" element={<OrderNewPage />} />
        <Route path="objednavky/:id" element={<OrderPage />} />
        <Route path="objednavky/:id/upravit" element={<OrderEditPage />} />
        <Route path="produkty" element={<ProductsPage />} />
        <Route path="produkty/novy" element={<ProductFormPage />} />
        <Route path="produkty/:id" element={<ProductPage />} />
        <Route path="produkty/:id/upravit" element={<ProductFormPage />} />
        <Route path="kategorie" element={<CategoriesPage />} />
        <Route path="zakaznici" element={<CustomersPage />} />
        <Route path="zakaznici/:id" element={<CustomerPage />} />
        <Route path="sklad" element={<MenuPage group="sklad" />} />
        <Route path="sklad/prijem" element={<StockDocumentPage key="receipt" mode="receipt" />} />
        <Route path="sklad/presun" element={<StockDocumentPage key="transfer" mode="transfer" />} />
        <Route path="sklad/inventura" element={<StocktakePage />} />
        <Route path="sklad/pohyby" element={<MovementsPage />} />
        <Route path="obrat" element={<TurnoverPage />} />
        <Route path="dalsi" element={<MenuPage group="dalsi" />} />
        <Route path="*" element={<h1>Tahle stránka neexistuje</h1>} />
      </Route>
    </Routes>
  );
}
