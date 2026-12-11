# TASK_QUEUE — MŮŽE TO ŽRÁT? / IKu Studio
Aktualizováno 2026-12-11. Správce: Dot / koordinátor projektu.

## Pravidla
Claude při ručním spuštění přečte TASK_QUEUE.md a CLAUDE.md z main. Zpracuje pouze první úkol označený READY. Před zápisem ověří cílovou větev; pokud již výsledek existuje, práci neduplikuje. Dot spravuje frontu a stavy READY / IN_PROGRESS / REVIEW / BLOCKED / DONE podle skutečných výsledků. Nejvýše jeden aktivní úkol. Claude nemění main ani frontu; pracuje v určené větvi, v režimu Manual. Žádné placené služby, automatické merge nebo publikování neschválených veterinárních údajů. Při limitu navázat na poslední uložený stav. Automatické spuštění Claude Free není ověřeno; Ivan jej spouští ručně. Dot upozorňuje na potřebný zásah a při známém času obnovení limitu plánuje připomínku.

## T001 — Původní návrh metodiky
DONE (dodání návrhu, nikoli veterinární schválení). Claude vytvořil docs/DATA_METHODOLOGY.md ve větvi claude-task-001.

## T002 — Technická revize
DONE (technická revize, nikoli veterinární schválení). Verze 0.2 a `tests/test_data_methodology.py` jsou na `claude-task-001`, revize [`0a9415d`](https://github.com/ivanwasylievic/muze-to-zrat/commit/0a9415d562b820025a77215016208abcfae73f4b). Všech 20 testů SQLite na fiktivních datech prošlo příkazem `python3 tests/test_data_methodology.py`; oba soubory ověřeny na GitHubu. Neopakovat tento úkol.

## T003 — Kontrola revize 0.2
REVIEW. Výstup [docs/CLAUDE_REVIEW_002.md](https://github.com/ivanwasylievic/muze-to-zrat/blob/7f921fa812c990492589ed18eb825902dfecdccf/docs/CLAUDE_REVIEW_002.md), větev `claude-task-002`, commit `7f921fa812c990492589ed18eb825902dfecdccf`. Porovnání s revizí T002 potvrdilo jediný přidaný soubor; metodika a testy se nezměnily. Technická kontrola na syntetických datech, nikoli veterinární schválení. Výsledek: 0.2 není způsobilá pro produkční export. První opravy v T004, ostatní nálezy zůstávají otevřené. T003 nespouštět znovu.

## T004 — Čtyři blokující opravy exportu metodiky 0.3
READY. Základ pro novou větev `claude-task-003`: přesně `claude-task-002` @ `7f921fa812c990492589ed18eb825902dfecdccf`. Existující cílovou větev nejprve zkontroluj; žádný nový paralelní pokus, pokud už je výstup uložený. Ponech zprávu T003 beze změny. Uprav jen `docs/DATA_METHODOLOGY.md` a `tests/test_data_methodology.py`. Rozsah první dávky:

1. **E3:** Ověřená závažná újma stejného druhu, přesné formy a cesty expozice zablokuje zelenou, i když tvrzení není k hodnocení připojeno. Použij strukturovaný údaj, nikdy odhad z volného textu. Neodvozuj újmu u jiného druhu nebo formy.
2. **I1–I3:** Dva řádky pro tentýž pramen nebo tutéž rodinu důkazů nesmí založit zelenou. Přidej jednoznačnou identitu zdroje a důkazní rodiny; otestuj duplicitní normalizované DOI/URL a skupiny lišící se jen velikostí písmen/mezerami. Obecný typ `other` se nezapočítá. Oprav původní testovací zdroje; ukaž pozitivní kontrolu se dvěma skutečně odlišnými syntetickými prameny a rodinami. Technická deduplikace sama nenahrazuje posouzení nezávislosti.
3. **V1–V2:** Zapsané platné zamítnutí či vrácení dané verze ji zablokuje i s dřívějším datem. Stejná verze se nesmí jen znovu schválit a exportovat; k nové kontrole je potřeba nová verze. Neobnovuj starou zelenou po stažení. Ochrana proti svévolné úpravě/smazání databáze je samostatný nedořešený nález (nepřipisuj ji této opravě).
4. **R1:** Nový koncept sám nesmí skrýt stále platné, schválené červené varování ani odkrýt dřívější zelené hodnocení. Testuj platné varování + koncept, platné varování + nová řádně schválená náhrada, výslovně stažené/neplatné varování (nesmí se dál tvářit jako platný verdikt; bez náhrady nikdy zelená) a zelenou + koncept (bez zelené). Zachovej jednoznačný výstup podle druhu a formy a popiš hranice offline platnosti bez programování aplikace.

Akceptace: přidej cílené regresní testy s fiktivními daty; uveď, které scénáře chybně procházejí na 0.2 a jak dopadnou po změně. Spusť celou sadu `python3 tests/test_data_methodology.py` a uveď skutečný výsledek, commit a zbývající mezery. Pokud testy nespustíš, uváděj pouze připravené. Nezpracovávej znovu T003, neměň main ani frontu, žádné placené služby, skutečné údaje o krmení, veterinární schválení, produkční export ani Android.

## Další etapa
Dot ověří T004 proti přesnému vstupu a rozhodne o další krátké dávce z T003 (zejména shoda a překryv forem, neměnnost revizí, kvalifikace a oddělení schvalovatelů, stažení zdrojů, platnost offline a nejednoznačnost aliasů). Malý veterinární pilot až po uzavření blokujících nálezů a odborné kontrole; žádný verdikt k publikaci bez ní.
