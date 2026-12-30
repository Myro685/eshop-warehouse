"""Požadavky klienta ze zadání B, naklikané ve skutečném prohlížeči.

Běží proti spuštěné aplikaci s ukázkovými daty:
    pip install -r e2e/requirements.txt && playwright install chromium
    pytest e2e --base-url http://localhost:8080

Každý test si zakládá vlastní produkty a zákazníky, takže jde spouštět opakovaně.
"""

import re
import time

import pytest
from playwright.sync_api import Page, expect

HRADEC, GARAGE = "Hradec", "Garáž Třebechovice"


@pytest.fixture(autouse=True)
def no_page_errors(page: Page):
    """Pád Reactu nechá prázdnou stránku, build ho neodhalí. Tohle ano."""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    yield
    assert errors == []


@pytest.fixture
def unique():
    return str(time.time_ns())[-9:]


def confirm(page: Page, text: str) -> None:
    expect(page.get_by_role("status")).to_contain_text(text)


def create_product(page: Page, name: str, code: str, price="100", minimum="0", categories=()):
    page.goto("/produkty/novy")
    page.get_by_label("Název").fill(name)
    page.get_by_label("Kód").fill(code)
    page.get_by_label("Nákupní cena").fill("50")
    page.get_by_label("Prodejní cena").fill(price)
    page.get_by_label("Minimální zásoba").fill(minimum)
    for category in categories:
        page.get_by_label(category).check()
    page.get_by_role("button", name="Založit produkt").click()
    expect(page.get_by_role("heading", name=name, level=1)).to_be_visible()
    return page.url.rsplit("/", 1)[1]


def receive(page: Page, product_id: str, warehouse: str, quantity: int):
    page.goto(f"/sklad/prijem?produkt={product_id}")
    page.get_by_label("Do skladu").select_option(label=warehouse)
    page.get_by_label(re.compile("^Počet")).fill(str(quantity))
    page.get_by_role("button", name="Přijmout na sklad").click()
    confirm(page, "Přijato")


def shelf(page: Page, warehouse: str):
    return page.get_by_role("heading", name=warehouse, level=3)


def fill_order(page: Page, product: str, quantity: int):
    page.goto("/objednavky/nova")
    page.get_by_role("combobox", name="Zákazník").fill("vzorova")  # bez diakritiky
    page.get_by_role("option", name="Alžběta Vzorová").click()
    page.get_by_role("combobox", name="Přidat produkt").fill(product)
    page.get_by_role("option", name=product).click()
    page.get_by_label(f"Počet: {product}").fill(str(quantity))


def submit_order(page: Page):
    page.get_by_role("button", name="Přijmout objednávku").click()


def test_1_product_in_more_categories(page: Page, unique):
    product = f"Káča {unique}"
    create_product(page, product, unique, categories=["Pro batolata", "Dárky do 500 Kč"])
    for category in ("Pro batolata", "Dárky do 500 Kč"):
        page.goto("/produkty")
        page.get_by_label("Kategorie").select_option(label=category)
        page.get_by_label("Hledat produkt").fill(f"kaca {unique}")
        expect(page.get_by_role("link", name=product)).to_be_visible()


def test_2_and_6_stock_per_warehouse_and_transfer(page: Page, unique):
    product_id = create_product(page, f"Sáňky {unique}", unique)
    receive(page, product_id, GARAGE, 10)
    page.goto(f"/sklad/presun?produkt={product_id}")
    page.get_by_label(re.compile("^Počet")).fill("4")
    page.get_by_role("button", name="Přesunout").click()
    confirm(page, "Přesunuto")
    expect(shelf(page, HRADEC)).to_contain_text("4 kusy")
    expect(shelf(page, GARAGE)).to_contain_text("6 kusů")
    # Přesun nad stav skladu neprojde.
    page.goto(f"/sklad/presun?produkt={product_id}")
    page.get_by_label(re.compile("^Počet")).fill("7")
    page.get_by_role("button", name="Přesunout").click()
    expect(page.get_by_role("alert")).to_contain_text("potřeba 7, k dispozici 6")


def test_3_4_5_order_from_two_warehouses(page: Page, unique):
    product = f"Vláček {unique}"
    product_id = create_product(page, product, unique, price="250")
    receive(page, product_id, HRADEC, 3)
    receive(page, product_id, GARAGE, 4)

    # Osm kusů není, objednávka se odmítne a řekne proč.
    fill_order(page, product, 8)
    submit_order(page)
    expect(page.get_by_role("alert")).to_contain_text("potřeba 8, k dispozici 7")

    page.get_by_label(f"Počet: {product}").fill("5")
    submit_order(page)
    confirm(page, "přijatá")
    page.get_by_role("button", name="Označit jako zaplacenou").click()
    confirm(page, "Platba zapsaná")

    page.get_by_role("button", name="Odeslat").click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_contain_text("Zboží jde z více skladů")
    expect(dialog.get_by_label(f"{product}, {HRADEC}")).to_have_value("3")
    expect(dialog.get_by_label(f"{product}, {GARAGE}")).to_have_value("2")
    dialog.get_by_role("button", name="Odeslat a odečíst ze skladu").click()
    confirm(page, "odeslaná")
    issued = page.locator("section", has_text="Odkud se vydalo")
    expect(issued).to_contain_text(f"{HRADEC}3 kusy")
    expect(issued).to_contain_text(f"{GARAGE}2 kusy")

    page.goto(f"/produkty/{product_id}")
    expect(shelf(page, HRADEC)).to_contain_text("0 kusů")
    expect(shelf(page, GARAGE)).to_contain_text("2 kusy")
    expect(page.get_by_role("cell", name="Výdej")).to_have_count(2)

    # Zdražení neovlivní odeslanou objednávku.
    order_url = page.get_by_role("link", name=re.compile("^OBJ-")).first.get_attribute("href")
    page.goto(f"/produkty/{product_id}/upravit")
    page.get_by_label("Prodejní cena").fill("999")
    page.get_by_role("button", name="Uložit produkt").click()
    confirm(page, "Produkt uložený")
    page.goto(order_url)
    expect(page.locator(".total")).to_contain_text(re.compile(r"1\s250\sKč"))


def test_7_low_stock_on_first_page(page: Page, unique):
    product = f"Houpačka {unique}"
    product_id = create_product(page, product, unique, minimum="5")
    receive(page, product_id, HRADEC, 6)
    page.goto("/")
    expect(page.get_by_role("heading", name="Co doobjednat")).to_be_visible()
    expect(page.get_by_text("Načítám")).to_have_count(0)
    expect(page.get_by_role("link", name=product, exact=True)).to_have_count(0)

    fill_order(page, product, 2)
    submit_order(page)
    confirm(page, "přijatá")
    page.goto("/")
    row = page.get_by_role("listitem").filter(has_text=product)
    expect(row).to_contain_text("Volných 4, minimum 5")

    receive(page, product_id, HRADEC, 1)
    page.goto("/")
    expect(page.get_by_text("Načítám")).to_have_count(0)
    expect(page.get_by_role("link", name=product, exact=True)).to_have_count(0)


def test_8_turnover_by_category(page: Page):
    page.goto("/obrat")
    page.get_by_role("button", name="Předchozí měsíc").click()
    expect(page.get_by_role("row", name=re.compile("Pro batolata"))).to_contain_text("Kč")


def test_change_after_payment(page: Page, unique):
    product = f"Kostky {unique}"
    product_id = create_product(page, product, unique, price="100")
    receive(page, product_id, HRADEC, 10)
    fill_order(page, product, 1)
    submit_order(page)
    page.get_by_role("button", name="Označit jako zaplacenou").click()
    page.get_by_role("link", name="Změnit položky").click()
    page.get_by_label(f"Počet: {product}").fill("3")
    expect(page.get_by_text(re.compile(r"Zákazník doplatí 200\sKč"))).to_be_visible()
    page.get_by_label("Důvod změny").fill("Přiobjednal telefonicky")
    page.get_by_role("button", name="Uložit změnu").click()
    expect(page.get_by_text("Do té doby objednávku nejde odeslat")).to_be_visible()
    expect(page.get_by_role("button", name="Odeslat")).to_have_count(0)
    page.get_by_role("button", name="Doplatek dorazil").click()
    expect(page.get_by_role("button", name="Odeslat")).to_be_visible()
    expect(page.get_by_text("Přiobjednal telefonicky")).to_be_visible()


def test_stocktake_records_difference(page: Page, unique):
    product = f"Kuželky {unique}"
    product_id = create_product(page, product, unique)
    receive(page, product_id, GARAGE, 20)
    page.goto("/sklad/inventura")
    page.get_by_label("Hledat produkt").fill(unique)
    page.get_by_label(f"Skutečný počet: {product}").fill("17")
    page.get_by_label("Poznámka").fill("Tři kusy rozbité")
    page.get_by_role("button", name="Uložit inventuru").click()
    confirm(page, "1 rozdíl")
    page.goto(f"/produkty/{product_id}")
    expect(shelf(page, GARAGE)).to_contain_text("17 kusů")
    row = page.get_by_role("row").filter(has_text="Tři kusy rozbité")
    expect(row).to_contain_text("−3")


def test_cancel_releases_goods(page: Page, unique):
    product = f"Letadlo {unique}"
    product_id = create_product(page, product, unique)
    receive(page, product_id, HRADEC, 2)
    fill_order(page, product, 2)
    submit_order(page)
    confirm(page, "přijatá")
    page.get_by_role("button", name="Zrušit objednávku").click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label("Důvod").fill("Rozmyslel si to")
    dialog.get_by_role("button", name="Zrušit objednávku").click()
    confirm(page, "zrušená")
    page.goto(f"/produkty/{product_id}")
    expect(page.get_by_text(re.compile("K prodeji zbývá 2"))).to_be_visible()


@pytest.mark.parametrize(
    "path",
    ["/", "/produkty", "/produkty/1", "/objednavky", "/objednavky/1", "/objednavky/nova",
     "/zakaznici", "/kategorie", "/sklad", "/sklad/prijem", "/sklad/presun",
     "/sklad/inventura", "/sklad/pohyby", "/obrat"],
)  # fmt: skip
def test_pages_fit_on_phone(page: Page, path):
    page.set_viewport_size({"width": 375, "height": 812})
    page.goto(path)
    expect(page.get_by_role("heading", level=1)).to_be_visible()
    expect(page.get_by_text("Načítám")).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth") <= 375
