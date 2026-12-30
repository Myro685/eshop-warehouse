import {
  ArrowLeftRight,
  Boxes,
  ChartNoAxesColumn,
  ClipboardList,
  History,
  LayoutGrid,
  type LucideIcon,
  Menu,
  PackagePlus,
  ShoppingBag,
  Tags,
  ToyBrick,
  Users,
  Warehouse,
} from "lucide-react";
import { useEffect } from "react";
import { NavLink, Outlet, useLocation } from "react-router";

interface Item {
  to: string;
  label: string;
  hint?: string;
  icon: LucideIcon;
}

const MAIN: Item[] = [
  { to: "/", label: "Přehled", icon: LayoutGrid },
  { to: "/objednavky", label: "Objednávky", icon: ShoppingBag },
  { to: "/produkty", label: "Produkty", icon: ToyBrick },
];

const GROUPS: Record<"sklad" | "dalsi", { title: string; items: Item[] }> = {
  sklad: {
    title: "Sklad",
    items: [
      { to: "/sklad/prijem", label: "Příjem", hint: "Přišlo zboží od dodavatele", icon: PackagePlus },
      { to: "/sklad/presun", label: "Přesun", hint: "Z garáže do Hradce a zpět", icon: ArrowLeftRight },
      { to: "/sklad/inventura", label: "Inventura", hint: "Spočítat, co na skladě opravdu je", icon: ClipboardList },
      { to: "/sklad/pohyby", label: "Pohyby", hint: "Kdy, kde a proč se stav změnil", icon: History },
    ],
  },
  dalsi: {
    title: "Další",
    items: [
      { to: "/zakaznici", label: "Zákazníci", hint: "Kontakty a jejich objednávky", icon: Users },
      { to: "/kategorie", label: "Kategorie", hint: "Třídění produktů", icon: Tags },
      { to: "/obrat", label: "Obrat", hint: "Co firmu živí, měsíc po měsíci", icon: ChartNoAxesColumn },
    ],
  },
};

const PHONE: Item[] = [
  ...MAIN,
  { to: "/sklad", label: "Sklad", icon: Warehouse },
  { to: "/dalsi", label: "Další", icon: Menu },
];

function NavItem({ item }: { item: Item }) {
  return (
    <NavLink to={item.to} end={item.to === "/"} className="nav-item">
      <item.icon size={20} aria-hidden />
      {item.label}
    </NavLink>
  );
}

export function Layout() {
  const { pathname } = useLocation();
  useEffect(() => {
    // Složené závorky jsou nutné: nový Chrome vrací ze scrollTo Promise a React
    // by ho považoval za úklidovou funkci a spadl.
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    <div className="shell">
      <nav className="sidebar" aria-label="Hlavní menu">
        <p className="brand">
          <Boxes size={26} aria-hidden /> Dřevěnka
        </p>
        {MAIN.map((item) => (
          <NavItem key={item.to} item={item} />
        ))}
        {Object.values(GROUPS).map((group) => (
          <section key={group.title}>
            <h2>{group.title}</h2>
            {group.items.map((item) => (
              <NavItem key={item.to} item={item} />
            ))}
          </section>
        ))}
      </nav>
      <main>
        <Outlet />
      </main>
      <nav className="bottombar" aria-label="Hlavní menu">
        {PHONE.map((item) => (
          <NavItem key={item.to} item={item} />
        ))}
      </nav>
    </div>
  );
}

/** Rozcestník pro mobil, kde se celé menu nevejde na spodní lištu. */
export function MenuPage({ group }: { group: keyof typeof GROUPS }) {
  const { title, items } = GROUPS[group];
  return (
    <>
      <h1>{title}</h1>
      <ul className="menu-list">
        {items.map((item) => (
          <li key={item.to}>
            <NavLink to={item.to}>
              <item.icon size={24} aria-hidden />
              <span>
                <strong>{item.label}</strong>
                {item.hint}
              </span>
            </NavLink>
          </li>
        ))}
      </ul>
    </>
  );
}
