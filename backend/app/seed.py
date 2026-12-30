"""Ukázková data. Všechno je vymyšlené, žádný skutečný zákazník ani firma.

Data vznikají přes stejné služby jako v provozu, takže platí všechna pravidla
a ke každému kusu existuje pohyb. Spouští se při startu, ale jen do prázdné databáze.
"""

import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.config import settings
from app.services.catalog import ProductData
from app.services.customers import CustomerData
from app.services.orders import OrderLine
from app.services.provider import open_services
from app.services.stock import StockLine

TODDLERS, GIFTS, VEHICLES, PUZZLES, OUTDOOR, KITCHEN = (
    "Pro batolata",
    "Dárky do 500 Kč",
    "Vozidla",
    "Skládačky a stavebnice",
    "Na zahradu",
    "Dětská kuchyňka",
)

# kód, název, popis, nákup, prodej, minimum, řada, kategorie, Hradec, garáž
PRODUCTS = [
    ("KAC-CER", "Káča červená", "Točicí káča z buku, lak vhodný pro děti.", 58, 149, 15, "Káča", (TODDLERS, GIFTS), 60, 20),
    ("KAC-MOD", "Káča modrá", "Točicí káča z buku, lak vhodný pro děti.", 58, 149, 15, "Káča", (TODDLERS, GIFTS), 45, 12),
    ("KAC-ZLU", "Káča žlutá", "Točicí káča z buku, lak vhodný pro děti.", 58, 149, 15, "Káča", (TODDLERS, GIFTS), 22, 0),
    ("VLA-3V", "Vláček se třemi vagonky", "Vagonky na magnet, délka 38 cm.", 210, 549, 8, None, (VEHICLES,), 30, 10),
    ("TAH-KACH", "Tahací kačenka", "Při jízdě kývá hlavou.", 145, 389, 10, None, (TODDLERS, GIFTS), 32, 6),
    ("TAH-JEZ", "Tahací ježek", "Bodliny z filcu, kolečka s gumou.", 160, 419, 8, None, (TODDLERS, GIFTS), 5, 0),
    ("KOS-30", "Kostky přírodní, 30 kusů", "Lipové kostky v plátěném pytlíku.", 190, 459, 12, "Kostky", (PUZZLES, GIFTS, TODDLERS), 40, 25),
    ("KOS-50", "Kostky barevné, 50 kusů", "Barvené kostky v dřevěném vozíku.", 340, 799, 8, "Kostky", (PUZZLES,), 26, 14),
    ("PUZ-FAR", "Puzzle farma", "Devět vkládacích zvířátek.", 95, 259, 10, None, (PUZZLES, TODDLERS, GIFTS), 28, 0),
    ("PUZ-MAPA", "Puzzle mapa světadílů", "Čtyřicet osm dílků, od pěti let.", 130, 329, 6, None, (PUZZLES, GIFTS), 18, 4),
    ("STA-HRAD", "Stavebnice hrad", "Sto dvacet dílů, padací most.", 620, 1490, 5, None, (PUZZLES,), 14, 8),
    ("AUT-HAS", "Hasičské auto", "Otočný žebřík, dvě figurky.", 235, 599, 8, "Auta", (VEHICLES,), 20, 6),
    ("AUT-NAK", "Nákladní auto se sklápěčkou", "Sklápěcí korba, délka 30 cm.", 225, 569, 8, "Auta", (VEHICLES,), 24, 10),
    ("LET-DVOJ", "Letadlo dvouplošník", "Otočná vrtule.", 120, 299, 6, None, (VEHICLES, GIFTS), 20, 0),
    ("ODR-3K", "Odrážedlo tříkolka", "Nosnost 25 kg, výška sedla 26 cm.", 690, 1690, 4, None, (VEHICLES, TODDLERS, OUTDOOR), 6, 10),
    ("HOU-ZAV", "Závěsná houpačka", "Sedák z jasanu, lana 2 metry.", 280, 690, 6, None, (OUTDOOR,), 4, 22),
    ("KRO-KUZ", "Kroket pro děti", "Čtyři paličky, čtyři koule, deset branek.", 410, 990, 4, None, (OUTDOOR,), 2, 16),
    ("KUZ-9", "Kuželky zvířátka", "Devět kuželek a dvě koule.", 230, 579, 6, None, (OUTDOOR, GIFTS), 5, 18),
    ("SAN-MINI", "Sáňky pro panenky", "Ohýbaný buk, délka 40 cm.", 260, 649, 5, None, (OUTDOOR,), 12, 15),
    ("KUC-SPOR", "Sporák s troubou", "Otočné knoflíky, výška 48 cm.", 980, 2390, 3, None, (KITCHEN,), 5, 5),
    ("KUC-NAD", "Sada nádobí", "Hrnec, pánev a tři pomůcky.", 165, 429, 8, None, (KITCHEN, GIFTS), 22, 6),
    ("KUC-ZEL", "Krájecí zelenina", "Šest druhů na suchý zip, nožík a prkénko.", 140, 359, 10, None, (KITCHEN, GIFTS), 17, 0),
    ("KUC-DORT", "Narozeninový dort", "Šest dílků, svíčky, ozdoby.", 170, 439, 6, None, (KITCHEN, GIFTS), 15, 0),
    ("CHR-KRO", "Chrastítko kroužky", "Tři kroužky z javoru, bez laku.", 48, 129, 15, None, (TODDLERS, GIFTS), 23, 0),
]  # fmt: skip

CUSTOMERS = [
    ("Alžběta Vzorová", "alzbeta.vzorova@example.com", "Smyšlená 12, 500 02 Hradec Králové"),
    ("Bohumil Příklad", "bohumil.priklad@example.com", "Ukázková 3, 530 02 Pardubice"),
    ("Cecílie Zkušební", "cecilie.zkusebni@example.com", "Testovací 45, 602 00 Brno"),
    ("David Demo", "david.demo@example.com", "Vzorková 7, 110 00 Praha 1"),
    ("Hračkářství U Smyšleného medvěda", "obchod@example.com", "Náměstí 1, 541 01 Trutnov"),
    ("Mateřská škola Příkladná", "skolka@example.com", "Školní 8, 509 01 Nová Paka"),
    ("Františka Ukázková", "frantiska.ukazkova@example.com", "Dlouhá 99, 370 01 České Budějovice"),
    ("Ivo Nereálný", "ivo.nerealny@example.com", "Krátká 2, 779 00 Olomouc"),
]


class Clock:
    """Hodiny, které jde přetočit do minulosti, aby data vypadala jako tři měsíce provozu."""

    def __init__(self, days_ago: float):
        self.time = datetime.now(UTC) - timedelta(days=days_ago)

    def __call__(self) -> datetime:
        self.time += timedelta(seconds=1)
        return self.time

    def move_to(self, days_ago: float) -> None:
        self.time = datetime.now(UTC) - timedelta(days=days_ago)


def seed() -> None:
    clock = Clock(days_ago=92)
    with open_services(clock) as services:
        if services.catalog.list_products(include_inactive=True):
            print("Databáze už data má, ukázková data se nenahrávají.")
            return

        rng = random.Random(2026)  # pevné semínko: data jsou pokaždé stejná
        hradec, garage = (warehouse.id for warehouse in services.stock.list_warehouses())
        names = (TODDLERS, GIFTS, VEHICLES, PUZZLES, OUTDOOR, KITCHEN)
        categories = {name: services.catalog.create_category(name).id for name in names}

        ids: dict[str, int] = {}
        first_delivery: dict[int, list[StockLine]] = {hradec: [], garage: []}
        for code, name, text, buy, sell, minimum, group, cats, in_hradec, in_garage in PRODUCTS:
            product = services.catalog.create_product(
                ProductData(
                    code=code,
                    name=name,
                    description=text,
                    purchase_price=Decimal(buy),
                    sale_price=Decimal(sell),
                    min_stock=minimum,
                    variant_group=group,
                    category_ids=[categories[c] for c in cats],
                )
            ).product
            ids[code] = product.id
            for warehouse, quantity in ((hradec, in_hradec), (garage, in_garage)):
                if quantity:
                    first_delivery[warehouse].append(StockLine(product.id, quantity))
        for warehouse, lines in first_delivery.items():
            services.stock.receive(warehouse, lines, "Počáteční stav převzatý z Excelu")

        customers = [
            services.customers.create(
                CustomerData(name, email, f"+420 000 000 {i:03d}", address)
            ).id
            for i, (name, email, address) in enumerate(CUSTOMERS, start=1)
        ]

        def random_lines(biggest: int) -> list[OrderLine]:
            """Několik produktů, kterých je zrovna dost."""
            products = services.catalog.list_products()
            # Kroket a ježek mají níž vlastní scénář, náhodně se neprodávají.
            reserved_for_later = (ids["KRO-KUZ"], ids["TAH-JEZ"])
            on_offer = [
                p
                for p in products
                if p.available > biggest and p.product.id not in reserved_for_later
            ]
            chosen = rng.sample(on_offer, rng.randint(1, 3))
            return [OrderLine(p.product.id, rng.randint(1, biggest)) for p in chosen]

        # Odeslané objednávky za poslední tři měsíce.
        for day in range(88, 6, -3):
            if day == 40:
                clock.move_to(day + 0.5)
                services.stock.transfer(
                    garage,
                    hradec,
                    [StockLine(ids["SAN-MINI"], 6), StockLine(ids["KOS-30"], 10)],
                    "Zboží na vánoční sezónu",
                )
            if day == 25:
                clock.move_to(day + 0.5)
                counts = [(ids["KUZ-9"], 16), (ids["KRO-KUZ"], 16), (ids["HOU-ZAV"], 21)]
                services.stock.stocktake(
                    garage, [StockLine(p, q) for p, q in counts], "Podzimní inventura garáže"
                )
            clock.move_to(day)
            order = services.orders.create(rng.choice(customers), random_lines(biggest=4))
            services.orders.pay(order.id)
            clock.move_to(day - 1)
            services.orders.ship(order.id)

        # Objednávka, která se před odesláním změnila, a jedna zrušená.
        clock.move_to(5)
        changed = services.orders.create(customers[4], [OrderLine(ids["KAC-ZLU"], 6)])
        services.orders.pay(changed.id)
        clock.move_to(4.5)
        services.orders.change_items(
            changed.id, [OrderLine(ids["KAC-ZLU"], 8)], "Zákazník telefonicky přiobjednal"
        )
        cancelled = services.orders.create(customers[3], [OrderLine(ids["STA-HRAD"], 1)])
        services.orders.cancel(cancelled.id, "Zákazník si to rozmyslel")

        # Rozpracované objednávky. V Hradci jsou jen dva krokety, půjde ze dvou skladů.
        clock.move_to(3)
        split = services.orders.create(
            customers[5], [OrderLine(ids["KRO-KUZ"], 6)], "Pro tři třídy"
        )
        services.orders.pay(split.id)
        # Ježek je na skladě, ale celý zamluvený: prodat už nejde.
        services.orders.create(customers[4], [OrderLine(ids["TAH-JEZ"], 5)])
        for days_ago, paid in ((2, True), (1.5, True), (1, False), (0.5, False)):
            clock.move_to(days_ago)
            order = services.orders.create(rng.choice(customers), random_lines(biggest=3))
            if paid:
                services.orders.pay(order.id)
        print(f"Ukázková data jsou nahraná: {len(PRODUCTS)} produktů, {len(CUSTOMERS)} zákazníků.")


if __name__ == "__main__" and settings.seed_demo:
    seed()
