# TASK_QUEUE — MŮŽE TO ŽRÁT? / IKu Studio
Aktualizováno 2026-12-10. Správce: Dot / koordinátor projektu.

## Pravidla
Claude při ručním spuštění přečte TASK_QUEUE.md a CLAUDE.md z main. Zpracuje pouze první úkol označený READY. Před zápisem ověří cílovou větev; pokud již výsledek existuje, práci neduplikuje. Dot spravuje frontu a stavy READY / IN_PROGRESS / REVIEW / BLOCKED / DONE podle skutečných výsledků. Nejvýše jeden aktivní úkol. Claude nemění main ani frontu; pracuje v určené větvi, v režimu Manual. Žádné placené služby, automatické merge nebo publikování neschválených veterinárních údajů. Při limitu navázat na poslední uložený stav. Automatické spuštění Claude Free není ověřeno; Ivan jej spouští ručně. Dot upozorňuje na potřebný zásah a při známém času obnovení limitu plánuje připomínku.

## T001 — Původní návrh metodiky
DONE (dodání návrhu, nikoli veterinární schválení). Claude vytvořil docs/DATA_METHODOLOGY.md ve větvi claude-task-001.

## T002 — Technická revize
REVIEW. Dot vytvořil verzi 0.2 a tests/test_data_methodology.py ve větvi claude-task-001. Existence obou souborů ověřena, úspěšnost testů touto kontrolou nepotvrzena. Dot ověří testy a uzavře revizi nebo připraví opravu; neregenerovat již hotovou práci.

## T003 — Nezávislá kontrola revize 0.2
READY. Před zahájením zkontroluj, zda koordinátor nezměnil stav nebo zadání. Vstup: aktuální claude-task-001. Výstup: docs/CLAUDE_REVIEW_002.md v nové větvi claude-task-002 založené z aktuální claude-task-001. Přečti metodiku i testy. Zkontroluj druhovou/formovou shodu důkazů, nezávislost zdrojů, poslední rozhodnutí veterináře, platnost revizí, nejednoznačné a neznámé položky. Uveď pouze konkrétní nedostatky a návrhy testů nebo oprav; rozliš skutečně provedené testy od návrhů. Neměň původní metodiku ani testy v tomto úkolu. Pokud cílová větev již existuje, ověř stav a pokračuj bez duplikace.

## Další etapa
Po schválení technické revize připravit malý pilot 8–12 forem × 2–3 druhy, dohledat existující kandidátní katalog a veterinární zdroje. Dot upřesní zadání až po kontrole předchozích výsledků. Žádná veterinární klasifikace k publikaci bez odborného schválení.
