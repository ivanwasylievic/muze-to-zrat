# T003 – kontrola revize 0.2

| | |
|---|---|
| Datum | 2026-12-11 |
| Vstup | `claude-task-001` @ `0a9415d562b820025a77215016208abcfae73f4b` |
| `docs/DATA_METHODOLOGY.md` | blob `ea715c62480955587e6ffd3f2ea8e7ffc8bacc42` |
| `tests/test_data_methodology.py` | blob `ec8407cf456d3dc9cbf64cc3f6eb32bfa9052415` |
| Prostředí | Python 3.13.18, SQLite 3.53.1 |
| Stav | technická kontrola, **nikoli veterinární schválení** |

**Omezení nezávislosti:** verzi 0.1 jsem psal já (Claude), takže tato kontrola není plně nezávislá. Neověřoval jsem znovu odborné zdroje ani licence z kap. 4.

## Shrnutí

- Stávající testy: **provedeno, 20/20 prošlo.** Nálezy níže se jimi nezachytí.
- Revize 0.2 správně blokuje: NULL v primárním klíči, abstrakt a neověřené tvrzení jako podporu, jiný `matched_species_id` / `matched_form_id`, novější datované zamítnutí, propadlou platnost, zelenou s jednou důkazní skupinou nebo bez podmínek.
- **Revize 0.2 zatím nestačí jako brána exportu.** Nejzávažnější: zelená projde i přes zapsanou újmu u téhož druhu (E3), dva zdroje se stejnou URL platí za nezávislé (I2) a zamítnutí zapsané s dřívějším datem se ignoruje (V1).

## Provedené pokusy proti revizi 0.2

Skript je v příloze, data jsou smyšlená. Každý pokus začíná v prázdné databázi se schválenou verzí 1 (pokud pokus neříká jinak). **EXPORT** = záznam vrátil `v_publishable`.

### Shoda druhu a formy (priorita: vysoká)

| ID | Vstup | Výsledek | Návrh opravy (neotestováno) |
|---|---|---|---|
| E3 | zelená; ověřená újma téhož druhu a formy je v `claim`, ale není připojená | EXPORT | protidůkazy hledat v celé tabulce `claim`, ne jen mezi připojenými |
| E5 | zelená pro část `leaf`; újma zapsaná pro `whole` téže položky | EXPORT | `whole` / neurčená část blokuje zelenou všech částí a naopak |
| E4 | zelená; újma u jiného druhu připojená jako `context` | EXPORT | podle kap. 3.2 bodu 5 rozhodnout, zda blokuje; dnes ji nelze ani zobrazit jako varování (`CHECK` povoluje varování jen u `unknown`) |
| E6 | zelená s řádkem v `assessment_hazard` (`mechanical`) | EXPORT | zelenou s rizikem zakázat; podle kap. 3.1 jde o `caution` |
| E7 | `caution` s připojeným `contradicts` o závažné újmě | EXPORT | `caution` nepustit, pokud existuje závažná újma téhož druhu |
| E2 | zelenou podporují tvrzení, jejichž text popisuje újmu | EXPORT | přidat `claim.finding` (`serious_harm`, `conditional_risk`, `suitable`, …) a vyžadovat shodu s verdiktem |
| E1 | `species_tested='s2'`, `matched_species_id='s1'` | EXPORT | tvrzení vést po jednom druhu s `species_id`; volný text jen jako popis |

### Nezávislost zdrojů (vysoká)

| ID | Vstup | Výsledek | Návrh opravy (neotestováno) |
|---|---|---|---|
| I1 | zelená; skupiny `g1` a `G1` | EXPORT | skupiny jako samostatná tabulka s cizím klíčem, ne volný text |
| I2 | zelená; dva řádky `source` se stejnou URL | EXPORT | `UNIQUE` na normalizované URL a DOI |
| I3 | zelená; oba zdroje typu `other` | EXPORT | `other` nepočítat jako podporu (kap. 4.1: blogy a AI nejsou důkaz) |

Pozorování ke stávajícím testům (z přečtení kódu): pomocná funkce `support` vkládá všechny zdroje jako `other` se stejnou URL. Test zelené se dvěma zdroji tak dnes potvrzuje chování z I2 a I3 jako správné a po opravě bude potřeba upravit fixtury.

### Rozhodnutí veterináře (vysoká: V1, V2; jinak střední)

| ID | Vstup | Výsledek | Poznámka a návrh |
|---|---|---|---|
| V1 | schválení dnes, potom zapsané `reject` s datem včerejška | EXPORT | pořadí určuje ručně zadané datum; zamítnutí dané verze má být trvalé |
| V2 | totéž s `return` | EXPORT | dtto |
| V5 | schválení −2 dny, zamítnutí −1, nové schválení dnes, táž verze | EXPORT | odpovídá textu 0.2; doporučuji po zamítnutí vyžadovat novou verzi |
| V6 | po schválení `source_check` s `reject` | EXPORT | jakékoli pozdější zamítnutí má blokovat |
| V7 | veterinární schválení bez `source_check` | EXPORT | vyžadovat obě rozhodnutí (kap. 5.2, bod 8) |
| V8 | `reviewer='Claude'`, `verified_by='ChatGPT'` | EXPORT | tabulka osob (člověk / AI, kvalifikace); autor neschvaluje sám sebe |
| V3 | po zamítnutí `INSERT OR REPLACE` téhož `review_id` s `approve` | EXPORT | triggery proti `REPLACE`, `UPDATE`, `DELETE` |
| V4 | smazání zamítajícího řádku | EXPORT | dtto |

V3 a V4 spadají pod omezení, které 0.2 sama přiznává (přímé zápisy do SQLite neměnnost nevynucují). Triggery by ho z velké části odstranily, aniž by nahradily řízení přístupu k souboru.

### Platnost revizí (střední; R1 vysoká)

| ID | Vstup | Výsledek | Návrh opravy (neotestováno) |
|---|---|---|---|
| R1 | schválená červená, potom rozpracovaná verze 2 | **zablokováno** | jde o záměr 0.2, ale rutinní revize tím z exportu odstraní červené varování a aplikace ukáže „Neposouzeno“. Návrh: koncept skryje jen zelenou, varování zůstane do schválení náhrady nebo zamítnutí |
| R2 | po schválení přepsaný text vysvětlení | EXPORT | trigger: po první kontrole je obsah verze neměnný |
| R3 | po schválení změněný název a URL zdroje | EXPORT | totéž pro citované zdroje a tvrzení |
| R4 | `review_due` za deset let | EXPORT | omezit na 24 měsíců od schválení (kap. 5.2, bod 10) |

Dále bez pokusu, ze čtení schématu:
- `source` nemá stav „stažený / nahrazený“, ačkoli ho kap. 5.2 bod 4 požaduje kontrolovat.
- `content_release` neuchovává seznam exportovaných verzí, jen text 0.2 to ukládá exportéru. Chybí tabulka vazeb na verze.
- Platnost se kontroluje při exportu. V offline aplikaci záznam po `review_due` nezmizí; doporučuji datum exportovat a propadlou zelenou v aplikaci skrýt.

### Neznámé a nejednoznačné položky (U2 a U3 vysoká, ostatní střední)

| ID | Vstup | Výsledek | Návrh opravy (neotestováno) |
|---|---|---|---|
| U2 | `unknown/insufficient`, přitom ověřená újma téhož druhu a formy | EXPORT | takové schválení odmítnout |
| U3 | `unknown`, újma u jiného druhu, příznak varování nevyplněn | EXPORT, příznak 0 | `cross_species_warning` odvozovat z tvrzení, ne zadávat ručně |
| U4 | příznak 1 bez jakéhokoli tvrzení | EXPORT | dtto (stávající test toto chování očekává) |
| U1 | `unknown/not_researched` se schválením | EXPORT | neposouzené neexportovat |
| A1 | stejný alias u dvou položek, `ambiguous` neuvedeno | přijato, příznaky 0 a 0 | nejednoznačnost počítat z dat; výchozí hodnota 1 |
| A2 | dvě položky se stejným `scientific_name` | přijato | `UNIQUE`; jinak újma u duplikátu neovlivní druhou položku |
| A3 | formy `leaf` a `Leaf ` | přijato | řízené kódy částí a úprav |
| A4 | prázdné názvy druhu, rostliny a zdroje | přijato | `CHECK(trim(...) <> '')` |

## Navržené testy (neprovedeny jako testy sady)

Po opravě převést pokusy do `tests/test_data_methodology.py` s opačným očekáváním:

1. E1–E7: export zablokován nebo zápis odmítnut.
2. I1–I3: zelená neprojde; kontrolní test se dvěma různými recenzovanými zdroji projde.
3. V1–V8: po zamítnutí neprojde nic ani po `REPLACE` nebo `DELETE`.
4. R1: červená a oranžová zůstane, zelená zmizí; R2–R4 odmítnuty.
5. U1–U4, A1–A4: odmítnuto nebo správně odvozeno.
6. Navíc: řetězené přebírání (C cituje B, B cituje A) se nepočítá jako dvě nezávislé skupiny; stažený zdroj zablokuje export.

## Porovnání se staršími nezapsanými návrhy

| Starší nález (zjištěn na 0.1) | Stav v 0.2 |
|---|---|
| NULL jako primární klíč; selhání výchozího vložení; prázdné vysvětlení | vyřešeno |
| zelená s jedním zdrojem a bez podmínek | vyřešeno, obchvat přes I1–I3 |
| novější zamítnutí neblokuje export | vyřešeno pro novější datum; trvá V1–V5 |
| nevynucená shoda druhu a formy | částečně; trvá E1–E5 |
| úpravy po schválení | trvá (R2, R3), v 0.2 přiznáno |

Během druhé revize v tomto chatu vznikl i alternativní prototyp schématu s triggery a vlastními testy. Do repozitáře uložen nebyl a **netestoval revizi 0.2**, proto jeho výsledky zde neuvádím. Návrhy oprav výše jsou na 0.2 neotestované.

## Otázky pro koordinátora a veterináře

1. Má újma u jiného druhu blokovat zelenou? Opatrná volba je ano, ale vyřadí i položky, kde se druhy skutečně liší.
2. Smí rozpracovaná revize skrýt existující červené varování (R1)?
3. Smí někdo přehlasovat chybné tvrzení o újmě? Doporučuji jen doložené stažení veterinářem.

## Příloha: skript pokusů

Spuštění: `python3 -I probe002.py docs/DATA_METHODOLOGY.md`

```python
import re, sqlite3, sys
SQL = re.search(r"```sql\n(.*?)\n```", open(sys.argv[1], encoding="utf-8").read(), re.S).group(1)

def new():
    db = sqlite3.connect(":memory:"); db.executescript(SQL); q = db.execute
    q("INSERT INTO species VALUES('s1','Syn one','a','a'),('s2','Syn two','b','b')")
    q("INSERT INTO item(item_id,item_type,name_cs,name_en) VALUES('i','food','x','x'),('j','food','y','y')")
    q("INSERT INTO item_form VALUES('f','i','leaf','raw','oral'),('w','i','whole','raw','oral')")
    return q
def day(q, n): return q("SELECT date('now',?)", (f"{n} day",)).fetchone()[0]
def src(q, s, typ="peer_reviewed", url=None):
    q("INSERT OR IGNORE INTO source(source_id,source_type,title,url) VALUES(?,?,'t',?)", (s, typ, url or "https://example.invalid/" + s))
def claim(q, c, s="s_1", sp="s1", form="f", group="g1", text="harm", rel="supports", link=True, typ="peer_reviewed", url=None, who="Human"):
    src(q, s, typ, url)
    q("INSERT INTO claim VALUES(?,?,?,'rec',?,?,?,?,'loc','experimental','full_text',?,?)", (c, s, sp, sp, form, group, text, day(q, 0), who))
    if link: q("INSERT INTO assessment_claim VALUES('a',?,?)", (c, rel))
def assess(q, verdict="unsafe", reason=None, due=30, vet=True, who="Human vet", when=0):
    if verdict == "unknown": reason = reason or "insufficient"
    q("INSERT INTO assessment(assessment_id,species_id,form_id,verdict,unknown_reason,workflow_state,review_due) VALUES('a','s1','f',?,?,'vet_approved',?)", (verdict, reason, day(q, due)))
    q("INSERT INTO assessment_text VALUES('a','cs','t','p'),('a','en','t','p')")
    if vet: review(q, "r1", when=when, who=who)
def review(q, rid, dec="approve", when=0, role="veterinary", who="Human vet", verb="INSERT"):
    q(f"{verb} INTO review VALUES(?,'a',?,?,'qual',?,?,NULL)", (rid, role, who, dec, day(q, when)))
def green(q, **kw):
    assess(q, "safe_conditional"); claim(q, "c1", "s_1", group="g1", text="ok", **kw); claim(q, "c2", "s_2", group="g2", text="ok", **kw)
def red(q): assess(q); claim(q, "c1")
def out(q): return "EXPORT" if q("SELECT COUNT(*) FROM v_publishable").fetchone()[0] else "blocked"
def run(pid, label, fn):
    q = new()
    try: res = fn(q) or out(q)
    except sqlite3.Error as e: res = "refused: " + str(e)
    print(f"{pid:4}{res:10} {label}")

def p(pid, label):
    return lambda fn: run(pid, label, fn)

# evidence match
@p("E1","green; claims' species_tested=s2 but matched_species_id=s1")
def _(q):
    green(q); q("UPDATE claim SET species_tested='s2', item_tested='other thing'")
@p("E2","green supported by claims whose summary says harm")
def _(q): assess(q,"safe_conditional"); claim(q,"c1","s_1",group="g1"); claim(q,"c2","s_2",group="g2")
@p("E3","green; verified same-species harm claim exists but is not linked")
def _(q): green(q); claim(q,"c3","s_3",link=False)
@p("E4","green; other-species harm claim linked as context")
def _(q): green(q); claim(q,"c3","s_3",sp="s2",rel="context")
@p("E5","green on part 'leaf'; linked contradiction absent, harm recorded for 'whole'")
def _(q): green(q); claim(q,"c3","s_3",form="w",link=False)
@p("E6","green with a mechanical hazard row")
def _(q): green(q); q("INSERT INTO assessment_hazard VALUES('a','mechanical','any',NULL)")
@p("E7","caution with linked same-species 'contradicts' claim (serious harm)")
def _(q): assess(q,"caution"); claim(q,"c1"); claim(q,"c2","s_2",rel="contradicts",text="serious harm")
# independence
@p("I1","green; evidence_group 'g1' and 'G1'")
def _(q): assess(q,"safe_conditional"); claim(q,"c1","s_1",group="g1"); claim(q,"c2","s_2",group="G1")
@p("I2","green; two source rows with the same URL")
def _(q): assess(q,"safe_conditional"); claim(q,"c1","s_1",url="https://example.invalid/x"); claim(q,"c2","s_2",group="g2",url="https://example.invalid/x")
@p("I3","green; both sources of type 'other'")
def _(q): green(q, typ="other")
# veterinary decision
@p("V1","approve today, then reject entered with yesterday's date")
def _(q): red(q); review(q,"r2","reject",-1)
@p("V2","same, 'return' dated yesterday")
def _(q): red(q); review(q,"r2","return",-1)
@p("V3","reject, then INSERT OR REPLACE same review_id with approve")
def _(q): red(q); review(q,"r2","reject"); review(q,"r2",verb="INSERT OR REPLACE")
@p("V4","reject, then DELETE the rejecting row")
def _(q): red(q); review(q,"r2","reject"); q("DELETE FROM review WHERE review_id='r2'")
@p("V5","approve -2d, reject -1d, approve today, same version")
def _(q): assess(q,when=-2); claim(q,"c1"); review(q,"r2","reject",-1); review(q,"r3")
@p("V6","later source_check reject after vet approval")
def _(q): red(q); review(q,"r2","reject",role="source_check",who="checker")
@p("V7","vet approval with no source_check at all")
def _(q): red(q)
@p("V8","reviewer='Claude', verified_by='ChatGPT'")
def _(q): assess(q,who="Claude"); claim(q,"c1",who="ChatGPT")
# versions
@p("R1","red approved, then newer draft v2 (warning leaves export)")
def _(q): red(q); q("INSERT INTO assessment(assessment_id,species_id,form_id,version) VALUES('b','s1','f',2)")
@p("R2","text rewritten after approval")
def _(q): red(q); q("UPDATE assessment_text SET explanation='changed'")
@p("R3","source title/url swapped after approval")
def _(q): red(q); q("UPDATE source SET title='other', url='https://example.invalid/z'")
@p("R4","review_due ten years ahead")
def _(q): assess(q,due=3650); claim(q,"c1")
# unknown / ambiguous
@p("U1","unknown/not_researched approved")
def _(q): assess(q,"unknown","not_researched")
@p("U2","unknown/insufficient despite verified same-species harm claim")
def _(q): assess(q,"unknown"); claim(q,"c1",link=False)
@p("U3","unknown, other-species harm exists, warning flag left 0")
def _(q): assess(q,"unknown"); claim(q,"c1",sp="s2",link=False); return "flag=%d" % q("SELECT cross_species_warning FROM v_publishable").fetchone()[0]
@p("U4","warning flag 1 with no claim at all")
def _(q): assess(q,"unknown"); q("UPDATE assessment SET cross_species_warning=1")
@p("A1","same alias on two items, ambiguous omitted")
def _(q): q("INSERT INTO item_alias(item_id,lang,alias) VALUES('i','cs','z'),('j','cs','z')"); return "flags=%s" % ",".join(str(r[0]) for r in q("SELECT ambiguous FROM item_alias"))
@p("A2","two items with the same scientific_name")
def _(q): q("UPDATE item SET scientific_name='Syn plant'"); return "accepted"
@p("A3","forms 'leaf' and 'Leaf ' of one item")
def _(q): q("INSERT INTO item_form VALUES('f9','i','Leaf ','raw','oral')"); return "accepted"
@p("A4","blank species name, blank plant scientific_name, blank source title")
def _(q):
    q("INSERT INTO species VALUES('s9',' ',' ',' ')"); q("INSERT INTO item VALUES('k','plant',' ',' ',' ',NULL)")
    q("INSERT INTO source(source_id,source_type,title,url) VALUES('z','other',' ',' ')"); return "accepted"
```
