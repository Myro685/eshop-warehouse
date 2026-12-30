import { ChevronLeft, ChevronRight } from "lucide-react";
import { useSearchParams } from "react-router";
import { useTurnover } from "../api/hooks";
import { Empty, Loaded, PageHeader } from "../components/ui";
import { formatMoney, formatMonth, pieces, plural } from "../format";

export function TurnoverPage() {
  const now = new Date();
  const [params, setParams] = useSearchParams();
  const [year, month] = (params.get("mesic")?.split("-").map(Number) ?? [
    now.getFullYear(),
    now.getMonth() + 1,
  ]) as [number, number];
  const query = useTurnover(year, month);
  const isCurrent = year === now.getFullYear() && month === now.getMonth() + 1;

  const move = (by: number) => {
    const date = new Date(year, month - 1 + by, 1);
    const text = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`;
    setParams({ mesic: text }, { replace: true });
  };

  return (
    <>
      <PageHeader title="Obrat po kategoriích">
        <button type="button" aria-label="Předchozí měsíc" onClick={() => move(-1)}>
          <ChevronLeft size={18} aria-hidden />
        </button>
        <strong className="month">{formatMonth(year, month)}</strong>
        <button type="button" aria-label="Následující měsíc" disabled={isCurrent} onClick={() => move(1)}>
          <ChevronRight size={18} aria-hidden />
        </button>
      </PageHeader>
      <Loaded query={query}>
        {(data) => {
          const largest = Math.max(...data.categories.map((c) => Number(c.amount)), 1);
          if (data.orders === 0) return <Empty>V tomhle měsíci se nic neodeslalo.</Empty>;
          return (
            <section className="panel">
              <p>
                <strong className="amount">{formatMoney(data.total)}</strong>
                {plural(data.orders, "odeslaná objednávka", "odeslané objednávky", "odeslaných objednávek")},{" "}
                {pieces(data.pieces)}
              </p>
              <table className="turnover">
                <thead>
                  <tr>
                    <th>Kategorie</th>
                    <th className="num">Obrat</th>
                    <th className="num">Kusů</th>
                    <th className="num">Podíl</th>
                  </tr>
                </thead>
                <tbody>
                  {data.categories.map((category) => (
                    <tr key={category.category_id ?? "none"}>
                      <td>
                        {category.category_name ?? "Bez kategorie"}
                        <i style={{ width: `${(Number(category.amount) / largest) * 100}%` }} aria-hidden />
                      </td>
                      <td className="num">{formatMoney(category.amount)}</td>
                      <td className="num">{category.pieces}</td>
                      <td className="num">
                        {Number(data.total) > 0
                          ? `${Math.round((Number(category.amount) / Number(data.total)) * 100)}\u00a0%`
                          : ""}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="muted">
                Produkt ve více kategoriích se počítá do každé z nich, proto součet kategorií
                převyšuje celkový obrat a podíly dají víc než 100 %. Počítají se objednávky
                odeslané v daném měsíci.
              </p>
            </section>
          );
        }}
      </Loaded>
    </>
  );
}
