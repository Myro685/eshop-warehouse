# Dřevěnka: sklad pro malý e-shop

Semestrální projekt z předmětu Pokročilé programování (PPRO), ZS 2026/2027, zadání B.

Aplikace nahrazuje sdílený Excel firmy s dřevěnými hračkami. Eviduje produkty v kategoriích,
zásoby ve dvou skladech a objednávky zákazníků. Odmítne objednávku, na kterou není zboží,
a u každé změny zásoby umí dohledat, kdy, kde a proč vznikla.

![Úvodní obrazovka: co doobjednat, co odeslat a co čeká na platbu](docs/prehled.png)

## Spuštění

Potřebujete jen [Docker](https://docs.docker.com/get-docker/) s Docker Compose.

1. Naklonujte repozitář a přejděte do jeho složky.
2. Vytvořte soubor `.env` s nastavením a změňte v něm heslo k databázi:

   ```
   cp .env.example .env
   ```

   Ve Windows v příkazovém řádku: `copy .env.example .env`

3. Spusťte aplikaci:

   ```
   docker compose up
   ```

První spuštění trvá pár minut, sestavují se obrazy. Migrace i ukázková data se nahrají samy.

| Co | Adresa |
|---|---|
| Aplikace | http://localhost:8080 |
| Dokumentace API (Swagger) | http://localhost:8000/api/docs |

Přihlášení není potřeba, aplikace nemá uživatelské účty (viz Rozhodnutí, bod 6). Data jsou
vymyšlená. Když je port obsazený, změňte `WEB_PORT` nebo `API_PORT` v souboru `.env`.

Zastavení: `docker compose down`. Zastavení a smazání všech dat: `docker compose down -v`.

## Testy

Jednotkové a integrační testy běží v Dockeru proti vlastní dočasné databázi:

```
docker compose --profile test run --rm --build tests
```

Testy v prohlížeči proklikají požadavky klienta na spuštěné aplikaci (potřebují Python).
Zakládají vlastní produkty a objednávky, takže po nich v aplikaci zůstanou testovací záznamy:

```
pip install -r e2e/requirements.txt
playwright install chromium
pytest e2e --base-url http://localhost:8080
```

Obojí se spouští i na GitHubu při každém pushi (`.github/workflows/ci.yml`).

## Jak je to postavené

```
frontend/                rozhraní v Reactu
backend/app/api/         1. vrstva: REST endpointy
backend/app/services/    2. vrstva: aplikační logika a pravidla
backend/app/db/          3. vrstva: modely a dotazy do PostgreSQL
backend/migrations/      verzované schéma databáze (Alembic)
backend/tests/           jednotkové a integrační testy
e2e/                     testy v prohlížeči
docs/                    technická dokumentace
```

Závislosti vedou jen shora dolů: `api` → `services` → `db`. Hlídá to test
`backend/tests/unit/test_architecture.py`.

## Rozhodnutí

Body, které klient neměl dořešené, a jak je aplikace řeší.

1. **Objednávka ze dvou skladů naráz.** Jde to, ale až když to jinak nejde. Aplikace nejdřív
   hledá jeden sklad, který pokryje celou objednávku (jeden balík, jedno poštovné). Když
   takový není, navrhne rozdělení a upozorní na něj. Návrh může obsluha před výdejem změnit.
2. **Co znamená „dost zásob“.** Fyzický stav ve všech skladech minus zboží v přijatých a ještě
   neodeslaných objednávkách. Přijetím se zboží rezervuje, z fyzického stavu se odečte
   až při expedici. Kdyby se odečítalo hned, neseděl by stav v systému s tím, co leží v regálu.
3. **Záporný stav.** Zakázaný v aplikaci i v databázi. Když stav nesedí, udělá se inventura:
   zadá se spočítaný počet a rozdíl se uloží jako pohyb s poznámkou.
4. **Varianty produktu.** Každá barva je samostatný produkt s vlastním kódem, cenou a zásobou.
   Varianty spojuje společný název řady, takže se v detailu ukazují pohromadě.
5. **Změna objednávky po zaplacení.** Do odeslání jde změnit, ale jen s důvodem. Aplikace
   spočítá doplatek nebo přeplatek a dokud není vyrovnaný, objednávku nejde odeslat.
   Odeslaná objednávka se už nemění.
6. **Přihlašování.** Klient o něj nežádal, proto v aplikaci není. Kdo se dostane na adresu
   aplikace, může v ní všechno, takže patří jen do firemní sítě.
7. **Co je „pod minimem“.** S minimem se porovnává volné množství, tedy bez rezervací. Jinak
   by aplikace radila doobjednat až ve chvíli, kdy je zboží dávno prodané.
8. **Obrat po kategoriích.** Produkt ve dvou kategoriích se počítá do obou. Celkový obrat se
   proto počítá zvlášť z položek objednávek a součet kategorií ho může převýšit. Do měsíce
   patří objednávka podle data odeslání.

Podrobnější zdůvodnění je v [technické dokumentaci](docs/dokumentace.pdf).

## Vývoj bez Dockeru

Backend potřebuje [uv](https://docs.astral.sh/uv/) a běžící PostgreSQL 16, frontend Node.js 22.

```
cd backend
uv sync
export DATABASE_URL=postgresql+psycopg://uzivatel:heslo@localhost:5432/drevenka
uv run alembic upgrade head
SEED_DEMO=true uv run python -m app.seed
uv run uvicorn app.main:app --reload

cd frontend
npm install
npm run dev
```
