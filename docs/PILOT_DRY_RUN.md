# MŮŽE TO ŽRÁT? – suchý průchod pilotem na fiktivních případech

| | |
|---|---|
| Stav | **NÁVRH – FIKTIVNÍ CVIČENÍ**; nic zde není ověřený údaj ani verdikt |
| Verze | 0.2, 2026-12-12 (T013: stejné tři případy znovu podle šablony 0.2; verze 0.1 byla T011) |
| Autor | Claude (T011, T013) |
| Příloha k | `docs/PILOT_PROTOCOL.md` verze 0.2 (stavy, šablona, podmínky předání a-h, eskalace); metodika `docs/DATA_METHODOLOGY.md` 0.9 (`claude-task-011` @ `fce2373`) se nemění |

## 0. Co tento dokument je a není

Je to **ruční průchod** šablonou 0.2 z protokolu (kap. 3 a 4) na třech vymyšlených případech. Není to pilot, není to revize metodiky a nezměnil se SQL, test, `main` ani fronta.

Všechno níže je **fiktivní**: ID `PF-xx` a `SP-x` jsou zástupná, zdroje `F-1` až `F-6` neexistují, role `P1` (připravující), `K1` (kontrolor zdroje) a `R1` (recenzent) jsou vymyšlené figury, ne lidé. **Žádný skutečný recenzent nic neověřil, nikdo nebyl osloven.** Nepoužil jsem skutečné názvy, URL, citace ani dávky; obsah tvrzení je nahrazen značkou `«tvrzení zástupně»`. Fiktivní zdroje mají adresu jen ve tvaru `https://example.invalid/F-n`. **Žádný případ nekončí verdiktem ani simulovaným schválením**; pole G a H zůstávají u všech případů prázdná.

Slovník se definuje jen v protokolu 0.2 (stavy práce, „bez verdiktu“, neověřená stopa, skutečný rozpor). Zde se nepřevádí na jiná slova.

## 1. Tři případy

### Případ 1: `PF-01` × `SP-A`, předáno recenzentovi bez verdiktu

| Pole šablony 0.2 | Fiktivní vyplnění |
|---|---|
| I. Stav práce | `zdroje_zkontrolovány` → po ověření a-h `předáno_recenzentovi`; vlastník dalšího kroku `R1` |
| A. Zdroje | `F-1` (vet_reference, `full_text`, přístup 2026-12-12, použití: podpora); `F-2` (peer_reviewed, `full_text`, přístup 2026-12-12, použití: podpora); místo uložení plného textu zapsáno mimo repozitář |
| B. Tvrzení | `F-1`: «tvrzení zástupně» (conditional_risk, review); `F-2`: «tvrzení zástupně» (conditional_risk, experimental); místo ve zdroji zapsáno |
| C. Přiřazení | druh ve zdroji = `SP-A`: ano; taxon, část, úprava, cesta odpovídají `PF-01`: ano; dávka a expozice: «uvedeno ve zdroji, nic nedopsáno» |
| D. Nezávislost | různé primární prameny, rodiny `FAM-1`, `FAM-2`; sdílená data: ne |
| E. Rozpory a mezery | skutečný rozpor: žádný; mezery: žádné; neověřené stopy: žádné |
| F. Kontrola zdroje | `K1` (jiná osoba než `P1`): zdroje existují a tvrzení odpovídají: ano |
| G. Revize | **prázdné** |
| H. Výsledek | **prázdné** (= bez verdiktu; nevyplněno ani „bez verdiktu“) |
| J. Pracovní poznámka | uložena odděleně, mimo záznam |

- **Výsledek:** lze předat, stav `předáno_recenzentovi`, role a další krok: recenzent `R1` rozhodne a vyplní G a H.
- **Podmínka, která rozhodla:** splněno a-h protokolu. Konkrétně **g)** G a H jsou prázdná (připravenost šla ověřit bez pole vyhrazeného recenzentovi), **b)** obě podpory mají `full_text` a ověření kontrolorem, **c)** F vyplnila jiná osoba než autor.
- V SQL by odpovídalo: `source_checked` s `review` rolí `source_check`, `verdict='unknown'`, `unknown_reason='not_researched'` (výchozí). Tento stav podle metodiky 0.9 nelze schválit ani vydat; zelená či jiný výsledek může vzniknout jen rozhodnutím recenzenta.

### Případ 2: `PF-01` × `SP-B`, zůstává v konceptu, bez přenosu mezi druhy

| Pole šablony 0.2 | Fiktivní vyplnění |
|---|---|
| I. Stav práce | `koncept`; vlastník dalšího kroku `P1` (dohledat zdroje pro `SP-B` a zapsat, co bylo hledáno) |
| A. Zdroje | pro `SP-B` žádný zdroj; `F-1` a `F-2` se týkají `SP-A` a **nepřebírají se** |
| B. Tvrzení | nevyplněno; tvrzení z případu 1 se nekopíruje |
| C. Přiřazení | druh ve zdroji = `SP-B`: **ne**; rozdíl: «zdroje popisují `SP-A`» |
| D. Nezávislost | netýká se |
| E. Rozpory a mezery | mezera `chybí zdroj pro druh` (`evidence_gap`, nevyřešena); popis hledání zatím nezapsán |
| F. Kontrola zdroje | neproběhla, není co kontrolovat; stav `ke_kontrole_zdroje` se nenastavuje |
| G, H | **prázdné** |

- **Výsledek:** zůstává ve stavu `koncept`, nepředává se. Není to `vráceno_k_doplnění`, protože žádná kontrola ještě nebyla. Role a další krok: `P1` dohledává zdroje pro `SP-B`.
- **Podmínka, která rozhodla:** nesplněno **a)** (A–E nejsou vyplněna) a **d)** (`F-1` a `F-2` pro jiný druh nelze použít jako podporu). Závěr se nepřenáší mezi druhy ani jako „kontext“, který by tvrzení nahradil.
- Absence zdrojů **není verdikt**: šedá `insufficient` se nezapisuje automaticky. Smí ji vyslovit až recenzent nad zdokumentovaným hledáním, které zatím neexistuje. Bez verdiktu ≠ bezpečné.

### Případ 3: `PF-08` × `SP-A`, vráceno k doplnění

| Pole šablony 0.2 | Fiktivní vyplnění |
|---|---|
| I. Stav práce | `vráceno_k_doplnění` (interní vrácení kontrolorem `K1`; **není veterinární `return`**, žádný záznam `review`); důvod: kód `jen abstrakt` + «nezapsány pokusy o plný text»; vlastník dalšího kroku `P1` |
| A. Zdroje | `F-4` (vet_reference, `full_text`, použití: podpora); `F-5` (peer_reviewed, `abstract`, použití: **neověřená stopa**, kód `jen abstrakt`); `F-6` (official_database, `unavailable`, použití: **neověřená stopa**, kód `nedostupný`) |
| B. Tvrzení | `F-4`: «tvrzení zástupně» (suitable); `F-5`: stopa «tvrzení zástupně» z abstraktu (conditional_risk), **není** zapsána jako `supports`; u `F-6` tvrzení bez ověření |
| C. Přiřazení | `F-4`: ano; `F-5`: částečně, z abstraktu nelze určit část a cestu |
| D. Nezávislost | `F-4` / `F-5`: nelze určit, důvod: chybí plný text |
| E. Rozpory a mezery | skutečný rozpor: **žádný** (druhá strana není ověřená plným textem); mezery: `jen neověřená stopa` (`F-5`), `zdroj nedostupný` (`F-6`); pokusy o plný text: **nezapsány** |
| F. Kontrola zdroje | `K1`: `F-4` ověřen; `F-5` a `F-6` nelze potvrdit |
| G, H | **prázdné** |

- **Výsledek:** vráceno k doplnění, stav `vráceno_k_doplnění`. Role a další krok: `P1` zapíše pokusy o plný text `F-5` a `F-6` bezplatnou cestou a doplní C a D; pak znovu kontrola `K1`.
- **Podmínka, která rozhodla:** nesplněno **a)** a **f)**: pole E nemá zapsané pokusy o plný text a důvod nepoužitelnosti `F-5`, `F-6` není plně dohledatelný. Zároveň je splněno pravidlo **b)**: abstrakt a nedostupný zdroj nejsou podpora.
- **Jak se eskaluje příště:** (1) `P1` zapíše pokusy. (2) Když se plný text `F-5` obstará a `K1` ho ověří, vznikne **skutečný rozpor** `F-4` × `F-5` a po zdokumentované kontrole se předá jako „rozpor ke zhodnocení“, G a H opět prázdná; šedou `rozpor` zapisuje jen recenzent. (3) Když plný text po zapsaných pokusech získat nelze, lze záznam předat s mezerou `jen neověřená stopa`; `F-5` se nikdy nevydává za podporu ani za druhou stranu rozporu a o dostatečnosti mezery rozhoduje recenzent.

## 2. Nejasnosti z verze 0.1 a jejich řešení

| # | Nejasnost (T011) | Řešení v protokolu 0.2 |
|---|---|---|
| N1 | H závisela na G, vyplňovala ji připravující | G a H jsou vyhrazena recenzentovi a při předání **prázdná**; připravenost se ověřuje bez nich (podmínka g) |
| N2 | „neurčeno“ se zaměňovalo se šedou | „bez verdiktu“ = prázdné H = interní `unknown`/`not_researched`; šedá `insufficient`/`conflicting` je jen výslovné posouzení recenzenta |
| N3 | stavy šablony neodpovídaly `workflow_state` | tabulka stavů práce s mapováním: `koncept`↔`draft`, `zdroje_zkontrolovány`↔`source_checked`, ostatní procesní; vrácení k doplnění je interní, `return` pouze veterinární |
| N4 | chyběla pracovní poznámka | pole J mimo záznam, nevkládat do A–F |
| N5 | schválení výchozí `not_researched` | technicky uzavřeno v metodice 0.9 (T012, CHECK a trigger, 87 syntetických testů); protokol navíc vyžaduje prázdné H |
| N6 | abstrakt nebo nedostupný zdroj | „neověřená stopa“ s kódem důvodu a mezerou v E; nikdy `supports` ani strana rozporu |

Starší pojmy z verze 0.1 (`bez_verdiktu` s podtržítkem, „neurčeno“, tři „osy“, osm podmínek číslovaných 1 až 8) jsou nahrazeny jednotným slovníkem a podmínkami a-h v protokolu 0.2.

## 3. Co musí obsahovat neveřejný balíček pro skutečného recenzenta

Balíček se připraví **mimo tento veřejný repozitář** a nikdo se jím zatím neosloví. Obsahuje:

1. průvodní list: účel, rozsah, verze protokolu a metodiky (identifikátor commitu), co se od recenzenta očekává a že nic z toho se nepublikuje;
2. tabulku případů se zástupnými ID, skutečnými položkami (jen v neveřejné části) a stavem práce;
3. pro každý případ šablonu A–F s **prázdnými G a H**, záznam kontroly zdroje a odděleně pracovní poznámku;
4. kopie nebo odkazy na zdroje s datem přístupu, rozsahem přístupu a místem uložení plného textu, s ohledem na licence;
5. přehled rodin důkazů a nezávislosti;
6. seznam rozporů, mezer, neověřených stop a otázek, na které je třeba odborné rozhodnutí;
7. přehled pravidel metodiky relevantních pro recenzi a seznam otevřených bodů T003, které se případu týkají (U1 je uzavřeno v 0.9, U3 a U4 zůstávají);
8. formulář rozhodnutí: `approve` / `return` / `reject`, poznámka, kvalifikace a datum, navrhovaná platnost revize;
9. prohlášení o střetu zájmů a o tom, kdo záznam připravil a kdo zdroje zkontroloval;
10. výslovné upozornění, že recenzent rozhoduje o odborném obsahu a že se pilot týká postupu, ne doporučení pro chovatele.

Nesmí obsahovat tokeny, osobní údaje bez souhlasu ani výstupy AI vydávané za důkaz.

## 4. Které metriky lze tímto průchodem jen vyzkoušet

| Metrika z protokolu | Co ruční průchod ukázal | Stav |
|---|---|---|
| M1 dohledatelnost 100 % | úplnost polí lze zkontrolovat (případ 1 prošel, případ 3 ne a případ 2 je koncept); **existenci zdrojů nelze ověřit**, protože jsou fiktivní | formální zkouška úplnosti, nic neměřeno |
| M2 omylem exportovaný záznam 0 | export se neprovádí | **neměřeno**, netestovatelné bez exportu |
| M3 neověřený zdroj jako podpora 0 | pravidlo „neověřená stopa není podpora“ se použilo na případ 3 | zkouška pravidla, ne měření |
| M4 záznam neshod | případ 3 vytvořil jeden záznam o vrácení a mezerách | zkouška formátu, nikoli četnosti |
| M5 pole D a E vyplněna | vyplnění možné; „nelze určit“ musí být povolené s důvodem | zkouška |
| M6 výsledek posouzení (H) jen po kontrole a recenzi | ve všech třech případech je H prázdné; databáze tuto organizační podmínku neověřovala | zkouška postupu |
| M7 lhůta do rozhodnutí | bez verdiktu ve lhůtě nelze změřit | **neměřeno do skutečného pilotu** |
| M8 pracnost na hodnocení | fiktivní průchod pracnost skutečné práce neodráží | **neměřeno do skutečného pilotu** |
| M9 podíl šedých | tři případy nemají statistický význam, šedou nikdo nezapsal | **neměřeno do skutečného pilotu** |

Export, pracnost, lhůty a podíl šedých tedy zůstávají neměřené. Hranice M1–M9 se oproti protokolu 0.2 nemění. Rovněž zůstává neověřeno, zda skutečný recenzent šablonu pochopí a použije.

## 5. Provedené kontroly tohoto dokumentu

Dokument byl napsán, ne spuštěn; pilot neproběhl a nikdo nebyl osloven. Kontroly verze 0.2: (1) mění se jen `docs/PILOT_PROTOCOL.md` a `docs/PILOT_DRY_RUN.md`; (2) v dokumentu není skutečný název položky, URL jiná než rezervovaná `example.invalid`, citace ani dávka; (3) tabulky mají shodný počet sloupců; (4) hodnoty stavů, rolí a výchozí `unknown`/`not_researched` jsem porovnal se schématem v `docs/DATA_METHODOLOGY.md` 0.9; (5) žádný případ nekončí verdiktem ani simulovaným schválením a ve všech jsou G a H prázdná; (6) vyhledal jsem staré rozporné termíny („neurčeno“, `bez_verdiktu`, odkazy na metodiku 0.8) a opravil je.
