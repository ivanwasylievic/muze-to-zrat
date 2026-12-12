# MŮŽE TO ŽRÁT? – suchý průchod pilotem na fiktivních případech

| | |
|---|---|
| Stav | **NÁVRH – FIKTIVNÍ CVIČENÍ**; nic zde není ověřený údaj ani verdikt |
| Verze | 0.1, 2026-12-12 |
| Autor | Claude (T011) |
| Příloha k | `docs/PILOT_PROTOCOL.md` (`claude-task-009` @ `5e5f311`); metodika `docs/DATA_METHODOLOGY.md` 0.8 se nemění |

## 0. Co tento dokument je a není

Je to **ruční průchod** šablonou z protokolu (kap. 4) na třech vymyšlených případech, aby se ukázalo, kde se postup zadrhává. Není to pilot, není to revize metodiky a nezměnil se SQL, test, `main` ani fronta.

Všechno níže je **fiktivní**: ID `PF-xx` a `SP-x` jsou zástupná, zdroje `F-1` až `F-6` neexistují, role `P1` (připravující), `K1` (kontrolor zdroje) a `R1` (recenzent) jsou vymyšlené figury, ne lidé. **Žádný skutečný recenzent nic neověřil, nikdo nebyl osloven.** Nepoužil jsem skutečné názvy, URL, citace ani hodnoty dávek; obsah tvrzení je záměrně nahrazen značkou `«tvrzení zástupně»`. Žádný případ nekončí verdiktem ani simulovaným schválením.

Fiktivní zdroje mají typ a rozsah přístupu, aby šlo zkoušet pravidla, a adresu jen ve tvaru `https://example.invalid/F-n` (rezervovaná neexistující doména).

## 1. Tři případy

### Případ 1 – `PF-01` × `SP-A`: kompletní příprava, lze předat

| Pole šablony | Fiktivní vyplnění |
|---|---|
| Podklady (A) | `F-1` (typ: veterinární reference, plný text, přístup 2026-12-12, místo ve zdroji: «kapitola zástupně»); `F-2` (typ: recenzovaný, plný text, přístup 2026-12-12) |
| Tvrzení (B) | `F-1`: «tvrzení zástupně» (typ zjištění: podmíněné riziko, přehled); `F-2`: «tvrzení zástupně» (typ zjištění: podmíněné riziko, experiment) |
| Přiřazení (C) | druh ve zdroji = `SP-A`: ano; přesný taxon, část, úprava a cesta odpovídají `PF-01`: ano; dávka a expozice: «uvedeno ve zdroji, nic nedopsáno» |
| Nezávislost (D) | `F-1` a `F-2` mají **různé** primární prameny a rodiny (`FAM-1`, `FAM-2`); sdílená data: ne |
| Rozpory, mezery (E) | žádný rozpor; mezera: ne |
| Kontrola zdroje (F) | `K1` (jiná osoba než `P1`): zdroje existují a tvrzení odpovídají: ano |
| Revize (G) | **nevyplněno**, čeká na `R1` |
| Navrhovaný stav (H) | neurčeno |

- **Kontrolní krok:** `K1` ověřil existenci a obsah `F-1` a `F-2` (fiktivně), úplnost polí A–F a různost rodin.
- **Stav záznamu:** zdroje zkontrolovány (`source_checked`), čeká na revizi.
- **Důvod:** podmínky přípravy splněny; odborné posouzení dosud neproběhlo.
- **Další vlastník:** `R1` (veterinární recenzent).
- **Lze předat:** **ano.** Předává se jako „podklady ke zkontrolované věci, bez návrhu verdiktu“.

### Případ 2 – `PF-01` × `SP-B`: stejná forma, jiný druh, závěr se nepřenáší

| Pole šablony | Fiktivní vyplnění |
|---|---|
| Podklady (A) | k dispozici jen `F-1` a `F-2` z případu 1; ty se týkají `SP-A`, pro `SP-B` žádný druhově specifický zdroj není |
| Tvrzení (B) | nevyplněno; tvrzení z případu 1 se **nekopíruje** |
| Přiřazení (C) | druh ve zdroji = `SP-B`: **ne**; rozdíl: «zdroje popisují `SP-A`» |
| Nezávislost (D) | netýká se (není co posuzovat) |
| Rozpory, mezery (E) | mezera: ano, chybí druhově specifický zdroj pro `SP-B` |
| Kontrola zdroje (F) | nelze, není co kontrolovat |
| Revize (G) | nevyplněno |
| Navrhovaný stav (H) | neurčeno |

- **Kontrolní krok:** kontrola přesnosti přiřazení (pole C) vyřadila `F-1` a `F-2` jako podporu pro `SP-B`. Na hodnocení `SP-B` nemají žádný vliv, ani jako „kontext“, který by tvrzení nahradil.
- **Stav záznamu:** koncept (`draft`).
- **Důvod:** chybí zdroje pro tento druh; analogie z `SP-A` je podle metodiky nepřípustná.
- **Další vlastník:** `P1` (dohledat zdroje pro `SP-B` a doložit, co bylo hledáno).
- **Lze předat:** **ne.** Záznam zůstává bez verdiktu. Recenzent smí později sám rozhodnout, že důkazy jsou nedostatečné (šedá `insufficient`), ale jen nad zdokumentovaným hledáním; samotná absence zdrojů není verdikt a rozhodně není „bezpečné“.

### Případ 3 – `PF-08` × `SP-A`: rozpor s nedostupným podkladem, vrátit k doplnění

| Pole šablony | Fiktivní vyplnění |
|---|---|
| Podklady (A) | `F-4` (typ: veterinární reference, plný text); `F-5` (typ: recenzovaný, **jen abstrakt**); `F-6` (typ: databáze, **nedostupný**, bez ověření) |
| Tvrzení (B) | `F-4`: «tvrzení zástupně» (typ zjištění: vhodné); `F-5`: «tvrzení zástupně» (typ zjištění: podmíněné riziko, zdánlivě v rozporu s `F-4`) |
| Přiřazení (C) | `F-4`: ano; `F-5`: **částečně**, z abstraktu nelze určit část a cestu |
| Nezávislost (D) | `F-4` a `F-5`: nelze určit (bez plného textu) |
| Rozpory, mezery (E) | rozpor `F-4` × `F-5`; chybí plný text `F-5` a `F-6` |
| Kontrola zdroje (F) | `K1`: `F-4` ověřen; `F-5` pouze abstrakt, **nelze potvrdit**; `F-6` neověřeno |
| Revize (G) | nevyplněno |
| Navrhovaný stav (H) | neurčeno |

- **Kontrolní krok:** `K1` ověřil jen `F-4`. Abstrakt (`F-5`) a nedostupný zdroj (`F-6`) nemohou sloužit jako podpora ani vyvrátit rozpor.
- **Stav záznamu:** vráceno k doplnění (`koncept`, s poznámkou o vrácení; nejde o `return` recenzenta, ten se nekonal).
- **Důvod:** rozpor nelze posoudit bez plného textu `F-5`.
- **Další vlastník:** `P1` (obstarat plný text legálně a bez placené služby; nelze-li, označit `F-5` a `F-6` jako „neověřeno“ a doplnit pole E).
- **Lze předat:** **ne**, dokud `K1` neprovede novou kontrolu. Předat recenzentovi lze i rozpor, ale jen s vyplněnými poli C–F a jasným označením „neověřeno“ u nedostupných podkladů.

## 2. Co se při průchodu ukázalo nejasné

Šablona z `docs/PILOT_PROTOCOL.md` (kap. 4) míchá tři různé věci. Dva z níže popsaných problémů jsou přímo vidět na případech 1 a 3; ostatní plynou ze čtení šablony vedle schématu.

| # | Nejasnost | Kde se projevila | Důsledek |
|---|---|---|---|
| N1 | Pole **H** „Navrhovaný stav (jen pokud jsou splněny A–G)“ závisí na poli **G**, které vyplní až recenzent. Připravující tedy nikdy nesmí nic navrhnout. | případ 1 | pole H je v praxi vždy „neurčeno“, nebo se vyplní předčasně |
| N2 | Slovo „neurčeno“ znamená v šabloně „nikdo zatím nic nenavrhl“, ale šedá (`unknown`) je **rozhodnutí recenzenta** o nedostatku či rozporu důkazů. Tyto dvě věci se zaměňují. | případy 2, 3 | „neurčeno“ by se mohlo vydávat za šedou verdikt |
| N3 | Pole „Stav“ v záhlaví (`draft`, `source_checked`, `vet_review`, `decided`) neodpovídá schématu, kde je `workflow_state` ∈ `draft`, `source_checked`, `vet_approved`, `rejected`, `withdrawn` a vrácení je **rozhodnutí revize** (`return`), ne stav. | případ 3 | „vráceno k doplnění“ nemá oficiální místo; zaměňuje se s `return` |
| N4 | Chybí oddělená **pracovní poznámka** (úvahy, nejistoty připravujícího), takže se píše do polí, která vypadají jako závěr. | všechny | poznámka se může omylem stát součástí záznamu |
| N5 | Ve schématu je výchozí hodnota `verdict = 'unknown'` s `unknown_reason = 'not_researched'`. Kdyby takový záznam někdo omylem schválil, stal by se z něj vydatelný šedý záznam „neposouzeno“ (nález T003 U1 zůstává otevřený). | případ 2 | „neurčeno“ nesmí být nikdy schváleno |
| N6 | Pole B vyžaduje „vlastními slovy“, ale není řečeno, co dělat, když se tvrzení z abstraktu nedá ověřit. | případ 3 | kontrola zdroje nemá pravidlo pro abstrakt |

### Návrh jednoznačných stavů

Oddělit **tři osy**, které se v šabloně slévají:

| Osa | Hodnoty | Kdo mění | Poznámka |
|---|---|---|---|
| 1. Postup záznamu | `koncept` → `zdroje_zkontrolovány` → `předáno_recenzentovi` → `rozhodnuto_recenzentem` (+ `vráceno_k_doplnění` jako vedlejší smyčka) | připravující, kontrolor, koordinátor | `koncept` a `zdroje_zkontrolovány` odpovídají `draft` a `source_checked`; zbytek je zatím mimo schéma a řeší se záznamem revize |
| 2. Výsledek posouzení | `bez_verdiktu` (výchozí) \| `šedá: nedostatek důkazů` \| `šedá: rozpor` \| `zelená` \| `oranžová` \| `červená` | **pouze recenzent** | `bez_verdiktu` = nikdo nerozhodl; šedá je již rozhodnutí; `bez_verdiktu` se **nikdy neschvaluje ani neexportuje** |
| 3. Pracovní poznámka | volný text | připravující, kontrolor | nikdy se nepublikuje a nenahrazuje pole A–F |

Pravidla:
1. Pole H šablony se nahradí osou 2. Připravující ji vyplňuje jen jako `bez_verdiktu`; jiný údaj smí zapsat pouze recenzent.
2. „Neurčeno“ se přestane používat jako stav verdiktu; používá se `bez_verdiktu`.
3. `vráceno_k_doplnění` je stav postupu před předáním (rozhodnutí kontrolora nebo koordinátora). `return` je výlučně rozhodnutí recenzenta v poli G.
4. Šedou (`nedostatek důkazů`, `rozpor`) smí zapsat jen recenzent a jen nad zdokumentovaným hledáním; `neposouzeno` není povolený výsledek revize.

### Pravidla předání recenzentovi

Záznam lze předat, **jen pokud platí všechno**: (1) pole A–F jsou vyplněna a žádné nechybí; (2) kontrolu zdroje provedla jiná osoba než autor; (3) každé podpůrné tvrzení má plný text, nebo je výslovně označeno „neověřeno“ a neslouží jako podpora; (4) přiřazení druhu, části, úpravy a cesty je u každého tvrzení vyhodnoceno (ano/ne/částečně) a nepřenáší se mezi druhy ani formami; (5) nezávislost a rodiny důkazů jsou posouzeny nebo označeny „nelze určit“ s důvodem; (6) rozpory a mezery jsou zapsány; (7) osa 2 je `bez_verdiktu`; (8) pracovní poznámky jsou odděleny.

| Případ | Splněno | Předat? |
|---|---|---|
| 1 | podmínky 1–8 | ano |
| 2 | nesplněno 1, 3, 4 (chybí zdroje pro druh) | ne, vlastník `P1` |
| 3 | nesplněno 1, 3 (abstrakt a nedostupný zdroj jako podpora); rozpor je zapsán | ne, dokud `K1` nezkontroluje doplněné podklady |

## 3. Co musí obsahovat neveřejný balíček pro skutečného recenzenta

Balíček se připraví **mimo tento veřejný repozitář** a nikdo se jím zatím neosloví. Obsahuje:

1. průvodní list: účel, rozsah, verze protokolu a metodiky (identifikátor commitu), co se od recenzenta očekává a že nic z toho se nepublikuje;
2. tabulku případů se zástupnými ID, skutečnými položkami (jen v neveřejné části) a stavem na osách 1–2;
3. pro každý případ vyplněnou šablonu A–F, záznam kontroly zdroje a oddělenou pracovní poznámku;
4. kopie nebo odkazy na zdroje s datem přístupu, rozsahem přístupu a místem uložení plného textu, s ohledem na licence;
5. přehled rodin důkazů a nezávislosti;
6. seznam rozporů, mezer a otázek, na které je třeba odborné rozhodnutí;
7. přehled pravidel metodiky relevantních pro recenzi (verdikty, podmínky pro zelenou, přehodnocení varování) a seznam otevřených bodů T003, které se případu týkají;
8. formulář rozhodnutí: `approve` / `return` / `reject`, poznámka, kvalifikace a datum, navrhovaná platnost revize;
9. prohlášení o střetu zájmů a o tom, kdo záznam připravil a kdo zdroje zkontroloval;
10. výslovné upozornění, že recenzent rozhoduje o odborném obsahu a že se pilot týká postupu, ne doporučení pro chovatele.

Nesmí obsahovat tokeny, osobní údaje bez souhlasu ani výstupy AI vydávané za důkaz.

## 4. Které metriky lze tímto průchodem jen vyzkoušet

| Metrika z protokolu | Co ruční průchod ukázal | Stav |
|---|---|---|
| M1 dohledatelnost 100 % | šablona se dá zkontrolovat na úplnost polí (případ 1 prošel, případ 3 ne); **existenci zdrojů nelze ověřit**, protože jsou fiktivní | formální zkouška úplnosti, nic neměřeno |
| M2 omylem exportovaný záznam 0 | export se neprovádí; průchod nic neexportuje | netestovatelné bez exportu |
| M3 neověřený zdroj jako podpora 0 | pravidlo „abstrakt a nedostupný zdroj nejsou podpora“ se dalo použít na případ 3 | zkouška pravidla, ne měření |
| M4 záznam neshod | případ 3 vytvořil jeden záznam o rozporu a vrácení | zkouška formátu, nikoli četnosti |
| M5 pole D a E vyplněna | vyplnění je možné; hodnota „nelze určit“ je potřeba povolit | zkouška |
| M6 verdikt jen po kontrole a recenzi | pravidla předání (kap. 2) to vynucují organizačně; **databáze to neověřovala** | zkouška postupu |
| M7 lhůta do rozhodnutí | neměřeno | **neměřeno do skutečného pilotu** |
| M8 pracnost na hodnocení | neměřeno; fiktivní průchod pracnost skutečné práce neodráží | **neměřeno do skutečného pilotu** |
| M9 podíl šedých | tři případy nemají statistický význam | **neměřeno do skutečného pilotu** |

Rovněž zůstává neověřeno, zda skutečný recenzent šablonu pochopí a použije, kolik času mu zabere a zda navržené osy stavů vyhovují jeho práci.

## 5. Provedené kontroly tohoto dokumentu

Dokument byl napsán, ne spuštěn; pilot neproběhl a nikdo nebyl osloven. Provedl jsem tyto kontroly: (1) mění se jediný soubor `docs/PILOT_DRY_RUN.md`; (2) v dokumentu není skutečný název položky, URL jiná než rezervovaná `example.invalid`, citace ani dávka; (3) tabulky mají shodný počet sloupců; (4) hodnoty stavů `draft`, `source_checked`, `vet_approved`, `rejected`, `withdrawn` a výchozí `unknown`/`not_researched` jsem porovnal se schématem v `docs/DATA_METHODOLOGY.md` 0.8; (5) žádný případ nekončí verdiktem ani simulovaným schválením.
