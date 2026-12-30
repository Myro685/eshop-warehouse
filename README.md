# Dřevěnka: sklad pro malý e-shop

Semestrální projekt z předmětu Pokročilé programování (PPRO), ZS 2026/2027, zadání B.

Aplikace nahrazuje sdílený Excel firmy s dřevěnými hračkami. Eviduje produkty v kategoriích,
zásoby ve dvou skladech a objednávky zákazníků. Odmítne objednávku, na kterou není zboží,
a u každé změny zásoby umí dohledat, kdy, kde a proč vznikla.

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
