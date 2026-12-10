# MŮŽE TO ŽRÁT? – datové schéma a metodika hodnocení

| | |
|---|---|
| Stav | **NÁVRH (draft)** – neschváleno, neprošlo veterinární kontrolou |
| Verze | 0.1, 2026-12-10 |
| Autor | Claude (příprava databáze, IKu Studio) |
| Schvaluje | Ivan (projekt), veterinární recenzent (odborná část – zatím neurčen) |
| Vychází z | `CLAUDE.md` ve větvi `main` |

Dokument **neobsahuje žádný verdikt o bezpečnosti** a nesmí se tak číst. Konkrétní odborný údaj je v něm jen jeden (příklad v kap. 5.3), slouží k ukázce formátu záznamu.

---

## 1. Zásady

1. Hodnotí se **jeden přesný druh zvířete × jedna přesná forma položky** (surovina, část rostliny, úprava). Mezi druhy se verdikt nepřenáší.
2. **Chybějící informace neznamená bezpečí.** Totéž platí pro „není v seznamu jedovatých“.
3. „Netoxické“ **neznamená** „vhodné jako krmivo“. Toxicita, výživová nevhodnost a mechanické riziko se evidují zvlášť.
4. Verdikt a stav schválení jsou dvě nezávislé věci.
5. Bez schválení veterinářem se nic nepublikuje.
6. Výstup AI není důkaz. Důkazem je jen dohledaný a přečtený zdroj.
7. Bezpečnostní verdikty a varování jsou vždy ve verzi Free.
8. Aplikace nedoporučuje léčbu ani vyvolání zvracení. Při podezření na otravu odkazuje ihned na veterináře, a to ještě před vyhledáváním v katalogu.

## 2. Datové schéma

### 2.1 Přehled entit

```
species ──┐
          ├── assessment ──┬── assessment_text (cs / en)
item ── item_form ─┘       ├── assessment_hazard
  │                        ├── assessment_claim ── claim ── source
  └── item_alias           ├── evidence_gap
                           └── review
content_release (verze exportu do aplikace)
```

Rozšíření proti modelu v `CLAUDE.md`: důkaz je rozdělen na **zdroj** (`source`) a **tvrzení** (`claim`). Jeden zdroj tak může podpořit víc hodnocení a u každého verdiktu je vidět, co přesně ho dokládá.

### 2.2 SQL (SQLite; podklad pro pozdější Room)

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE species (
  species_id      TEXT PRIMARY KEY,           -- stabilní, jazykově nezávislé, např. 'sp_0001'
  scientific_name TEXT NOT NULL UNIQUE,
  name_cs         TEXT NOT NULL,
  name_en         TEXT NOT NULL
);

CREATE TABLE item (
  item_id         TEXT PRIMARY KEY,           -- např. 'it_000001', nikdy se nerecykluje
  item_type       TEXT NOT NULL CHECK (item_type IN ('food','plant','substance','object')),
  name_cs         TEXT NOT NULL,
  name_en         TEXT NOT NULL,
  scientific_name TEXT,                       -- u rostlin povinné
  taxon_ref       TEXT,                       -- ID v taxonomické databázi (WFO / POWO)
  CHECK (item_type <> 'plant' OR scientific_name IS NOT NULL)
);

CREATE TABLE item_alias (
  item_id   TEXT NOT NULL REFERENCES item,
  lang      TEXT NOT NULL CHECK (lang IN ('cs','en','la')),
  alias     TEXT NOT NULL,
  ambiguous INTEGER NOT NULL DEFAULT 0 CHECK (ambiguous IN (0,1)), -- lidový název pro víc taxonů
  PRIMARY KEY (item_id, lang, alias)
);

CREATE TABLE item_form (
  form_id     TEXT PRIMARY KEY,
  item_id     TEXT NOT NULL REFERENCES item,
  part        TEXT NOT NULL DEFAULT 'whole',  -- list, semeno, pecka, slupka, cibule…
  preparation TEXT NOT NULL DEFAULT 'raw',    -- syrové, vařené, sušené, koncentrát…
  UNIQUE (item_id, part, preparation)
);

CREATE TABLE assessment (
  assessment_id  TEXT PRIMARY KEY,
  species_id     TEXT NOT NULL REFERENCES species,
  form_id        TEXT NOT NULL REFERENCES item_form,
  version        INTEGER NOT NULL DEFAULT 1,
  verdict        TEXT NOT NULL DEFAULT 'unknown'
                 CHECK (verdict IN ('safe_conditional','caution','unsafe','unknown')),
  unknown_reason TEXT CHECK (unknown_reason IN ('not_researched','insufficient','conflicting')),
  cross_species_warning INTEGER NOT NULL DEFAULT 0 CHECK (cross_species_warning IN (0,1)),
  workflow_state TEXT NOT NULL DEFAULT 'draft'
                 CHECK (workflow_state IN ('draft','source_checked','vet_approved','rejected','withdrawn')),
  review_due     TEXT,
  UNIQUE (species_id, form_id, version),
  CHECK ((verdict = 'unknown') = (unknown_reason IS NOT NULL))
);

CREATE TABLE assessment_text (
  assessment_id TEXT NOT NULL REFERENCES assessment,
  lang          TEXT NOT NULL CHECK (lang IN ('cs','en')),
  explanation   TEXT NOT NULL,
  restrictions  TEXT,                         -- podmínky, množství jen s doloženým zdrojem
  PRIMARY KEY (assessment_id, lang)
);

CREATE TABLE assessment_hazard (
  assessment_id TEXT NOT NULL REFERENCES assessment,
  hazard_type   TEXT NOT NULL
                CHECK (hazard_type IN ('toxic','nutritional','mechanical','additive','contamination')),
  life_stage    TEXT NOT NULL DEFAULT 'any',
  health_note   TEXT,
  PRIMARY KEY (assessment_id, hazard_type, life_stage)
);

CREATE TABLE source (
  source_id   TEXT PRIMARY KEY,
  source_type TEXT NOT NULL CHECK (source_type IN
              ('peer_reviewed','vet_reference','poison_centre','nutrition_guideline','official_database','other')),
  title       TEXT NOT NULL,
  authors     TEXT,
  publisher   TEXT,
  published   TEXT,                           -- NULL = neznámé
  url         TEXT,
  doi         TEXT,
  license_note TEXT,
  CHECK (url IS NOT NULL OR doi IS NOT NULL)
);

CREATE TABLE claim (
  claim_id       TEXT PRIMARY KEY,
  source_id      TEXT NOT NULL REFERENCES source,
  species_tested TEXT NOT NULL,               -- druh uvedený ve zdroji
  item_tested    TEXT NOT NULL,               -- forma uvedená ve zdroji
  summary        TEXT NOT NULL,               -- vlastní slova, ne opis
  locator        TEXT NOT NULL,               -- kapitola, strana, sekce, abstrakt
  evidence_kind  TEXT NOT NULL CHECK (evidence_kind IN
                 ('experimental','case_report','case_series','review','guideline','database_entry','expert_statement')),
  access_level   TEXT NOT NULL CHECK (access_level IN ('full_text','abstract','snippet','unavailable')),
  date_accessed  TEXT NOT NULL,
  verified_by    TEXT                         -- NULL = neověřeno
);

CREATE TABLE assessment_claim (
  assessment_id TEXT NOT NULL REFERENCES assessment,
  claim_id      TEXT NOT NULL REFERENCES claim,
  relation      TEXT NOT NULL CHECK (relation IN ('supports','contradicts','context')),
  directness    TEXT NOT NULL CHECK (directness IN ('same_species','other_species')),
  PRIMARY KEY (assessment_id, claim_id)
);

CREATE TABLE evidence_gap (
  gap_id        TEXT PRIMARY KEY,
  assessment_id TEXT NOT NULL REFERENCES assessment,
  description   TEXT NOT NULL,
  resolved      INTEGER NOT NULL DEFAULT 0 CHECK (resolved IN (0,1))
);

CREATE TABLE review (
  review_id     TEXT PRIMARY KEY,
  assessment_id TEXT NOT NULL REFERENCES assessment,
  role          TEXT NOT NULL CHECK (role IN ('source_check','veterinary')),
  reviewer      TEXT NOT NULL,
  qualification TEXT,
  decision      TEXT NOT NULL CHECK (decision IN ('approve','return','reject')),
  review_date   TEXT NOT NULL,
  note          TEXT,
  CHECK (role <> 'veterinary' OR qualification IS NOT NULL)
);

CREATE TABLE content_release (
  release_id   TEXT PRIMARY KEY,
  created_date TEXT NOT NULL,
  approved_by  TEXT NOT NULL
);

-- Do produkčního exportu smí jen to, co vrátí tento pohled.
CREATE VIEW v_publishable AS
SELECT a.* FROM assessment a
WHERE a.workflow_state = 'vet_approved'
  AND EXISTS (SELECT 1 FROM review r
              WHERE r.assessment_id = a.assessment_id
                AND r.role = 'veterinary' AND r.decision = 'approve')
  AND (SELECT COUNT(*) FROM assessment_text t WHERE t.assessment_id = a.assessment_id) = 2
  AND (a.verdict = 'unknown' OR EXISTS (
        SELECT 1 FROM assessment_claim ac JOIN claim c USING (claim_id)
        WHERE ac.assessment_id = a.assessment_id AND ac.relation = 'supports'
          AND c.access_level = 'full_text' AND c.verified_by IS NOT NULL))
  AND a.version = (SELECT MAX(b.version) FROM assessment b
                   WHERE b.species_id = a.species_id AND b.form_id = a.form_id);
```

Pohled hlídá jen minimum. Pravidla z kap. 3 (počet a nezávislost zdrojů, druhová shoda) musí navíc kontrolovat exportní skript a recenzent.

Pozn.: pokud je nejnovější verze hodnocení teprve rozpracovaná nebo stažená, pohled nevrátí ani starší schválenou verzi. Je to záměr – aplikace pak ukáže „neznámé“.

### 2.3 Chování aplikace

| Situace | Zobrazení |
|---|---|
| Hodnocení neexistuje v exportu | šedá – „Neposouzeno“ |
| `unknown` / `insufficient` | šedá – „Nedostatek důkazů“ |
| `unknown` / `conflicting` | šedá – „Zdroje se rozcházejí“ |
| `cross_species_warning = 1` | šedá + zřetelné varování, že riziko je popsáno u jiného druhu |
| Nejednoznačný alias | nejdřív výběr konkrétního taxonu, žádný automatický verdikt |

Barvu vždy doprovází text a ikona.

## 3. Metodika hodnocení

### 3.1 Verdikty a minimální podmínky (návrh k veterinárnímu schválení)

| Verdikt | Barva | Minimální podmínky |
|---|---|---|
| `safe_conditional` | zelená | pozitivní doklad vhodnosti pro **tento druh**; aspoň 2 nezávislé zdroje, z toho aspoň 1 druhově specifický; žádný věrohodný protichůdný důkaz; uvedené podmínky |
| `caution` | oranžová | doložené riziko závislé na množství, části, úpravě, věku nebo zdraví, nebo doložené mechanické či výživové omezení pro tento druh |
| `unsafe` | červená | aspoň 1 věrohodný, přečtený a druhově specifický zdroj dokládající závažné riziko |
| `unknown` | šedá | vše ostatní |

Asymetrie je záměrná: na „bezpečné“ je potřeba víc důkazů než na „nebezpečné“.

„Nezávislé“ znamená, že jeden zdroj nepřebírá údaj od druhého. Dva weby citující tutéž studii jsou jeden důkaz.

### 3.2 Rozhodovací postup (v tomto pořadí)

1. Je položka jednoznačně určena (taxon, část, úprava)? Pokud ne, nehodnotit.
2. Existuje druhově specifický důkaz závažné újmy? → `unsafe`.
3. Existuje druhově specifický důkaz podmíněného rizika? → `caution`.
4. Rozcházejí se věrohodné zdroje? → `unknown` / `conflicting`. Rozpor se nikdy neřeší většinou hlasů směrem k zelené.
5. Existuje jen důkaz újmy u jiného druhu? → `unknown` / `insufficient` + `cross_species_warning`.
6. Splňuje položka všechny podmínky pro zelenou? → `safe_conditional`.
7. Jinak `unknown` / `insufficient`.

### 3.3 Množství a podmínky

- Žádné dávky, limity ani „toxické množství“ bez zdroje s přesným lokátorem pro daný druh.
- Údaje se nepřepočítávají mezi druhy ani podle hmotnosti.
- Slova jako „občas“ nebo „málo“ musí mít veterinářem schválenou definici, jinak se nepoužijí.

## 4. Zdroje

### 4.1 Hierarchie

1. Recenzované studie a přehledy se stejným druhem.
2. Veterinární reference a odborné toxikologické databáze.
3. Veterinární toxikologická centra.
4. Autoritativní výživové směrnice (pro vhodnost krmení, ne pro toxicitu).
5. Úřední databáze látek a rostlin (identifikace nebezpečí).
6. Chovatelské weby, blogy, fóra, výstupy AI – jen jako tip, co hledat. **Nikdy jako důkaz.**

### 4.2 Kandidátní registr (stav k 2026-12-10)

Ověřena byla **existence, rozsah a vybrané podmínky užití** přes webové vyhledávání nebo načtení stránky (někdy z uložené kopie). **Jednotlivá toxikologická tvrzení v těchto zdrojích ověřena nebyla.**

| Zdroj | Co jsem zjistil | Omezení | Jak ověřeno |
|---|---|---|---|
| [ASPCA – Toxic and Non-Toxic Plants](https://www.aspca.org/pet-care/aspca-poison-control/toxic-and-non-toxic-plants) | filtry pro psy, kočky, koně; web sám uvádí, že seznam není úplný | pro ostatní naše druhy filtr nemá; [podmínky](https://www.aspca.org/about-us/legal-information) povolují jen osobní nekomerční užití | stránka načtena; podmínky z výsledků hledání |
| [Merck Veterinary Manual](https://www.merckvetmanual.com/) | veterinární reference, autoři nesmí být zaměstnanci Mercku | [FAQ](https://www.merckvetmanual.com/resourcespages/faqs): veřejné a komerční využití obsahu jen s písemným svolením | FAQ načteno |
| [CliniTox, Univerzita Curych](https://www.vpt.uzh.ch/en/research/groupdemuth.html) | veterinární databáze otrav a jedovatých rostlin, určená veterinářům; záznamy uvádějí literaturu | převážně německy; podmínky opětovného užití **neověřeny** (některé stránky zmiňují pravidlo přiměřeného užití) | popis načten; záznamy jen z hledání |
| [Cornell – Plants Poisonous to Livestock](https://poisonousplants.ansci.cornell.edu/php/plants.php) | filtr mj. skot, kozy, ovce, psi, kočky | část obsahu od studentů; patička ©2018; nezařazení neznamená bezpečnost; obrázky jen pro výuku | stránka načtena |
| [EFSA Compendium of Botanicals](https://www.efsa.europa.eu/en/data-report/compendium-botanicals) | látky potenciálně rizikové v rostlinách, poslední verze duben 2025 | nerozhoduje o bezpečnosti; zaměření hlavně na člověka a potraviny; právní podmínky neprostudovány | stránka načtena |
| [FEDIAF Nutritional Guidelines](https://europeanpetfood.org/self-regulation/nutritional-guidelines/) | psi a kočky (verze 2025), samostatný dokument pro králíky | výživa, ne databáze toxinů; komerční užití jen s písemným svolením | stránka načtena, PDF nečteno |
| [Vetere et al. 2025, Avian toxicoses: a review](https://doi.org/10.3389/fvets.2025.1572736), Front. Vet. Sci. | přehled otrav ptáků, obecně i k andulkám | pro konkrétní údaje dohledat primární studie | jen úryvky z hledání |
| [World Flora Online](https://about.worldfloraonline.org/faqs) | taxonomická páteř pod licencí CC0 | jen názvosloví, žádná toxicita | z výsledků hledání |
| [Plants of the World Online (Kew)](https://powo.science.kew.org/about) | taxonomická kontrola názvů | licence dat **neověřena** | z výsledků hledání |

**Mezery:** pro morčata, slepice a andulky zatím nemám dostatečné zdrojové pokrytí a pro kozy a králíky jen částečné. Český veterinární zdroj nebo kontakt na toxikologické poradenství pro zvířata jsem neověřoval.

### 4.3 Licence – nutné rozhodnutí před pilotem

Aplikace má placenou verzi, takže jde o komerční produkt. U ASPCA, Mercku a FEDIAF zjištěné podmínky komerční využití obsahu omezují. Návrh:

- nepřebírat texty, tabulky, obrázky ani strukturu cizích databází,
- vysvětlení psát vlastními slovy a opírat je přednostně o primární literaturu,
- zdroj uvádět jako odkaz,
- před publikací nechat podmínky posoudit právníkem; případně požádat o svolení (bez placených licencí bez souhlasu Ivana).

Nejsem právník; zda citování faktů z těchto zdrojů v komerční aplikaci stačí, z tohoto průzkumu neplyne.

## 5. Postup ověřování

### 5.1 Role

| Role | Kdo | Co dělá |
|---|---|---|
| Rešerše | Claude | hledá, zapisuje tvrzení a mezery; stav nejvýše `draft` |
| Kontrola zdrojů | druhá, nezávislá kontrola (člověk, případně ChatGPT/Codex jako pomocník) | otevře každý zdroj a porovná se záznamem → `source_checked` |
| Odborné schválení | kvalifikovaný veterinář | verdikt a texty → `vet_approved` |
| Vydání | Ivan | schvaluje export |

Kontrola druhým modelem AI nenahrazuje veterináře a sama není důkazem.

### 5.2 Kroky pro jednu kombinaci druh × forma

1. **Identifikace:** přijatý vědecký název, synonyma, české a anglické názvy, část, úprava.
2. **Hledání:** vědecký i běžný název + druh zvířete; projít úrovně 1–5.
3. **Protokol hledání:** zapsat dotazy, databáze, datum i **neúspěšná hledání** (`research/search-log/`).
4. **Ověření zdroje:** existuje URL/DOI, sedí název a autor, tvrzení je opravdu v uvedeném místě, druh a forma odpovídají, zdroj není stažený ani nahrazený.
5. **Úroveň přístupu:** `full_text` / `abstract` / `snippet` / `unavailable`. Verdikt jiný než `unknown` lze publikovat jen s ověřeným tvrzením z plného textu.
6. **Rozpory a mezery:** zapsat, nezamlčovat.
7. **Návrh verdiktu** podle kap. 3.2.
8. **Kontrola zdrojů**, potom **veterinární schválení**.
9. **Překlad:** CS a EN musí říkat totéž; kontroluje se i po každé úpravě.
10. **Revize:** návrh nejpozději za 24 měsíců, ihned při hlášení chyby nebo novém důkazu.

### 5.3 Ukázka záznamu tvrzení (NEschváleno, není to verdikt)

| Pole | Hodnota |
|---|---|
| Zdroj | Hargis AM, Stauber E, Casteel S, Eitner D. *Avocado (Persea americana) intoxication in caged birds.* J Am Vet Med Assoc. 1989;194(1):64–66. [PMID 2914792](https://pubmed.ncbi.nlm.nih.gov/2914792/) |
| `evidence_kind` | `experimental` (PubMed ji řadí jako Case Reports) |
| `species_tested` | andulky (8) a kanáři (8), plus 2 kontrolní andulky |
| `item_tested` | rozmačkané avokádo dvou odrůd, podané sondou |
| `summary` | Po podání uhynulo 6 andulek a 1 kanár; autoři hodnotí avokádo jako vysoce toxické pro andulky a méně pro kanáry. |
| `locator` | abstrakt |
| `access_level` | `abstract` |
| `date_accessed` | 2026-12-10 |
| `verified_by` | NULL |

Co z ukázky plyne:
- kvůli `abstract` zatím **nesmí** do exportu, je potřeba plný text,
- nelze ji přenést na slepice ani jiné druhy (nanejvýš `cross_species_warning`),
- podání sondou není totéž co běžné sežrání; to musí posoudit veterinář.

## 6. Pilot

- Rozsah: **8–12 forem položek × 2–3 druhy** (zhruba 20–30 hodnocení), ne 300 položek.
- Vybrat tak, aby se otestovala metodika: položka s dobře popsaným rizikem; rostlina s rozdíly mezi částmi; položka závislá na úpravě; lidový název pro víc taxonů; položka s očekávanou mezerou v důkazech.
- Druhy: doporučuji psa a kočku (nejlépe pokryté) a jeden hůře pokrytý druh, například andulku.
- Úspěch: každé tvrzení dohledatelné; druhý kontrolor dojde ke stejnému návrhu; veterinář potvrdí použitelnost pravidel; známe čas na jedno hodnocení.

## 7. Otevřené otázky a rizika

1. **Kdo bude veterinární recenzent?** Bez něj nelze nic publikovat. Případná odměna vyžaduje souhlas Ivana.
2. Jsou prahy v kap. 3.1 (2 zdroje pro zelenou, 1 pro červenou) odborně přijatelné?
3. Má `cross_species_warning` zůstat šedá s varováním, nebo má veterinář smět rozhodnout o červené na základě příbuzného druhu? (`CLAUDE.md` zakazuje hodnotit analogií, proto navrhuji šedou.)
4. Konečný seznam druhů. Je potřeba rozlišit i věkové kategorie (mláďata, nosnice, březí či kojící)?
5. **Offline-first a oprava chyb:** chybný verdikt zůstane v zařízení do aktualizace. Návrh: zobrazovat datum obsahu a doporučit aktualizaci, když je starší než dohodnutá mez.
6. Právní posouzení licencí (kap. 4.3) a upozornění pro uživatele.
7. Seznam 300 kandidátů a dřívější podklady nejsou v repozitáři; před rešerší si je vyžádat od koordinátora.
