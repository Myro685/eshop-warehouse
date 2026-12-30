# Plán projektu: Dřevěnka, sklad pro malý e-shop (zadání B)

Pracovní seznam. Odškrtnuto = hotové a vyzkoušené.

## 1. Základ
- [x] Repozitář, `.gitignore`, `.env.example`
- [x] Rozhodnutí k otevřeným bodům klienta (README, oddíl Rozhodnutí)

## 2. Databáze
- [ ] Modely: kategorie, produkt, sklad, zásoba, pohyb, zákazník, objednávka, položka, událost objednávky
- [ ] M:N produkt a kategorie, M:N objednávka a produkt (s množstvím a cenou)
- [ ] Verzované migrace (Alembic)
- [ ] Pojistky v databázi: zásoba nesmí pod nulu, pohyby nejde přepsat ani smazat

## 3. Aplikační logika
- [ ] Produkty a kategorie, zákazníci (bez mazání)
- [ ] Příjem, přesun, inventura; každá změna zapíše pohyb
- [ ] Objednávka: rezervace, odmítnutí při nedostatku, změna, platba, zrušení
- [ ] Expedice: návrh, ze kterého skladu brát, a výdej
- [ ] Co doobjednat, obrat po kategoriích za měsíc

## 4. API
- [ ] REST nad službami, srozumitelné chyby
- [ ] Ukázková data (syntetická)

## 5. Testy
- [ ] Jednotkové testy pravidel
- [ ] Integrační testy proti PostgreSQL
- [ ] Souběh: dvě objednávky na poslední kus
- [ ] Kontrola směru závislostí mezi vrstvami

## 6. Rozhraní
- [ ] Přehled, produkty, objednávky, zákazníci, sklad (příjem, přesun, inventura, pohyby), obrat
- [ ] Použitelné na mobilu

## 7. Odevzdání
- [ ] `docker compose up` z čistého klonu
- [ ] Technická dokumentace, PDF v `docs/`
- [ ] Pozvánka do repozitáře pro vyučujícího
