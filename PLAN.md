# Plán projektu: Dřevěnka, sklad pro malý e-shop (zadání B)

Pracovní seznam. Odškrtnuto = hotové a vyzkoušené.

## 1. Základ
- [x] Repozitář, `.gitignore`, `.env.example`
- [x] Rozhodnutí k otevřeným bodům klienta (README, oddíl Rozhodnutí)

## 2. Databáze
- [x] Modely: kategorie, produkt, sklad, zásoba, pohyb, zákazník, objednávka, položka, událost objednávky
- [x] M:N produkt a kategorie, M:N objednávka a produkt (s množstvím a cenou)
- [x] Verzované migrace (Alembic)
- [x] Pojistky v databázi: zásoba nesmí pod nulu, pohyby nejde přepsat ani smazat

## 3. Aplikační logika
- [x] Produkty a kategorie, zákazníci (bez mazání)
- [x] Příjem, přesun, inventura; každá změna zapíše pohyb
- [x] Objednávka: rezervace, odmítnutí při nedostatku, změna, platba, zrušení
- [x] Expedice: návrh, ze kterého skladu brát, a výdej
- [x] Co doobjednat, obrat po kategoriích za měsíc

## 4. API
- [x] REST nad službami, srozumitelné chyby
- [x] Ukázková data (syntetická)

## 5. Testy
- [x] Jednotkové testy pravidel
- [x] Integrační testy proti PostgreSQL
- [x] Souběh: dvě objednávky na poslední kus
- [x] Kontrola směru závislostí mezi vrstvami
- [x] Požadavky klienta naklikané v prohlížeči (e2e)

## 6. Rozhraní
- [x] Přehled, produkty, objednávky, zákazníci, sklad (příjem, přesun, inventura, pohyby), obrat
- [x] Použitelné na mobilu

## 7. Odevzdání
- [x] `docker compose up` z čistého klonu (ověřuje GitHub při každém pushi)
- [x] Návrh technické dokumentace, PDF v `docs/`
- [ ] Doplnit žlutá místa v dokumentaci (obor, změny od klienta, vlastní podíl)
- [ ] Pozvánka do repozitáře pro vyučujícího
