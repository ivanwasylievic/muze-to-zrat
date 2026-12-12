# MŮŽE TO ŽRÁT? – datové schéma a metodika hodnocení

| | |
|---|---|
| Stav | **NÁVRH (draft)** – neschváleno, neprošlo veterinární kontrolou |
| Verze | 0.9, 2026-12-12 |
| Autor | Claude (návrh, opravy 0.3 až 0.9); Dot (technická revize 0.2, IKu Studio) |
| Schvaluje | Ivan (projekt), veterinární recenzent (odborná část – zatím neurčen) |
| Vychází z | `CLAUDE.md` ve větvi `main` |

Dokument **neobsahuje žádný verdikt o bezpečnosti** a nesmí se tak číst. Konkrétní odborný údaj je v něm jen jeden (příklad v kap. 5.3), slouží k ukázce formátu záznamu.

---

## 1. Zásady

1. Hodnotí se **jeden přesný druh zvířete × jedna přesná forma položky** (surovina, část rostliny, úprava a cesta expozice). Mezi druhy se verdikt nepřenáší.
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
  └── item_alias           ├── evidence_gap          evidence_family ── claim
                           └── review
content_release (verze exportu do aplikace)
```

Rozšíření proti modelu v `CLAUDE.md`: důkaz je rozdělen na **zdroj** (`source`) a **tvrzení** (`claim`). Jeden zdroj tak může podpořit víc hodnocení a u každého verdiktu je vidět, co přesně ho dokládá.

### 2.2 SQL (SQLite; podklad pro pozdější Room)

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE species (
  species_id      TEXT NOT NULL PRIMARY KEY,           -- stabilní, jazykově nezávislé, např. 'sp_0001'
  scientific_name TEXT NOT NULL UNIQUE,
  name_cs         TEXT NOT NULL,
  name_en         TEXT NOT NULL
);

CREATE TABLE item (
  item_id         TEXT NOT NULL PRIMARY KEY,           -- např. 'it_000001', nikdy se nerecykluje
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
  form_id     TEXT NOT NULL PRIMARY KEY,
  item_id     TEXT NOT NULL REFERENCES item,
  part        TEXT NOT NULL CHECK (length(trim(part)) > 0),
  preparation TEXT NOT NULL CHECK (length(trim(preparation)) > 0),
  exposure_route TEXT NOT NULL CHECK (length(trim(exposure_route)) > 0),
  UNIQUE (item_id, part, preparation, exposure_route)
);

CREATE TABLE assessment (
  assessment_id  TEXT NOT NULL PRIMARY KEY,
  species_id     TEXT NOT NULL REFERENCES species,
  form_id        TEXT NOT NULL REFERENCES item_form,
  version        INTEGER NOT NULL DEFAULT 1 CHECK (typeof(version) = 'integer' AND version > 0),
  verdict        TEXT NOT NULL DEFAULT 'unknown'
                 CHECK (verdict IN ('safe_conditional','caution','unsafe','unknown')),
  unknown_reason TEXT DEFAULT 'not_researched'
                 CHECK (unknown_reason IN ('not_researched','insufficient','conflicting')),
  cross_species_warning INTEGER NOT NULL DEFAULT 0 CHECK (cross_species_warning IN (0,1)),
  workflow_state TEXT NOT NULL DEFAULT 'draft'
                 CHECK (workflow_state IN ('draft','source_checked','vet_approved','rejected','withdrawn')),
  review_due     TEXT CHECK (review_due IS NULL OR date(review_due, '+0 days') IS review_due),
  UNIQUE (species_id, form_id, version),
  CHECK ((verdict = 'unknown') = (unknown_reason IS NOT NULL)),
  -- Výchozí unknown/not_researched je interní „bez verdiktu“ (koncept, příprava podkladů),
  -- nikdy schválený verdikt. Výslovně posouzená šedá je unknown/insufficient nebo conflicting.
  CHECK (NOT (workflow_state = 'vet_approved' AND verdict = 'unknown' AND unknown_reason = 'not_researched')),
  CHECK (cross_species_warning = 0 OR verdict = 'unknown')
);

CREATE TABLE assessment_text (
  assessment_id TEXT NOT NULL REFERENCES assessment,
  lang          TEXT NOT NULL CHECK (lang IN ('cs','en')),
  explanation   TEXT NOT NULL CHECK (length(trim(explanation)) > 0),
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
  source_id   TEXT NOT NULL PRIMARY KEY,
  source_type TEXT NOT NULL CHECK (source_type IN
              ('peer_reviewed','vet_reference','poison_centre','nutrition_guideline','official_database','other')),
  title       TEXT NOT NULL,
  authors     TEXT,
  publisher   TEXT,
  published   TEXT,                           -- NULL = neznámé
  url         TEXT,
  doi         TEXT,
  license_note TEXT,
  CHECK (url IS NOT NULL OR doi IS NOT NULL),
  -- DOI jen v kanonickém tvaru: malými písmeny, bez mezer a bez předpony.
  CHECK (doi IS NULL OR (doi = lower(doi) AND doi GLOB '10.?*/?*' AND doi NOT GLOB ('*[ ' || char(9,10,13) || ']*'))),
  -- URL bez mezer a kotvy; odkaz na doi.org patří do pole doi.
  CHECK (url IS NULL OR ((url GLOB 'https://?*' OR url GLOB 'http://?*')
         AND url NOT GLOB ('*[ #' || char(9,10,13) || ']*') AND lower(url) NOT LIKE '%doi.org/%'))
);

CREATE UNIQUE INDEX source_doi_identity ON source (doi);
-- http/https, 'www.', velikost písmen a koncové lomítko nezakládají nový pramen.
CREATE UNIQUE INDEX source_url_identity ON source (
  rtrim(replace(replace(replace(lower(url), 'https://', ''), 'http://', ''), 'www.', ''), '/')
);

-- Důkazní rodina = jeden původní soubor dat; identifikuje ji jeho primární pramen.
CREATE TABLE evidence_family (
  family_id         TEXT NOT NULL PRIMARY KEY
                    CHECK (family_id <> '' AND family_id NOT GLOB '*[^a-z0-9_-]*'),
  primary_source_id TEXT NOT NULL UNIQUE REFERENCES source,
  description       TEXT NOT NULL CHECK (length(trim(description)) > 0)
);

CREATE TABLE claim (
  claim_id       TEXT NOT NULL PRIMARY KEY,
  source_id      TEXT NOT NULL REFERENCES source,
  species_tested TEXT NOT NULL,               -- druh uvedený ve zdroji
  item_tested    TEXT NOT NULL,               -- forma a cesta expozice uvedené ve zdroji
  matched_species_id TEXT REFERENCES species, -- vyplnit až po kontrole přesné shody
  matched_form_id    TEXT REFERENCES item_form,
  evidence_group     TEXT REFERENCES evidence_family,  -- NULL = původ neověřen
  finding        TEXT NOT NULL CHECK (finding IN
                 ('serious_harm','conditional_risk','suitable','no_harm_observed','inconclusive')),
  summary        TEXT NOT NULL,               -- vlastní slova, ne opis
  locator        TEXT NOT NULL,               -- kapitola, strana, sekce, abstrakt
  evidence_kind  TEXT NOT NULL CHECK (evidence_kind IN
                 ('experimental','case_report','case_series','review','guideline','database_entry','expert_statement')),
  access_level   TEXT NOT NULL CHECK (access_level IN ('full_text','abstract','snippet','unavailable')),
  date_accessed  TEXT NOT NULL CHECK (date(date_accessed, '+0 days') IS date_accessed),
  verified_by    TEXT CHECK (verified_by IS NULL OR length(trim(verified_by)) > 0)                         -- NULL = neověřeno
);

CREATE TABLE assessment_claim (
  assessment_id TEXT NOT NULL REFERENCES assessment,
  claim_id      TEXT NOT NULL REFERENCES claim,
  relation      TEXT NOT NULL CHECK (relation IN ('supports','contradicts','context')),
  PRIMARY KEY (assessment_id, claim_id)
);

CREATE TABLE evidence_gap (
  gap_id        TEXT NOT NULL PRIMARY KEY,
  assessment_id TEXT NOT NULL REFERENCES assessment,
  description   TEXT NOT NULL,
  resolved      INTEGER NOT NULL DEFAULT 0 CHECK (resolved IN (0,1))
);

CREATE TABLE review (
  review_id     TEXT NOT NULL PRIMARY KEY,
  assessment_id TEXT NOT NULL REFERENCES assessment,
  role          TEXT NOT NULL CHECK (role IN ('source_check','veterinary')),
  reviewer      TEXT NOT NULL CHECK (length(trim(reviewer)) > 0),
  qualification TEXT,
  decision      TEXT NOT NULL CHECK (decision IN ('approve','return','reject')),
  review_date   TEXT NOT NULL CHECK (date(review_date, '+0 days') IS review_date),
  note          TEXT,
  CHECK (role <> 'veterinary' OR (qualification IS NOT NULL AND length(trim(qualification)) > 0))
);

CREATE TABLE content_release (
  release_id   TEXT NOT NULL PRIMARY KEY,
  created_date TEXT NOT NULL,
  approved_by  TEXT NOT NULL
);

-- Veterinární schválení nelze zapsat k interní hodnotě „bez verdiktu“.
-- Vrácení či zamítnutí a kontrola zdroje (source_check) zůstávají možné.
CREATE TRIGGER review_no_approval_of_placeholder BEFORE INSERT ON review
WHEN NEW.role = 'veterinary' AND NEW.decision = 'approve'
 AND EXISTS (SELECT 1 FROM assessment a
             WHERE a.assessment_id = NEW.assessment_id
               AND a.verdict = 'unknown' AND a.unknown_reason = 'not_researched')
BEGIN SELECT RAISE(ABORT, 'a not_researched placeholder cannot be approved'); END;

-- Ke shodě nestačí příznak: ověřený druh, forma a cesta expozice musejí souhlasit.
CREATE VIEW v_direct_support AS
SELECT a.assessment_id, c.source_id, c.evidence_group, c.claim_id
FROM assessment a
JOIN assessment_claim ac USING (assessment_id)
JOIN claim c USING (claim_id)
JOIN source s USING (source_id)
WHERE ac.relation = 'supports'
  AND s.source_type <> 'other'
  AND c.access_level = 'full_text' AND c.verified_by IS NOT NULL
  AND c.matched_species_id = a.species_id AND c.matched_form_id = a.form_id;

-- 1) Způsobilost JEDNÉ verze. Technická brána, nikoli náhrada odborného rozhodnutí.
CREATE VIEW v_eligible AS
SELECT a.* FROM assessment a
WHERE a.workflow_state = 'vet_approved'
  AND a.review_due >= date('now')  -- UTC, včetně posledního dne platnosti
  AND EXISTS (
    SELECT 1 FROM review r
    WHERE r.assessment_id = a.assessment_id AND r.role = 'veterinary'
      AND r.decision = 'approve' AND r.review_date <= date('now')
      AND a.review_due >= r.review_date
  )
  -- Zapsané zamítnutí nebo vrácení verze ji blokuje trvale, bez ohledu na datum.
  AND NOT EXISTS (
    SELECT 1 FROM review r
    WHERE r.assessment_id = a.assessment_id AND r.role = 'veterinary' AND r.decision <> 'approve'
  )
  AND (SELECT COUNT(*) FROM assessment_text t WHERE t.assessment_id = a.assessment_id) = 2
  AND (
    -- Šedá se závažnou újmou téhož druhu a přesné formy (cesty) nemá platný verdikt.
    (a.verdict = 'unknown' AND a.unknown_reason IN ('insufficient','conflicting')
     AND NOT EXISTS (SELECT 1 FROM claim h
                     WHERE h.finding = 'serious_harm' AND h.verified_by IS NOT NULL
                       AND h.matched_species_id = a.species_id AND h.matched_form_id = a.form_id))
    OR (
      a.verdict <> 'unknown'
      AND EXISTS (SELECT 1 FROM v_direct_support d WHERE d.assessment_id = a.assessment_id)
      AND (a.verdict <> 'safe_conditional' OR (
        (SELECT COUNT(DISTINCT source_id) FROM v_direct_support d
         WHERE d.assessment_id = a.assessment_id AND d.evidence_group IS NOT NULL) >= 2
        AND (SELECT COUNT(DISTINCT evidence_group) FROM v_direct_support d
             WHERE d.assessment_id = a.assessment_id) >= 2
        AND (SELECT COUNT(*) FROM assessment_text t
             WHERE t.assessment_id = a.assessment_id AND length(trim(t.restrictions)) > 0) = 2
        AND NOT EXISTS (SELECT 1 FROM assessment_claim c
                        WHERE c.assessment_id = a.assessment_id AND c.relation = 'contradicts')
        AND NOT EXISTS (SELECT 1 FROM evidence_gap g
                        WHERE g.assessment_id = a.assessment_id AND g.resolved = 0)
        -- Ověřená závažná újma i podmíněné riziko blokují i bez připojení k hodnocení.
        AND NOT EXISTS (SELECT 1 FROM claim h
                        WHERE h.finding IN ('serious_harm','conditional_risk') AND h.verified_by IS NOT NULL
                          AND h.matched_species_id = a.species_id AND h.matched_form_id = a.form_id)
      ))
    )
  )
  ;

-- Co bylo skutečně vydáno. Jen tím se starší verze nahrazuje trvale.
CREATE TABLE content_release_item (
  release_id    TEXT NOT NULL REFERENCES content_release,
  assessment_id TEXT NOT NULL REFERENCES assessment,
  PRIMARY KEY (release_id, assessment_id)
);

-- 2) Kandidáti na zveřejnění: varování (červené, oranžové), nebo nejnovější verze.
CREATE VIEW v_candidate AS
SELECT e.* FROM v_eligible e
WHERE e.verdict IN ('unsafe','caution')
   OR NOT EXISTS (SELECT 1 FROM assessment b
                  WHERE b.species_id = e.species_id AND b.form_id = e.form_id
                    AND b.version > e.version);

-- Výslovné přehodnocení varování novou zelenou revizí. Nic neschvaluje ani nevytváří verdikt:
-- jen dohledatelně váže platné varování, konkrétní zelenou verzi, její veterinární
-- schválení a ověřený podklad. Platnost se posuzuje v pohledu v_valid_reassessment.
CREATE TABLE warning_reassessment (
  reassessment_id       TEXT NOT NULL PRIMARY KEY,
  warning_assessment_id TEXT NOT NULL REFERENCES assessment,
  green_assessment_id   TEXT NOT NULL REFERENCES assessment,
  review_id             TEXT NOT NULL REFERENCES review,  -- veterinární schválení TÉTO zelené revize
  basis_claim_id        TEXT NOT NULL REFERENCES claim,   -- konkrétní podklad (zdroj, lokátor v claim)
  rationale             TEXT NOT NULL CHECK (length(trim(rationale)) > 0),  -- stručné zdůvodnění
  UNIQUE (warning_assessment_id, green_assessment_id)
);

CREATE TRIGGER reassessment_structure BEFORE INSERT ON warning_reassessment
WHEN NOT EXISTS (
  SELECT 1 FROM assessment w, assessment g, review r, v_direct_support d
  WHERE w.assessment_id = NEW.warning_assessment_id AND w.verdict IN ('unsafe','caution')
    AND g.assessment_id = NEW.green_assessment_id AND g.verdict = 'safe_conditional'
    AND g.species_id = w.species_id AND g.form_id = w.form_id AND g.version > w.version
    AND r.review_id = NEW.review_id AND r.assessment_id = g.assessment_id
    AND r.role = 'veterinary' AND r.decision = 'approve'
    -- Podklad musí splnit tytéž podmínky jako přímá podpora (v_direct_support):
    -- plný text, ověření, způsobilý typ zdroje, přesná shoda druhu a formy, připojení jako podpora.
    AND d.assessment_id = g.assessment_id AND d.claim_id = NEW.basis_claim_id)
BEGIN SELECT RAISE(ABORT, 'reassessment must reference the exact warning, the green revision, its veterinary approval and a verified supporting claim'); END;
CREATE TRIGGER reassessment_no_update BEFORE UPDATE ON warning_reassessment
BEGIN SELECT RAISE(ABORT, 'reassessment is immutable'); END;
CREATE TRIGGER reassessment_no_delete BEFORE DELETE ON warning_reassessment
BEGIN SELECT RAISE(ABORT, 'reassessment is immutable'); END;

-- Dosud platné varování: kandidát, který nebyl vydáním nahrazen novější verzí.
CREATE VIEW v_live_warning AS
SELECT w.* FROM v_candidate w
WHERE w.verdict IN ('unsafe','caution')
  AND NOT EXISTS (SELECT 1 FROM content_release_item i
                  JOIN assessment b ON b.assessment_id = i.assessment_id
                  WHERE b.species_id = w.species_id AND b.form_id = w.form_id
                    AND b.version > w.version);

-- Podklad přehodnocení bez požadavku, aby varování bylo stále platné: zelená je způsobilá,
-- odkazované veterinární schválení platí a konkrétní podklad splňuje podmínky přímé podpory.
-- Používá se i po vydání, kdy je původní varování už historicky nahrazené.
CREATE VIEW v_reassessment_basis AS
SELECT x.* FROM warning_reassessment x
JOIN v_eligible g ON g.assessment_id = x.green_assessment_id AND g.verdict = 'safe_conditional'
JOIN assessment w ON w.assessment_id = x.warning_assessment_id
WHERE g.species_id = w.species_id AND g.form_id = w.form_id AND g.version > w.version
  AND EXISTS (SELECT 1 FROM review r
              WHERE r.review_id = x.review_id AND r.assessment_id = g.assessment_id
                AND r.role = 'veterinary' AND r.decision = 'approve'
                AND r.review_date <= date('now') AND g.review_due >= r.review_date)
  -- Konkrétní podklad se znovu kontroluje při každém výběru, ne jen při založení vazby.
  AND EXISTS (SELECT 1 FROM v_direct_support d
              WHERE d.assessment_id = g.assessment_id AND d.claim_id = x.basis_claim_id);

-- Platné přehodnocení dosud platného varování (před vydáním).
CREATE VIEW v_valid_reassessment AS
SELECT x.* FROM v_reassessment_basis x
JOIN v_live_warning w ON w.assessment_id = x.warning_assessment_id;

-- Vydání zelené, která nahradila varování, si pamatuje použitá přehodnocení. Záznam se
-- pořizuje v témže příkazu jako položka vydání (dokud je varování ještě platné) a nelze jej měnit.
CREATE TABLE content_release_basis (
  release_id      TEXT NOT NULL REFERENCES content_release,
  assessment_id   TEXT NOT NULL REFERENCES assessment,
  reassessment_id TEXT NOT NULL REFERENCES warning_reassessment,
  PRIMARY KEY (release_id, assessment_id, reassessment_id)
);
CREATE TRIGGER release_basis_no_update BEFORE UPDATE ON content_release_basis
BEGIN SELECT RAISE(ABORT, 'release history is immutable'); END;
CREATE TRIGGER release_basis_no_delete BEFORE DELETE ON content_release_basis
BEGIN SELECT RAISE(ABORT, 'release history is immutable'); END;

-- Zelená, která smí nahradit varování: každé starší platné varování má platné přehodnocení.
CREATE VIEW v_cleared_green AS
SELECT g.* FROM v_candidate g
WHERE g.verdict = 'safe_conditional'
  AND NOT EXISTS (SELECT 1 FROM v_live_warning w
                  WHERE w.species_id = g.species_id AND w.form_id = g.form_id
                    AND w.version < g.version
                    AND NOT EXISTS (SELECT 1 FROM v_valid_reassessment r
                                    WHERE r.warning_assessment_id = w.assessment_id
                                      AND r.green_assessment_id = g.assessment_id));

-- 3) Výběr: nejvýše jeden záznam pro druh a formu.
--    Novější šedá (`unknown`) nenahradí starší platné varování.
CREATE VIEW v_publishable AS
SELECT a.* FROM v_candidate a
WHERE NOT EXISTS (SELECT 1 FROM v_candidate b
                  WHERE b.species_id = a.species_id AND b.form_id = a.form_id
                    AND b.version > a.version
                    AND (b.verdict IN ('unsafe','caution')            -- novější varování
                         OR (a.verdict IN ('unsafe','caution')        -- jen doložená zelená
                             AND b.assessment_id IN (SELECT assessment_id FROM v_cleared_green))))
  AND (a.verdict <> 'safe_conditional' OR a.assessment_id IN (SELECT assessment_id FROM v_cleared_green))
  -- Vydaná zelená, která nahradila varování, platí jen dokud platí použitá přehodnocení.
  AND NOT EXISTS (SELECT 1 FROM content_release_basis rb
                  WHERE rb.assessment_id = a.assessment_id
                    AND rb.reassessment_id NOT IN (SELECT reassessment_id FROM v_reassessment_basis))
  AND NOT (a.verdict = 'unknown'
           AND EXISTS (SELECT 1 FROM v_live_warning w
                       WHERE w.species_id = a.species_id AND w.form_id = a.form_id
                         AND w.version < a.version))
  AND NOT EXISTS (SELECT 1 FROM content_release_item i
                  JOIN assessment b ON b.assessment_id = i.assessment_id
                  WHERE b.species_id = a.species_id AND b.form_id = a.form_id
                    AND b.version > a.version);

CREATE TRIGGER release_item_only_publishable BEFORE INSERT ON content_release_item
WHEN NEW.assessment_id NOT IN (SELECT assessment_id FROM v_publishable)
BEGIN SELECT RAISE(ABORT, 'only publishable assessments can be released'); END;
CREATE TRIGGER release_item_record_basis BEFORE INSERT ON content_release_item
BEGIN
  INSERT INTO content_release_basis
    SELECT NEW.release_id, NEW.assessment_id, r.reassessment_id
    FROM v_valid_reassessment r WHERE r.green_assessment_id = NEW.assessment_id;
END;
CREATE TRIGGER release_item_no_update BEFORE UPDATE ON content_release_item
BEGIN SELECT RAISE(ABORT, 'release history is immutable'); END;
CREATE TRIGGER release_item_no_delete BEFORE DELETE ON content_release_item
BEGIN SELECT RAISE(ABORT, 'release history is immutable'); END;

-- Cílená kontrola: situace, které musí před vydáním projít člověk.
CREATE VIEW v_needs_attention AS
SELECT p.species_id, p.form_id, 'warning_kept_over_approved_newer' AS reason
FROM v_publishable p
WHERE EXISTS (SELECT 1 FROM assessment b JOIN review r ON r.assessment_id = b.assessment_id
              WHERE b.species_id = p.species_id AND b.form_id = p.form_id AND b.version > p.version
                AND r.role = 'veterinary' AND r.decision = 'approve')
UNION
SELECT g.species_id, g.form_id, 'grey_does_not_replace_valid_warning'
FROM v_eligible g
WHERE g.verdict = 'unknown'
  AND EXISTS (SELECT 1 FROM v_live_warning w
              WHERE w.species_id = g.species_id AND w.form_id = g.form_id AND w.version < g.version)
UNION
SELECT g.species_id, g.form_id, 'green_without_valid_reassessment_keeps_warning'
FROM v_eligible g
WHERE g.verdict = 'safe_conditional'
  AND EXISTS (SELECT 1 FROM v_live_warning w
              WHERE w.species_id = g.species_id AND w.form_id = g.form_id AND w.version < g.version
                AND NOT EXISTS (SELECT 1 FROM v_valid_reassessment r
                                WHERE r.warning_assessment_id = w.assessment_id
                                  AND r.green_assessment_id = g.assessment_id))
UNION
SELECT a.species_id, a.form_id, 'placeholder_marked_approved'
FROM assessment a
WHERE a.verdict = 'unknown' AND a.unknown_reason = 'not_researched' AND a.workflow_state = 'vet_approved'
UNION
SELECT b.species_id, b.form_id, 'released_placeholder_needs_review'
FROM content_release_item i JOIN assessment b ON b.assessment_id = i.assessment_id
WHERE b.verdict = 'unknown' AND b.unknown_reason = 'not_researched'
UNION
SELECT g.species_id, g.form_id, 'grey_conflicts_with_verified_serious_harm'
FROM assessment g
WHERE g.verdict = 'unknown' AND g.workflow_state = 'vet_approved'
  AND EXISTS (SELECT 1 FROM claim h
              WHERE h.finding = 'serious_harm' AND h.verified_by IS NOT NULL
                AND h.matched_species_id = g.species_id AND h.matched_form_id = g.form_id)
UNION
SELECT g.species_id, g.form_id, 'released_green_basis_claim_lost'
FROM content_release_basis rb JOIN assessment g ON g.assessment_id = rb.assessment_id
JOIN warning_reassessment x ON x.reassessment_id = rb.reassessment_id
WHERE NOT EXISTS (SELECT 1 FROM v_direct_support d
                  WHERE d.assessment_id = g.assessment_id AND d.claim_id = x.basis_claim_id)
UNION
SELECT g.species_id, g.form_id, 'released_green_review_invalid'
FROM content_release_basis rb JOIN assessment g ON g.assessment_id = rb.assessment_id
JOIN warning_reassessment x ON x.reassessment_id = rb.reassessment_id
WHERE NOT EXISTS (SELECT 1 FROM review r
                  WHERE r.review_id = x.review_id AND r.assessment_id = g.assessment_id
                    AND r.role = 'veterinary' AND r.decision = 'approve'
                    AND r.review_date <= date('now') AND g.review_due >= r.review_date)
UNION
SELECT g.species_id, g.form_id, 'released_green_no_longer_eligible'
FROM content_release_basis rb JOIN assessment g ON g.assessment_id = rb.assessment_id
WHERE g.assessment_id NOT IN (SELECT assessment_id FROM v_eligible)
UNION
SELECT b.species_id, b.form_id, 'released_before_but_nothing_publishable'
FROM content_release_item i JOIN assessment b ON b.assessment_id = i.assessment_id
WHERE NOT EXISTS (SELECT 1 FROM v_publishable p
                  WHERE p.species_id = b.species_id AND p.form_id = b.form_id);
```

Identifikátory shody se přidělují po skutečné kontrole tvrzení, nikdy z názvu nebo z příznaku u odkazu. Jiná část, úprava nebo cesta expozice musí být u posuzované formy pouze kontext, ne podpora verdiktu.

**Zjištění (`finding`)** zadává člověk strukturovaně, nikdy se neodhaduje z textu. Ověřené `serious_harm` nebo `conditional_risk` pro stejný druh a přesnou formu (včetně cesty expozice) zablokuje zelenou, i když tvrzení není k hodnocení připojeno. Platí to i pro zdroj typu `other`, protože jde jen o zablokování. Na jiný druh ani jinou formu se újma ani riziko tímto pravidlem nepřenáší a samy nevytvářejí oranžový ani červený verdikt. Ověřená `serious_harm` téhož druhu a přesné formy (cesty) navíc zablokuje export šedé `unknown` (např. `insufficient`), i když tvrzení není připojeno; případ je ve `v_needs_attention` a rozhoduje o něm člověk. Běžná šedá bez takové újmy zůstává dostupná.

**Identita zdrojů.** DOI se ukládá v kanonickém tvaru a je jedinečné. URL se pro porovnání zbavuje protokolu, `www.`, velikosti písmen a koncového lomítka. Porovnání je záměrně přísné a může výjimečně odmítnout dvě různé adresy lišící se jen velikostí písmen. `evidence_family` má kód z malých písmen, číslic, `_` a `-` a váže se na jeden primární pramen. Zdroj typu `other` nepodporuje žádný verdikt. Technická deduplikace **nenahrazuje posouzení nezávislosti**: dvě různé adresy téhož díla nebo dva soubory dat o týchž zvířatech musí odhalit kontrolor.

**Rozhodnutí veterináře.** Jakékoli zapsané `reject` nebo `return` s rolí `veterinary` blokuje danou verzi trvale, i když nese dřívější datum než schválení. Nové schválení téže verze nepomůže; je nutná nová verze. Budoucí schválení, chybějící nebo propadlá platnost blokují export. Platnost stanoví recenzent; návrh intervalu je v kap. 5.2.

**Verze.** Způsobilost (`v_eligible`) se posuzuje pro každou verzi zvlášť; výběr (`v_publishable`) vrací pro druh a formu nejvýše jeden záznam. Samotný řádek schválení v historii nic nenahrazuje.

| Stav | Export |
|---|---|
| způsobilé červené nebo oranžové v1 + v2, která způsobilá není (koncept, chybí překlad nebo opora, `return`, `reject`, neplatná revize) | v1 zůstává |
| způsobilé varování v1 + způsobilé varování v2 | jen v2 |
| způsobilé červené nebo oranžové v1 + způsobilá zelená v2 **bez** platného přehodnocení | v1 zůstává; případ je ve `v_needs_attention` |
| totéž s platným přehodnocením každého platného varování | jen zelená v2 |
| způsobilé červené nebo oranžové v1 + způsobilá šedá (`unknown`) v2 | v1 zůstává; případ je ve `v_needs_attention`; šedá nastoupí až po zaznamenaném stažení, zamítnutí či vypršení v1 |
| šedá se zapsanou ověřenou závažnou újmou téhož druhu a přesné formy | nic; k lidské kontrole, verdikt se automaticky nevytváří |
| v2 skutečně vydaná (`content_release_item`), potom zamítnutá, stažená nebo propadlá | nic; v1 se neobnovuje |
| v2 způsobilá, ale nikdy nevydaná, potom vrácená nebo zamítnutá | v1 zůstává |
| samo v1 stažené, zamítnuté nebo propadlé, bez způsobilé náhrady | nic; nikdy zelená |
| zelená nebo šedá v1 + jakákoli novější verze | v1 se neexportuje |

**Hranice historie.** „Skutečně nahrazené“ lze od konceptu spolehlivě odlišit jen podle záznamu o vydání. Exportér proto musí v téže transakci přečíst `v_publishable` a zapsat každou vydanou verzi do `content_release_item`; zapsat lze jen právě publikovatelnou verzi a záznam nelze měnit ani smazat. **Pokud by verze odešla bez tohoto zápisu, databáze ji od konceptu neodliší a starší varování se může vrátit.** Pohled `v_needs_attention` před vydáním ukáže dvojice, kde varování přetrvává přes novější schválenou verzi, nebo kde se po dřívějším vydání už nic neexportuje. Neprázdný výsledek musí projít člověk.

**Hranice offline platnosti.** Pohled hodnotí stav jen v okamžiku exportu. Zařízení se o stažení nebo zamítnutí dozví až s aktualizací obsahu. Export proto musí nést `review_due`; po tomto datu aplikace nesmí záznam zobrazovat jako platný verdikt a nikdy jako zelenou. Chování se zatím neprogramuje.

Změny důkazů, verdiktu, překladu nebo podmínek po schválení patří do nové verze, ne do tiché editace schválené verze. Tento invariant musí vynutit budoucí editor a export; přímé SQLite zápisy (úpravy, mazání, `INSERT OR REPLACE`) jej samy nevynucují.

Exportér musí výslovně číst jen `v_publishable` v jedné transakci, nikoli kopírovat pracovní databázi, a zaznamenat datum a seznam verzí v exportu. Před publikací musí ověřit správné použití důkazních rodin, odborné posouzení rozporů, shodu překladů a schválení vlastníkem. Pohled sám neprokazuje odbornost ani bezpečnost. Reprodukovatelná technická kontrola: `python3 tests/test_data_methodology.py` z kořene repozitáře; pouze fiktivní záznamy, žádný export skutečných verdiktů.

### 2.2.1 Změny 0.3 a zbývající mezery

| Nález (CLAUDE_REVIEW_002) | 0.2 | 0.3 |
|---|---|---|
| E3: zelená s nepřipojenou ověřenou závažnou újmou | exportovala se | blokována |
| I1: skupiny `g1` a `G1` | exportovala se | nekanonický kód odmítnut |
| I2: dva řádky se stejnou URL nebo DOI | exportovala se | zápis odmítnut |
| I3: dva zdroje typu `other` | exportovala se | nezapočítají se |
| V1, V2: zamítnutí nebo vrácení se starším datem | exportovalo se | blokováno |
| R1: koncept skryje červené varování | skryl | varování zůstává |

**Ověření 2026-12-11** (smyšlená data, Python 3.13, SQLite 3.53): `python3 tests/test_data_methodology.py` – 36 testů, všechny prošly. Tytéž scénáře upravené jen o chybějící sloupec a tabulku proti schématu z `7f921fa` selhaly pro E3, I1 (kód rodiny), I2, I3, V1–V2 a R1. Android ani starší verze SQLite ověřeny nebyly.

Záměrně neřešeno v 0.3 (stav po 0.4 viz 2.2.2): ostatní nálezy E1, E2, E4–E7 (druhová shoda textu, soulad `finding` s verdiktem, újma u jiného druhu, překryv forem, rizika u zelené a oranžové), `conditional_risk` bez připojení zelenou neblokuje, V3–V8 (ochrana databáze, `source_check`, identita schvalovatelů), R2–R4, U1–U4, A1–A4. Stejně jako dřív koncept skryje **oranžové** varování; rozšíření výjimky z červené vyžaduje rozhodnutí koordinátora.

### 2.2.2 Změny 0.4

| Případ | 0.3 | 0.4 |
|---|---|---|
| červené v1 + „schválená“ v2 bez anglického textu | nic se neexportovalo | v1 zůstává |
| červené v1 + v2 schválená a potom `return` / `reject` (nevydaná) | nic | v1 zůstává |
| oranžové v1 + koncept | nic | v1 zůstává |
| nepřipojené ověřené `conditional_risk`, zelená | exportovala se | blokována |

**Ověření 2026-12-11** (smyšlená data, Python 3.13, SQLite 3.53): všech 45 testů prošlo, včetně průchodu všech kombinací verdiktů a stavů tří verzí (nejvýše jeden záznam, zelená jen z nejnovější verze). Android ani starší verze SQLite ověřeny nebyly. Stejné testy spuštěné proti schématu 0.3 (b00a13b) skončily 15 selháními a 7 chybami, včetně obou případů z T004 (novější verze bez anglického textu a novější verze s `return`, u červené i oranžové), oranžové + koncept a nepřipojeného podmíněného rizika; chyby jsou testy nové tabulky `content_release_item`.

Stav po 0.5 viz 2.2.3. Z 0.4 zbývá: výjimka se netýká šedé s upozorněním na jiný druh; databázi lze přímo upravit (včetně `INSERT OR REPLACE` a odstranění triggerů); ostatní nálezy T003 trvají.


### 2.2.3 Změny 0.5 (T006): šedá nesmí potlačit platné varování

| Případ (syntetický) | 0.4 | 0.5 |
|---|---|---|
| červené nebo oranžové v1 + schválená šedá v2 | varování zmizelo, `v_needs_attention` mlčel | v1 zůstává; `grey_does_not_replace_valid_warning` |
| více šedých po sobě nebo šedá po novějším varování | šedá vyhrála | platí nejnovější varování |
| v1 stažené, zamítnuté, vrácené nebo propadlé + šedá v2 | šedá v2 | šedá v2 (v1 se neobnovuje, zelená se nevrací) |
| v2 skutečně vydaná (`content_release_item`) + šedá v3 | – | vydané v2 zůstává; dřívější v1 se neoživuje |
| schválená šedá se zapsanou ověřenou `serious_harm` (bez dřívějšího varování) | exportovala se jako šedá | nic; `grey_conflicts_with_verified_serious_harm` |
| totéž pro jiný druh, formu, cestu, neověřené, `conditional_risk` nebo `inconclusive` | šedá | šedá zůstává dostupná |
| šedá, která neprošla výběrem | – | nelze zapsat do `content_release_item` |

**Rozhodnutí.** Dvojice druh/forma má stále nejvýše jeden výstup. Šedá verze nenahradí varování, které je způsobilé a nebylo vydáním nahrazeno; k nahrazení je potřeba zaznamenané stažení, zamítnutí, vrácení nebo vypršení původní verze existujícím stavovým modelem (`workflow_state`, `review`, `review_due`), případně skutečné vydání jiného varování. Nové pravomoci se nezavádějí: řádek ve `v_needs_attention` je jen požadavek na dohledatelné odborné rozhodnutí. Červené v1 s vlastní ověřenou `serious_harm` téže dvojice blokuje šedou v2 dvakrát (výběr i újma). Šedá s ověřenou `serious_harm` nezíská automaticky žádný verdikt.

**Chyba nalezená při psaní testů:** šedá s připojenou podporou obcházela druhou větev podmínky způsobilosti; větev se nyní na `unknown` nevztahuje.

**Ověření 2026-12-11** (smyšlená data, Python 3.13, SQLite 3.53): všech 55 testů prošlo. Proti schématu 0.4 (5ef8689) skončila stejná sada 11 selháními, všechna v nových scénářích T006; ochrany 0.4 zůstaly beze změny. Android ani starší verze SQLite ověřeny nebyly.

**Neuzavřeno:** atomický zápis vydání do `content_release_item` není implementován (požadavek trvá; bez něj se nahrazené varování může vrátit); zelená v2 může v 0.5 stále nahradit varování (řeší 2.2.4); šedá s ověřeným `conditional_risk` se neblokuje (zadání se týká jen závažné újmy); šedé s upozorněním na jiný druh se nové pravidlo netýká; přímý zápis do databáze (včetně `INSERT OR REPLACE` a odstranění triggerů) nic nechrání; ostatní nálezy T003. Nic není veterinárně schváleno ani připraveno k produkčnímu exportu.


### 2.2.4 Změny 0.6 (T007): zelená nahradí platné varování jen s doloženým přehodnocením

| Případ (syntetický) | 0.5 | 0.6 |
|---|---|---|
| červené nebo oranžové v1 + technicky schválená zelená v2 bez vazby | zelená nahradila varování, bez upozornění | v1 zůstává; `green_without_valid_reassessment_keeps_warning` |
| vazba s chybným schválením, nepřipojeným nebo cizím podkladem, prázdným zdůvodněním, jiným druhem či opačným pořadím verzí | – | `INSERT` selže (trigger) |
| vazba a později nová zelená revize v3 | – | v3 bez vlastní vazby varování nenahradí |
| vazba a později `return`, `reject`, vypršení, stažení zelené, ztráta ověření podkladu, budoucí datum odkazovaného schválení | – | v1 zůstává, nikdy zelená |
| platná vazba | – | právě jeden záznam: zelená v2 |
| více platných varování, vazba jen na část | – | zelená neprojde; platí nejnovější varování |
| platná vazba + ověřená `serious_harm` nebo `conditional_risk` stejné dvojice, jediný zdroj, otevřená mezera, rozpor, chybějící anglický text | zelená neprošla (blokace způsobilosti) | zelená dál neprojde, vazba blokaci nepřebije |
| zelená, která neprošla výběrem | nešla zapsat do `content_release_item` | totéž |

**Struktura `warning_reassessment`.** Jedna vazba odkazuje na přesnou verzi varování, přesnou zelenou revizi, konkrétní veterinární schválení této revize (`review_id`), konkrétní podklad (`basis_claim_id`; od 0.7 musí splnit podmínky přímé podpory, viz 2.2.5) a stručné zdůvodnění. Vazba je neměnná. Při vložení kontroluje strukturu trigger; **platnost** se posuzuje při každém výběru v `v_valid_reassessment` (varování stále platné, zelená způsobilá, odkazované schválení platné, podklad dosud ověřený). Zelená nahradí varování jen tehdy, když **každé** starší platné varování téže dvojice má platnou vazbu na tuto konkrétní zelenou revizi (`v_cleared_green`). Varování nahrazené skutečným vydáním, stažené, zamítnuté či propadlé vazbu nepotřebuje, ale nikdy se neobnovuje. Šedá varování dál nenahradí (2.2.3).

**Co vazba není.** Není to nové oprávnění ani verdikt a nenahrazuje odborné schválení: veterinární schválení musí existovat a platit samostatně. Počítač **nedokáže ověřit**, že podklad a zdůvodnění skutečně řeší původní důvod varování; to musí posoudit veterinární recenzent a kontrolor. Vazba proto jen zabrání tichému přepisu a vytvoří dohledatelný záznam. Všechny blokace (újma, riziko, zdroje, vrácení, zamítnutí, překlad, mezery, rozpory) zůstávají silnější než vazba.

**Transakční požadavek (otevřená podmínka, neimplementováno).** Exportér musí v jedné transakci: přečíst `v_publishable`, vložit `content_release` a všechny `content_release_item` a transakci potvrdit; při jakékoli chybě se vrací vše. Syntetická zkouška ověřila pouze to, že SQLite při `ROLLBACK` nenechá ani hlavičku vydání, ani položky. Neprokazuje to správnost exportéru, kterého zatím není.

**Ověření 2026-12-11** (smyšlená data, Python 3.13, SQLite 3.53): všech 66 testů prošlo. Tatáž sada proti schématu 0.5 (7f9d34b) skončila 4 selháními v chování (zelená bez vazby nahradí varování; zelená bez vazby jde zapsat do historie vydání; průchod kombinací tří verzí) a 36 chybami, které vznikají hlavně chybějící tabulkou `warning_reassessment`. Ochrany 0.5 beze změny. Android ani starší verze SQLite ověřeny nebyly.

**Neuzavřeno:** atomický exportér a transakční zápis; správnost obsahu zdůvodnění a podkladu ověřuje jen člověk; šedá s ověřeným `conditional_risk` se neblokuje; šedé s upozorněním na jiný druh se pravidlo netýká; přímý zápis do databáze (`INSERT OR REPLACE`, odstranění triggerů) nic nechrání; ostatní nálezy T003. Nic není veterinárně schváleno ani připraveno k produkčnímu exportu.


### 2.2.5 Změny 0.7 (T008): plnohodnotný podklad přehodnocení

V 0.6 stačilo, aby podklad přehodnocení byl ověřený, připojený jako podpora a shodný v druhu a formě. Mohl tak být jen abstrakt, útržek, nedostupný text nebo zdroj typu `other`, zatímco dva jiné dobré zdroje držely zelenou technicky způsobilou (Dotovy doplňkové scénáře u T007).

| Případ (syntetický) | 0.6 | 0.7 |
|---|---|---|
| podklad jen abstrakt, útržek nebo nedostupný text; zdroj typu `other` | vazba vložena a zelená nahradila varování | vložení selže; varování zůstává a je ve `v_needs_attention` |
| totéž vloženo mimo trigger (zkouška s odstraněným triggerem) | zelená nahradila varování | vazba se ignoruje; varování zůstává |
| podklad byl způsobilý a později se změnil na abstrakt, nedostupný, zdroj `other` | zelená dál nahrazovala | před vydáním: varování zůstává; po vydání: viz 2.2.6 |
| neověřený podklad, jiný druh či forma, pouze kontext, odpojený | blokováno | blokováno (kontrolní případy) |
| způsobilý podklad | platná vazba | platná vazba (pozitivní kontrola) |

**Pravidlo.** Trigger při založení i pohled `v_valid_reassessment` při každém výběru používají přímo `v_direct_support` (do pohledu přibyl sloupec `claim_id`), tedy tytéž podmínky jako přímá podpora verdiktu: plný text, ověření, zdroj jiný než `other`, přesná shoda druhu a formy či cesty a připojení jako `supports` k dané revizi. Kontroluje se konkrétní podklad vazby; dva jiné dobré zdroje závadu nenahradí.

**Hranice (v 0.8 uzavřena, viz 2.2.6).** V 0.7 po zapsaném vydání už původní varování nebylo platné, a pozdější ztráta způsobilosti podkladu proto vydanou zelenou z výběru nestáhla. **Technická způsobilost podkladu sama neprokazuje, že skutečně řeší důvod původního varování.** To posuzuje veterinární recenzent; počítač to ověřit nedokáže.

**Ověření 2026-12-11** (smyšlená data, Python 3.13, SQLite 3.53): všech 71 testů prošlo. Proti schématu 0.6 (cdd2040) skončila stejná sada 16 selháními, všechna ve třech nových testech T008. Kontroly pro neověřený podklad, jiný druh či formu, kontext a odpojení v 0.6 už fungovaly. Android ani starší verze SQLite ověřeny nebyly.

**Neuzavřeno:** atomický exportér a transakční zápis; správnost zdůvodnění a obsahu podkladu ověřuje jen člověk; pozdější ztráta podkladu po vydání (viz hranice); šedá s ověřeným `conditional_risk` se neblokuje; šedé s upozorněním na jiný druh se pravidlo netýká; přímý zápis do databáze nic nechrání; ostatní nálezy T003. Nic není veterinárně schváleno ani připraveno k produkčnímu exportu.


### 2.2.6 Změny 0.8 (T009): po ztrátě podkladu se zelená znovu nevydá

V 0.7 zelená, která po explicitním přehodnocení nahradila varování a byla vydána, zůstala ve výběru i po ztrátě způsobilosti konkrétního podkladu, protože původní varování už bylo historicky nahrazené a pravidlo nemělo co kontrolovat.

| Případ (syntetický) | 0.7 | 0.8 |
|---|---|---|
| vydaná zelená; podklad později abstrakt, nedostupný, zdroj `other`, neověřený, jiný druh či forma, jen kontext, odpojený (u červeného i oranžového původního varování; dva jiné zdroje stále splňují obecná pravidla) | zelená zůstala ve výběru | nic ve výběru; `released_green_basis_claim_lost`; staré varování se neoživí |
| odkazované veterinární schválení později neplatí, jiné platné schválení zelenou drží | zelená zůstala | nic; `released_green_review_invalid` |
| vydaná zelená později vrácena či zamítnuta | nic | nic; navíc `released_green_no_longer_eligible` |
| pokus zapsat tutéž zelenou do nového vydání | – | `INSERT` selže (není publikovatelná); historie beze změny |
| nové řádně schválené varování po ztrátě podkladu | – | zpracuje se podle stávajících pravidel, jediný záznam |
| více přehodnocených varování | – | ztráta kteréhokoli z podkladů zelenou zastaví |
| nezávislý záznam jiného druhu | – | beze změny |
| zelená vydaná bez nahrazeného varování | – | žádný záznam o přehodnocení; pravidla beze změny |

**Mechanismus.** Tabulka `content_release_basis` si při zápisu položky vydání (trigger `release_item_record_basis`, dokud je varování ještě platné) uloží použitá přehodnocení; záznam nelze měnit ani mazat. Pohled `v_reassessment_basis` posuzuje zelenou, odkazované schválení a konkrétní podklad bez požadavku, aby varování bylo stále platné; `v_valid_reassessment` k tomu přidává dosud platné varování. `v_publishable` nevrátí vydanou zelenou, jejíž zaznamenané přehodnocení už neplatí. Dva další vhodné zdroje důvod zrušení varování nenahradí. Stará vydání a historie se nepřepisují.

**Lidská revize a opravné vydání.** Databáze po ztrátě podkladu jen přestane zelenou nabízet a vypíše důvod ve `v_needs_attention`. **Nemůže změnit data, která už má někdo stažená offline.** Člověk musí případ posoudit (obnovit podklad, vydat nové varování, nebo zelenou stáhnout) a vydat opravený obsah; zařízení se dozví až s aktualizací. Do té doby může starší stažený obsah obsahovat zelenou, která už neplatí. Řešení patří do ověřeného stahování a aktualizace offline obsahu (viz podmínky níže).

**Ověření 2026-12-11** (smyšlená data, Python 3.13, SQLite 3.53): všech 79 testů prošlo. Proti schématu 0.7 (bd6f771) skončila stejná sada 20 selháními v chování a 6 chybami (chybí tabulka `content_release_basis`). Android ani starší verze SQLite ověřeny nebyly.

**Zbývající podmínky**

| Podmínka | (a) neveřejný pilot, bez produkčních verdiktů | (b) cokoli, na co se mají spoléhat chovatelé |
|---|---|---|
| ověření datového modelu, zdrojů a práce recenzenta na malém počtu syntetických či zkušebních záznamů | ano, účel pilotu | předpoklad, nikoli důkaz |
| odborné veterinární schválení konkrétních verdiktů a zdůvodnění přehodnocení | ne (verdikty se nepublikují) | **povinné**, bez něj žádné doporučení |
| skutečný transakční export (čtení `v_publishable`, zápis vydání a položek v jedné transakci, rollback při chybě) | ne | **povinné**, dosud neexistuje |
| ověřené stahování a aktualizace offline obsahu včetně stažení/opravy už vydaného | ne | **povinné**, dosud neověřeno |
| ochrana databáze proti přímému zápisu (`INSERT OR REPLACE`, odstranění triggerů) | stačí organizační kontrola | **povinné** |
| ostatní nálezy T003 (`docs/CLAUDE_REVIEW_002.md` na větvi `claude-task-002`, commit 7f921fa) | zůstávají evidovány, nejsou zde opakovány | musí být uzavřeny nebo vědomě přijaty |

**Neuzavřeno:** vše z posledního sloupce tabulky; správnost obsahu zdůvodnění a podkladu posuzuje jen člověk (technická způsobilost podkladu sama neprokazuje, že řeší důvod původního varování); šedá s ověřeným `conditional_risk` se neblokuje; šedé s upozorněním na jiný druh se pravidlo netýká. Nic není veterinárně schváleno ani připraveno k produkčnímu exportu.


### 2.2.7 Změny 0.9 (T012): „bez verdiktu“ není schválitelná šedá

Nález T003 U1: výchozí `unknown`/`not_researched` šlo schválit, a tím se z konceptu mohl stát vydatelný šedý záznam „neposouzeno“. Pokus na schématu 0.8 to potvrdil: schválený placeholder prošel `v_publishable` i zápisem do `content_release_item`.

**Mapování (interní reprezentace zůstává):**

| Pojem | Reprezentace | Smí vzniknout | Export |
|---|---|---|---|
| bez verdiktu (koncept, příprava podkladů) | `unknown` + `not_researched` (výchozí), stav `draft` nebo `source_checked` | automaticky, výchozí hodnotou | nikdy |
| výslovně posouzená šedá | `unknown` + `insufficient` nebo `conflicting`, schválená veterinární revizí | jen rozhodnutím recenzenta | ano, při splnění dosavadních podmínek |
| zelená, oranžová, červená | `safe_conditional`, `caution`, `unsafe` | jen po recenzi | ano, při splnění dosavadních podmínek |

**Změna.** (1) `CHECK` v `assessment` odmítne stav `vet_approved` pro `unknown`/`not_researched` při vložení i úpravě. (2) Trigger `review_no_approval_of_placeholder` odmítne veterinární `approve` u takového záznamu; `return`, `reject` a kontrola zdroje (`source_check`) zůstávají možné. (3) `v_eligible` pro šedou vyžaduje `insufficient` nebo `conflicting`. Placeholder tedy není způsobilý ani publikovatelný ani zapsatelný do nového vydání, i kdyby se v pracovních datech našel dříve schválený záznam (tuto situaci testy simulují obejitím kontrol). (4) `v_needs_attention` hlásí `placeholder_marked_approved` (schválený placeholder v datech) a `released_placeholder_needs_review` (placeholder již zapsaný ve vydání). Šedá se nikdy neodvozuje z výchozího stavu, z absence zdrojů ani z poznámky; stávající ochrany červené a oranžové, rizika, újmy, přehodnocení a historie se nemění. Rozpracovaný placeholder nepotlačí platné varování ani neodkryje starou zelenou.

**Hranice.** Historické záznamy vydání se nepřepisují. Kontrola platí pro **další** výběr a vydání; kopie, které už jsou stažené offline a obsahují placeholder jako šedou, zůstávají beze změny, dokud lidská revize nevydá opravený obsah. Pokud byl placeholder už zapsán do vydání, platí podle 0.4 i dále, že dříve nahrazené varování se samo neoživí; případ je jen označen ve `v_needs_attention` k lidskému rozhodnutí. Změna `CHECK` se týká nově vytvářených databází; existující databáze vyžaduje samostatnou migraci, která zde není popsána ani provedena.

**Pilotní šablona.** Pojmy z `docs/PILOT_PROTOCOL.md` (pole „neurčeno“) a z `docs/PILOT_DRY_RUN.md` (osa „bez_verdiktu“) odpovídají řádku „bez verdiktu“ v tabulce výše. Jejich sjednocení v šabloně je samostatný budoucí krok; tyto dokumenty se zde nemění.

**Ověření 2026-12-12** (smyšlená data, Python 3.13, SQLite 3.53): všech 87 testů prošlo. Na schématu 0.8 (285c7e9) jsem navíc spustil krátký pokus: schválený placeholder byl publikovatelný a zapsal se do vydání; stejná sada testů tam končí 1 selháním a 4 chybami (část chyb vzniká proto, že testy odstraňují trigger, který v 0.8 neexistuje). Android ani starší verze SQLite ověřeny nebyly.

**Co stále chybí:** odborné schválení, atomický export, ověřená offline aktualizace a stažení, migrace existujících databází, ochrana proti přímému zápisu a ostatní nálezy T003. Nic není veterinárně schváleno ani připraveno k produkčnímu exportu.

### 2.3 Chování aplikace

| Situace | Zobrazení |
|---|---|
| Hodnocení neexistuje v exportu | šedá – „Neposouzeno“ (jde o nepřítomný záznam v aplikaci; interní koncept „bez verdiktu“ se nikdy neexportuje, viz 2.2.7) |
| `unknown` / `insufficient` | šedá – „Nedostatek důkazů“ |
| `unknown` / `conflicting` | šedá – „Zdroje se rozcházejí“ |
| `cross_species_warning = 1` | šedá + zřetelné varování, že riziko je popsáno u jiného druhu |
| Nejednoznačný alias | nejdřív výběr konkrétního taxonu, žádný automatický verdikt |

Barvu vždy doprovází text a ikona.

## 3. Metodika hodnocení

### 3.1 Verdikty a minimální podmínky (návrh k veterinárnímu schválení)

| Verdikt | Barva | Minimální podmínky |
|---|---|---|
| `safe_conditional` | zelená | pozitivní doklad vhodnosti pro **tento druh**; aspoň 2 nezávislé důkazní skupiny z nejméně 2 přečtených zdrojů přímo pro tento druh, formu a cestu expozice; žádný věrohodný protichůdný důkaz; uvedené podmínky |
| `caution` | oranžová | doložené riziko závislé na množství, části, úpravě, věku nebo zdraví, nebo doložené mechanické či výživové omezení pro tento druh |
| `unsafe` | červená | aspoň 1 věrohodný, přečtený a druhově specifický zdroj dokládající závažné riziko |
| `unknown` | šedá | vše ostatní |

Asymetrie je záměrná: na „bezpečné“ je potřeba víc důkazů než na „nebezpečné“.

„Nezávislé“ znamená, že jeden zdroj nepřebírá údaj od druhého. Dva weby citující tutéž studii jsou jeden důkaz.

### 3.2 Rozhodovací postup (v tomto pořadí)

1. Je položka jednoznačně určena (taxon, část, úprava)? Pokud ne, nehodnotit.
2. Existuje druhově specifický důkaz závažné újmy? → `unsafe`.
3. Existuje druhově specifický důkaz podmíněného rizika? → `caution`.
4. Rozcházejí se věrohodné zdroje? Pokud jejich rozpor nelze odborně vyřešit, ponechat `unknown` / `conflicting`. Kroky 2 a 3 jsou návrhy k revizi; závažné varování se nezamlčí a rozpor se neřeší hlasováním směrem k zelené.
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
