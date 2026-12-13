# MŮŽE TO ŽRÁT? – protokol malého neveřejného pilotu

| | |
|---|---|
| Stav | **NÁVRH** – bez odborného schválení; pilot **neproběhl** |
| Verze | 0.2, 2026-12-12 (T013: sjednocené stavy, šablona, předání; verze 0.1 byla T010) |
| Autor | Claude (návrh pro T010 a T013) |
| Schvaluje | Ivan (projekt), veterinární recenzent (zatím neurčen) |
| Vychází z | `CLAUDE.md` (`main`), `docs/DATA_METHODOLOGY.md` ve verzi 0.9 (`claude-task-011` @ `fce2373`) |

Tento dokument je **plán**. Neobsahuje žádný verdikt, žádný údaj o krmení ani neveřejný podklad a nikomu nic neslibuje. Je určen k tomu, aby se rychle zjistilo, co je třeba připravit pro odbornou práci. Vyplněné šablony a podklady do tohoto veřejného repozitáře nepatří (kap. 7).

## 1. Cíl a hranice

**Cíl pilotu:** ověřit na malém vzorku, zda se postup z metodiky dá provést v praxi: dohledat a ověřit zdroje, přesně přiřadit druh a formu, posoudit nezávislost důkazů, zaznamenat rozpory a mezery, předat věc recenzentovi a zaznamenat jeho rozhodnutí. Měří se **postup a datový model**, ne správnost doporučení.

**Mimo pilot:** publikace, export uživatelům, Android, placené služby, použití výstupu AI jako důkazu, jakékoli rozhodnutí o skutečné potravině bez kvalifikovaného recenzenta. Při nejistotě platí **bez verdiktu** (pole H zůstane prázdné), nikdy „bezpečné“. Šedá smí vzniknout jen výslovným posouzením recenzenta (kap. 4).

## 2. Rámec vzorku

**Rozsah:** 2 druhy (volitelně třetí jen pro několik forem) a 8–12 forem. Jedna dvojice druh/forma je jedno hodnocení, tedy zhruba 16–24 hodnocení (nejvýše asi 28 se třetím druhem). Počet je návrh, který má ověřit práce recenzenta; skutečná pracnost se v pilotu změří.

**Druhy.** Kandidáty jsou druhy uvedené v `CLAUDE.md` (pes, kočka, králík, morče, koza, kuře, andulka); rozsah není potvrzen. Pilot používá zástupná ID `SP-A`, `SP-B` a případně `SP-C`. Doporučená kritéria výběru (ne rozhodnutí): (1) dostupnost druhově specifických veterinárních referencí a toxikologických institucí, (2) alespoň jedna dvojice druhů, u níž se ověří, že se **nepřenáší** závěr z jednoho na druhý, (3) rozdílná fyziologie (např. masožravec / býložravec / pták), aby se ověřilo oddělení druhů. Výběr druhů schvaluje Ivan s recenzentem.

**Formy.** Pilot používá zástupná ID `PF-01` až `PF-12`. **Nevzniká nový seznam skutečných potravin.** Seznam 300 kandidátních položek je výzkumná fronta mimo tento úkol; v tomto repozitáři není importován a nebyl mnou ověřen. Skutečné položky ke slotům přiřadí koordinátor (kap. 8), a to z existujícího kandidátního katalogu.

Sloty se vybírají podle těchto os: jednoznačnost taxonu (jeden přesný taxon × více druhů pod společným názvem), část (celek × konkrétní část), úprava (syrové × tepelně upravené × sušené × zpracované), cesta expozice, očekávané zdrojové pokrytí a typ hraniční situace.

| Slot | Charakteristika, kterou má skutečná položka splnit | Co pilot ověřuje |
|---|---|---|
| `PF-01` | jasný jediný taxon, jedna část, jedna cesta, očekává se více zdrojů | základní tok „zdroj → tvrzení → kontrola → recenze“ |
| `PF-02` | táž položka jako `PF-01`, jiná část | oddělení částí (nepřenášet) |
| `PF-03` | táž položka jako `PF-01`, jiná úprava | oddělení úprav (nepřenášet) |
| `PF-04` | položka, u níž se očekává rozdíl mezi `SP-A` a `SP-B` | nepřenášení mezi druhy |
| `PF-05` | závislost na dávce nebo expozici | zaznamenání podmínek bez vymýšlení dávek |
| `PF-06` | složený nebo zpracovaný produkt s nejasným složením | nejasný taxon: očekává se spíše „bez verdiktu“ nebo výslovně posouzená šedá |
| `PF-07` | málo zdrojů, jen slabší typy | mezera v důkazech nesmí vést k „bezpečné“ |
| `PF-08` | zdroje se zdánlivě rozcházejí | zápis rozporu a rozhodnutí recenzenta |
| `PF-09` | riziko mechanické nebo nutriční, nikoli toxické | oddělení toxicity, nevhodnosti a mechanického rizika |
| `PF-10` | společný název označuje více taxonů | jednoznačnost taxonu, vědecký název |
| `PF-11` | volitelně: omezení podle věku nebo zdravotního stavu | zachycení omezení jen tam, kde to zdroje podporují |
| `PF-12` | volitelně: záměrně téměř bez zdrojového pokrytí | kontrola, že „neznámé“ nikdy neznamená „bezpečné“ |

Očekávaný výsledek se u slotů **nepředjímá**. Sloupec „co pilot ověřuje“ popisuje test postupu, ne očekávaný verdikt.

## 3. Průběh, role a stavy práce

| Krok | Kdo | Výstup |
|---|---|---|
| 1. Přiřazení skutečných položek ke slotům a druhům | koordinátor, schvaluje Ivan | tabulka přiřazení (neveřejná) |
| 2. Příprava podkladů: dohledání zdrojů, vyplnění polí A–E | připravující (člověk nebo AI, AI výstup není důkaz) | záznam ve stavu `koncept` |
| 3. Kontrola zdroje: existuje zdroj a říká, co je zapsáno | kontrolor zdroje, **jiná osoba než autor**, nejlépe člověk | pole F, stav `zdroje_zkontrolovány` |
| 4. Ověření připravenosti k předání (kap. 4, podmínky a–h) | koordinátor | stav `předáno_recenzentovi` |
| 5. Veterinární revize | kvalifikovaný veterinární recenzent | pole G a H vyplní **jen recenzent** |
| 6. Zápis, že rozhodnutí existuje | koordinátor | stav `rozhodnuto_recenzentem`, záznam neshod |
| 7. Vyhodnocení pilotu | koordinátor, recenzent | zpráva (kap. 6) |

**Stav práce** je procesní údaj. **Rozhodnutí recenzenta** (pole G) a **výsledek posouzení** (pole H) jsou jiné věci a stav práce je nenahrazuje. Třetí věc, neveřejná **pracovní poznámka** (pole J), není součástí záznamu.

| Stav práce | Význam | Nastavuje | Další krok a vlastník | Mapování v SQL (`DATA_METHODOLOGY.md` 0.9) |
|---|---|---|---|---|
| `koncept` | příprava A–E | připravující | doplnit a předat ke kontrole zdroje; připravující | `workflow_state='draft'`, výchozí `unknown`/`not_researched` |
| `ke_kontrole_zdroje` | čeká na kontrolu zdroje | připravující | provést kontrolu F; kontrolor | procesní, v SQL stále `draft` |
| `vráceno_k_doplnění` | kontrolor nebo koordinátor nalezl v A–E nedostatek (kód a důvod v poli I); **není to veterinární `return`** | kontrolor nebo koordinátor | doplnit uvedené, pak znovu ke kontrole; připravující | procesní, v SQL stále `draft`; **žádný záznam `review`** |
| `zdroje_zkontrolovány` | F hotové, kontrola nic nevytkla | kontrolor | ověřit připravenost podle a–h; koordinátor | `workflow_state='source_checked'` a `review` s rolí `source_check` |
| `předáno_recenzentovi` | připravenost a–h ověřena | koordinátor | recenzent rozhodne a zapíše G, H; recenzent | procesní, v SQL stále `source_checked` |
| `rozhodnuto_recenzentem` | existuje záznam rozhodnutí recenzenta (`approve`, `return` nebo `reject`) | koordinátor zapíše, že záznam existuje; obsah rozhodnutí patří recenzentovi | podle rozhodnutí: nová verze, ukončení, případně (mimo pilot) další postup; koordinátor | `review` s rolí `veterinary`; `vet_approved` nebo `rejected`; `return` pouze jako záznam revize |

Přípravu podkladů a odborné schválení odděluje to, že (a) připravující, kontrolor zdroje ani koordinátor verdikt nevyplňují ani neschvalují, (b) recenzent hodnotí až věc se zkontrolovanými zdroji, (c) bez `approve` recenzenta záznam zůstává bez verdiktu a žádný výstup nevzniká. Pro podezření na otravu zvířete platí vždy okamžitý odkaz na veterináře; pilot na tom nic nemění.

## 4. Šablona záznamu a pravidla předání (jedna dvojice druh/forma)

Šablona je pro neveřejné vyplnění. Ve veřejném repozitáři zůstává jen prázdná. Pole jsou rozdělena do čtyř skupin, aby se nemíchal stav práce, rozhodnutí veterináře a pracovní poznámka.

```text
PILOTNÍ ZÁZNAM (šablona 0.2)

I. IDENTIFIKACE A STAV PRÁCE (procesní)
  ID případu:            PF-__ / SP-_            (zástupná ID)
  Verze záznamu:         __                      (odpovídá assessment.version)
  Připravil / datum:     ______ / ____-__-__     (člověk nebo AI – uvést)
  Stav práce:            koncept | ke_kontrole_zdroje | vráceno_k_doplnění | zdroje_zkontrolovány | předáno_recenzentovi | rozhodnuto_recenzentem
  Vlastník dalšího kroku / datum:   ______ / ____-__-__
  Důvod posledního vrácení k doplnění (kód + stručný text):   ______   (jen při stavu vráceno_k_doplnění)

A. ZDROJ (jeden blok na zdroj)
  Název, autor nebo instituce:            ______
  Datum publikace (pokud známo):          ______
  URL nebo DOI:                           ______   (ověřeno přímo: ano / ne -> neověřeno)
  Datum přístupu:                         ____-__-__
  Typ zdroje:                             peer_reviewed | vet_reference | poison_centre | nutrition_guideline | official_database | other
  Rozsah přístupu:                        full_text | abstract | snippet | unavailable
  Použití zdroje:                         podpora | neověřená stopa
  Důvod, proč zdroj není podpora (kód):   — | jen abstrakt | útržek | nedostupný | typ other | jiný druh | jiná forma | neověřeno | sdílená rodina | jiný: ______
  Místo uložení plného textu / licence:   ______   (mimo veřejný repozitář)

B. TVRZENÍ (vlastními slovy, bez opisu; nejvýše 1–2 věty)
  Tvrzení:                                ______
  Místo ve zdroji (kapitola, strana, sekce, abstrakt):  ______
  Typ zjištění:                           serious_harm | conditional_risk | suitable | no_harm_observed | inconclusive
  Typ důkazu:                             experimental | case_report | case_series | review | guideline | database_entry | expert_statement

C. PŘESNOST PŘIŘAZENÍ
  Druh ve zdroji = druh záznamu?          ano | ne | částečně   Rozdíl: ______
  Přesný taxon položky (vědecký název):   ______
  Část / úprava / cesta ve zdroji = posuzovaná forma?   ano | ne | částečně   Rozdíl: ______
  Dávka, expozice, přísady, věk, zdravotní stav uvedené ve zdroji:  ______ (nic nedopisovat)

D. NEZÁVISLOST DŮKAZŮ
  Původní soubor dat / primární pramen:   ______
  Rodina důkazů (kód):                    ______   (prázdné = původ neověřen)
  Sdílí tento zdroj data s jiným zdrojem záznamu? ano | ne | nelze určit   Poznámka: ______

E. ROZPORY A MEZERY
  Skutečný rozpor (obě strany plný text a ověřené):   ______   (jinak „žádný“)
  Mezery (kód + popis, jedna řádka na mezeru):         ______   kódy: chybí zdroj pro druh | chybí zdroj pro formu | jen neověřená stopa | zdroj nedostupný | rozpor nelze posoudit | jiná: ______
  Neověřené stopy (zdroj + důvod, nejsou podpora):     ______
  Pokusy o získání plného textu (datum, bezplatná cesta, výsledek):  ______

F. KONTROLA ZDROJE (jiná osoba než autor)
  Kontroloval / datum:                    ______ / ____-__-__
  Zdroj existuje a tvrzení odpovídá?      ano | ne | část      Poznámka: ______

--- Pole G a H jsou vyhrazena recenzentovi. Připravující, kontrolor ani koordinátor je
    nevyplňují ani nepředvyplňují; při ověření připravenosti musí být PRÁZDNÁ. ---

G. VETERINÁRNÍ REVIZE (jen recenzent)
  Recenzent / kvalifikace / datum:        ______ / ______ / ____-__-__
  Rozhodnutí:                             approve | return | reject      Poznámka: ______
  Navrhovaná platnost revize do:          ____-__-__

H. VÝSLEDEK POSOUZENÍ (jen recenzent)
  (prázdné = bez verdiktu) | šedá: nedostatek důkazů | šedá: rozpor | zelená | oranžová | červená

J. PRACOVNÍ POZNÁMKA (neveřejná; není součástí záznamu; nevkládat do A–F)
  ______
```

**Význam „bez verdiktu“.** Je to předběžný interní stav `unknown`/`not_researched` (v SQL výchozí hodnota). Nepovoluje schválení ani vydání (metodika 0.9, kap. 2.2.7) a v šabloně se **nezapisuje**: pole H je prázdné. Šedá (`unknown` s `insufficient` nebo `conflicting`) se **nezapisuje automaticky** při chybějících zdrojích; vzniká až výslovným odborným posouzením recenzenta nad zdokumentovanou mezerou nebo rozporem.

### Mapování polí na SQL

| Pole šablony | Přímé mapování | Poznámka |
|---|---|---|
| A: název, autor, publikace, URL/DOI, typ, licence | `source.title`, `authors`/`publisher`, `published`, `url`/`doi`, `source_type`, `license_note` | typ `other` se nepočítá do zelené |
| A: datum přístupu, rozsah přístupu | `claim.date_accessed`, `claim.access_level` | podporou je jen `full_text` |
| A: použití zdroje | `assessment_claim.relation`: `supports` jen pro podporu; neověřená stopa nejvýše `context` nebo vůbec nepřipojit | stopa se nikdy nepřipojí jako `supports` |
| B: tvrzení, místo, typ zjištění, typ důkazu | `claim.summary`, `locator`, `finding`, `evidence_kind` | |
| C: druh a forma ve zdroji; shoda | `claim.species_tested`, `item_tested`; `matched_species_id`, `matched_form_id` vyplnit až po kontrole shody | při „ne“ nebo „částečně“ zůstane shoda prázdná |
| D: rodina, nezávislost | `claim.evidence_group` → `evidence_family` | prázdné = původ neověřen; „nelze určit“ není nezávislost |
| E: skutečný rozpor | `assessment_claim.relation='contradicts'` | jen mezi ověřenými tvrzeními s plným textem |
| E: mezery a důvody nepoužitelnosti | `evidence_gap.description`, `resolved` | kód uvést na začátku popisu |
| F: kontrola zdroje | `review` s rolí `source_check` (`reviewer`, `decision`, `review_date`, `note`); `claim.verified_by`; `workflow_state='source_checked'` | |
| G: revize | `review` s rolí `veterinary` (`qualification` povinná); `assessment.review_due` | |
| H: výsledek | `assessment.verdict`, `unknown_reason`; `vet_approved` nebo `rejected` | prázdné H = výchozí `unknown`/`not_researched` |
| **Pouze procesní (bez SQL):** pole I, `ke_kontrole_zdroje`, `vráceno_k_doplnění`, `předáno_recenzentovi`, J, místo uložení plného textu, pokusy o získání, vlastník dalšího kroku | – | v databázi se nevedou; kopie mimo veřejný repozitář |

### Podmínky předání recenzentovi

Záznam lze předat (stav `předáno_recenzentovi`), **jen pokud platí vše z následujícího**. Ověřuje se bez pohledu na pole G a H:

- **a)** pole A–E jsou vyplněna, žádné nechybí ani nezůstalo jako „__“;
- **b)** každý zdroj má vyplněné „Použití“; jako podpora jen se `full_text` a po ověření kontrolorem; jinak „neověřená stopa“ s kódem důvodu;
- **c)** pole F vyplnila jiná osoba než autor a nelze ji vyplnit dřív než pole A;
- **d)** pole C je u každého tvrzení vyhodnoceno a žádné tvrzení pro jiný druh či formu není použito jako podpora;
- **e)** pole D je posouzeno nebo označeno „nelze určit“ s důvodem;
- **f)** každá mezera a každý rozpor v poli E má kód a popis; „skutečný rozpor“ splňuje definici níže;
- **g)** pole G a H jsou **prázdná** (nic nepředvyplněno) a pole J je oddělené; podmínka kontroluje prázdnost, nevyžaduje G a H vyplnit, ty vyplňuje výhradně recenzent až po předání;
- **h)** stav práce je `zdroje_zkontrolovány` a je určen vlastník dalšího kroku.

### Eskalace rozporu a neověřených stop

- **Skutečný rozpor** je tvrzení dvou zdrojů, které si odporují, **pokud obě mají plný text a oba zdroje ověřil kontrolor** a přiřazení druhu a formy odpovídá. Takový případ se po zdokumentované kontrole předá jako „rozpor ke zhodnocení“; šedou `rozpor` zapíše pouze recenzent.
- **Neověřená stopa** (abstrakt, útržek, nedostupný zdroj) **není podpora ani jedna strana rozporu.** Zapíše se jako mezera s kódem. Záznam se vrací (`vráceno_k_doplnění`), dokud se plný text neobstará bezplatnou cestou a kontrolor ho neověří.
- Nelze-li plný text po zapsaných pokusech získat, lze záznam předat s mezerou „jen neověřená stopa“; recenzent rozhodne, zda mezera stačí k šedé `nedostatek důkazů`, nebo se vrací. Zdroj se nikdy nevydává za podporu.
- Důvod mezery a nepoužitelnosti zdroje musí být dohledatelný: kód v poli A a E, popis v `evidence_gap`, pokusy a data v poli E.

## 5. Očekávaný výstup a podmínky pokračování

**Výstup pilotu:** (1) vyplněné šablony (neveřejné), (2) záznam neshod mezi připravujícím, kontrolorem a recenzentem, (3) seznam požadavků na změnu datového modelu nebo postupu (jako text, ne SQL), (4) krátká souhrnná zpráva bez jednotlivých verdiktů (kap. 6).

**Měřitelné podmínky, za nichž lze pokračovat.** Číselné hodnoty jsou návrh ke schválení Ivanem a recenzentem; nejsou odvozeny z žádného měření.

| ID | Podmínka | Návrh prahu |
|---|---|---|
| M1 | Dohledatelnost: každé vyplněné tvrzení má URL/DOI, místo ve zdroji, datum přístupu a záznam kontroly zdroje | 100 % |
| M2 | Omylem exportovaný nebo zveřejněný záznam | 0 |
| M3 | Neověřený nebo nedohledatelný zdroj použitý jako podpora | 0 (musí být „neověřená stopa“) |
| M4 | Každá neshoda mezi rolemi je zaznamenána s výsledkem nebo stavem „otevřeno“ | 100 % |
| M5 | Každé hodnocení má vyplněnou nezávislost (D) a rozpory/mezery (E) | 100 % |
| M6 | Žádný záznam s vyplněným výsledkem posouzení (H) bez předchozí kontroly zdroje a recenze | 0 |
| M7 | Hodnocení skončí rozhodnutím recenzenta nebo zdokumentovanou mezerou bez verdiktu ve sjednané lhůtě | cíl stanoví recenzent |
| M8 | Pracnost na jedno hodnocení (příprava, kontrola, recenze) je změřena, aby šlo plánovat rozsah | pouze měření, bez prahu |
| M9 | Podíl šedých záznamů se eviduje, ale **není hodnocen jako neúspěch** | pouze měření |

**Zastavení pilotu:** vymyšlený nebo neověřitelný zdroj, recenzent bez ověřené kvalifikace, nebo záznam, který by mohl vzniknout bez kontroly zdroje. Pokračovat k většímu vzorku lze, jen když platí M1–M6 a recenzent potvrdí, že postup je pro něj použitelný.

## 6. Zpráva z pilotu

Souhrnná zpráva smí do veřejného repozitáře jít jen v agregované podobě: počty záznamů podle stavu, kategorie neshod, naměřená pracnost, nalezené nedostatky postupu a modelu, splnění M1–M9. Neobsahuje verdikty jednotlivých položek ani citace zdrojů. Do té doby se netvrdí, že pilot proběhl.

## 7. Co se do veřejného repozitáře nesmí dostat

Skutečné položky přiřazené ke slotům, vyplněné šablony, plné texty a abstrakty zdrojů, jména recenzentů a kontrolorů bez jejich souhlasu a jakékoli verdikty. Místo pro neveřejné uložení musí určit Ivan (kap. 8); tento dokument žádné nezřizuje.

## 8. Co chybí k zahájení: blokující body a vlastníci

| # | Chybí | Blokuje | Vlastník dalšího kroku |
|---|---|---|---|
| 1 | Určený kvalifikovaný veterinární recenzent s ověřenou kvalifikací a časovou kapacitou | celý pilot | Ivan |
| 2 | Osoba pro kontrolu zdrojů, odlišná od autora záznamu | pilot (M1, M6) | Ivan |
| 3 | Neveřejné úložiště plných textů, vyplněných šablon a licencí (repozitář je veřejný) | pilot | Ivan, koordinátor |
| 4 | Výběr 2–3 druhů (kap. 2) | přiřazení slotů | Ivan s recenzentem |
| 5 | Přiřazení skutečných položek ke slotům z kandidátního katalogu (katalog není v tomto repozitáři) | pilot | koordinátor, schvaluje Ivan |
| 6 | Rozhodnutí tří otázek z T003 (jiný druh jako blokace zelené, rozpracovaná revize a varování, přehlasování chybného tvrzení o újmě) | zahrnutí hraničních případů do pilotu; vydání | Ivan s recenzentem |
| 7 | Rozhodnutí, zda pilot běží jen v šablonách, nebo i v dočasné databázi podle metodiky 0.9 (bez exportu) | volba prostředí | koordinátor |
| 8 | Dostupnost zdrojů bez placených služeb; placený text se označí „neověřeno“ | M1 | koordinátor |

## 9. Pilotní × produkční podmínky

| Podmínka | Neveřejný pilot | Produkce (spolehnutí chovatelů) |
|---|---|---|
| Kvalifikovaný veterinární recenzent | **nutný**, jinak pilot nelze měřit | povinný pro každý publikovaný verdikt |
| Původ a neměnnost dat | dodržuje postup: po recenzi se záznam nemění, změna = nová verze; uchované kopie podkladů | vynucené databází (včetně `INSERT OR REPLACE`, `DELETE`, odstranění triggerů) a řízením přístupu; dosud neřešeno |
| Atomický export | žádný export, tedy nepotřebný | povinný; dosud neexistuje, jen popsaný požadavek v metodice (kap. 2.2.4) |
| Ověřená offline aktualizace a stažení | netýká se | povinná; dosud neověřena; po ztrátě podkladu databáze jen přestane záznam nabízet a nezmění stažené kopie (kap. 2.2.6) |
| Publikace verdiktu | zakázána | až po schválení recenzentem a vlastníkem |

## 10. Otevřené body z T003 – roztřídění

Odkaz: [`docs/CLAUDE_REVIEW_002.md`](https://github.com/ivanwasylievic/muze-to-zrat/blob/7f921fa812c990492589ed18eb825902dfecdccf/docs/CLAUDE_REVIEW_002.md) na větvi `claude-task-002`, commit `7f921fa`. Důkaz stavu: syntetické pokusy z přílohy T003 spuštěné **2026-12-12** proti `DATA_METHODOLOGY.md` ve verzi 0.8 (po minimální úpravě skriptu na nové schéma) a testy v `tests/test_data_methodology.py` na větvi `claude-task-008`; U1 je doplněno podle T012 (metodika 0.9, `claude-task-011`). Pokusy jsem neuložil do repozitáře, proto jsou to moje zjištění k ověření Dotem. Ostatní body nejsou uzavřeny, dokud nejsou doloženy.

**Třídy:** **P** = nutno pokrýt postupem pilotu (organizační kontrola stačí); **R** = až před vydáním; **D** = nejdřív rozhodnutí recenzenta/Ivana.

| Nález T003 | Stav k 2026-12-12 | Třída |
|---|---|---|
| E3 (újma téhož druhu a formy nepřipojená), E2 (tvrzení s újmou podporuje zelenou) | pokusy blokují; pokryto testy (strukturované `finding`) | uzavřeno pro model |
| I1, I3 (skupiny jako text; typ `other`) | pokusy blokují; pokryto testy | uzavřeno pro model |
| I2 (stejné URL/DOI) | pokryto testy T004; pokus ze skriptu skončil chybou cizího klíče skriptu, neslouží jako důkaz | uzavřeno testy |
| V1, V2, V5 (pozdější zamítnutí či vrácení, opětovné schválení) | pokusy blokují; pokryto testy | uzavřeno pro model |
| R1 (rozpracovaná revize skrývá varování) | červená zůstává; pokryto testy T005–T009 | uzavřeno pro model |
| U2 (šedá `insufficient` při ověřené závažné újmě) | pokus blokuje; testy T006 | uzavřeno pro model |
| E1 (`species_tested` ≠ `matched_species_id`) | model neodmítá, shodu zapisuje člověk po kontrole | **P** (pole C šablony); **R** ověření v modelu |
| E4 (újma u jiného druhu jako kontext), E5 (jiná část téže položky), E6 (riziko mimo toxicitu u zelené), E7 (`caution` při závažné újmě v rozporu) | pokusy procházejí, nejde o chybu skriptu | **D** (odborné rozhodnutí o pravidle), pak **R**; zahrnout do pilotu `PF-02`, `PF-04`, `PF-08`, `PF-09` |
| V6, V7 (chybí `source_check` před veterinární revizí) | pokusy procházejí | **P** (kroky 3 a 4 v kap. 3), **R** vynucení v modelu |
| V8 (recenzent nebo ověřovatel je AI, autor schvaluje sám sebe) | pokus prochází | **P** (jmenovaný kvalifikovaný člověk, role oddělené), **R** tabulka osob |
| V3, V4 (`INSERT OR REPLACE`, `DELETE` revize) | pokusy procházejí | **R** (ochrana databáze); v pilotu **P** (nepřipustit úpravy) |
| R2 (úprava textu po schválení), R3 (změna zdroje po schválení) | R2 prochází; R3 skript odmítl z jiného důvodu, nepotvrzeno | **P** (po revizi nová verze), **R** vynucení |
| R4 (`review_due` o deset let) | pokus prochází | **P** (návrh nejvýše 24 měsíců podle metodiky), **R** omezení |
| U1 (schválená `not_researched`) | uzavřeno v metodice 0.9 (T012, `fce2373`): placeholder nelze schválit ani vydat; 87 syntetických testů | uzavřeno pro model |
| U3, U4 (příznak `cross_species_warning` zadávaný ručně) | pokusy procházejí | **D**, **R** |
| A1, A2, A3 (alias, duplicitní vědecký název, `leaf` × `Leaf `) | pokusy je přijímají | **P** (zástupná jedinečná ID, kontrola duplicit), **R** omezení |
| A4 (prázdné názvy) | pokus skončil dřív jiným omezením, nepotvrzeno | nezařazeno, k ověření Dotem |
| stav „stažený/nahrazený zdroj“; řetězené přebírání zdrojů | ve schématu chybí / popsáno jen jako ruční kontrola | **P** (pole D šablony), **R** |
| výčet vydaných verzí (`content_release`) | vyřešeno od 0.4 (`content_release_item`) | uzavřeno pro model |
| offline platnost po `review_due` a aktualizace | popsáno, neprogramováno ani neověřeno | **R** |

**Co z toho brání neveřejnému testu postupu:** nic z SQL. Blokují body 1–5 v kap. 8 a organizační pokrytí tříd **P**. **Co brání až vydání:** třída **R**, třída **D** po rozhodnutí, odborné schválení, atomický export a ověřená offline aktualizace. Žádný bod T003 tímto dokumentem nezavírám.

## 11. Provedené kontroly tohoto dokumentu

Dokument byl napsán, ne spuštěn: pilot neproběhl, nikdo nebyl osloven a nebyla použita žádná skutečná bezpečnostní hodnocení. Kontroly verze 0.2: (1) změněny jsou jen `docs/PILOT_PROTOCOL.md` a `docs/PILOT_DRY_RUN.md`; SQL, testy, `main` ani fronta nezměněny; (2) tabulky mají shodný počet sloupců; (3) text neobsahuje skutečné potraviny ani verdikty; (4) názvy sloupců a hodnoty v mapování jsem porovnal se schématem v `DATA_METHODOLOGY.md` 0.9; (5) vyhledal jsem a opravil staré rozporné termíny („neurčeno“, `bez_verdiktu`, stavy `draft`/`vet_review`/`decided` v šabloně, odkazy na metodiku 0.8, U1 jako otevřený bod); (6) hranice M1–M9: export (M2), lhůty (M7), pracnost (M8) a podíl šedých (M9) zůstávají do skutečného pilotu neměřené.
