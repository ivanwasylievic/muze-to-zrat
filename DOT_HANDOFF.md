# Předání projektu MŮŽE TO ŽRÁT? / Can They Eat It? — Dot
Datum: 10. 12. 2026

## Role
Ivan je vlastník IKu Studio. Dot koordinuje projekt, kontroluje stav a výsledky na GitHubu, připravuje zadání a upozorňuje na překážky. Claude Free slouží pro přípravu databáze a metodiky. ChatGPT/Codex může pomáhat s technickou kontrolou a pozdější implementací. Nejprve ověř vlastní oprávnění k repozitáři a možnost pravidelné kontroly. GitHub je zdroj pravdy; původní nastavovací chat není pro pokračování nutný.

## Repozitář a dokumentace
- https://github.com/ivanwasylievic/muze-to-zrat
- main: CLAUDE.md (projektová koncepce, bezpečnost, ekonomika a pravidla práce).
- claude-test: CLAUDE_TEST.md; ověřené čtení, vytvoření větve a zápis přes Claude Free, vzdálený GitHub MCP a omezený fine-grained PAT.
- claude-task-001: docs/DATA_METHODOLOGY.md; verze 0.1, 337 řádků, jeden commit nad main. Návrh metodiky byl skutečně přečten a předběžně posouzen ChatGPT. Není schválen ani veterinárně ověřen. main nebyl Claudem změněn.
- První verze: https://github.com/ivanwasylievic/muze-to-zrat/blob/claude-task-001/docs/DATA_METHODOLOGY.md
- Druhá revize rozpracována v chatu Claude, ale k poslední kontrole nebyl nový commit. Claude vyčerpal limit Free; jeho UI 10. 12. ukázalo obnovení v 15:20 místního času. Nejde o garantovanou pravidelnou kvótu.

## Bezprostřední pokračování
1. Zkontroluj větev claude-task-001, zejména zda přibyl commit a zda byla metodika skutečně revidována. Pokud ne, připrav pro Ivana krátkou zprávu pro Claude: „Pokračuj v rozpracované revizi DATA_METHODOLOGY.md. Dokonči testy, opravy a ulož výsledek na GitHub do claude-task-001. Neměň main.“ 
2. Revize má opravit SQL výchozí hodnoty a integritu, druhovou shodu důkazů, nezávislost zdrojů, exportní kontrolu, nejnovější veterinární rozhodnutí a platnost revizí. Požaduj testy s fiktivními daty, reprodukovatelné výsledky, oddělení schválených a rozpracovaných záznamů. Zkontroluj zejména, zda výchozí unknown není v rozporu s CHECK, zda starší approve nezpřístupní později zamítnutý záznam a zda se kontroluje skutečný druh a forma i nezávislost zdrojů. Žádné tvrzení o provedeném testu bez důkazu.
3. Poté najdi již existující projektové podklady a kandidátní katalog 300 položek, pokud k nim máš přístup. Dosud nejsou v repozitáři; neoznačuj je za hotovou bezpečnostní databázi ani si je nevymýšlej. Připrav malý pilot 8–12 forem × 2–3 druhy. Žádná hromadná publikace nebo intenzivní vývoj před revizí.
4. Informuj Ivana o skutečně vzniklých commitech, souborech, výsledcích testů a blokerech. Pokud máš možnost pravidelného sledování, navrhni/aktivuj je podle Ivanova souhlasu a dostupných funkcí; jinak otevřeně sděl omezení. Nevyžaduj opakované manuální kontroly od Ivana, pokud je zvládneš sám.

## Omezení spolupráce s Claude
Není zprovozněno automatické spouštění běžného Claude Free z GitHub Issues ani z Dota. GitHub MCP poskytuje Claudeovi přístup k repozitáři, nikoli opačně. Dot nesmí tvrdit, že Claudeovi zadal příkaz nebo že jej po vyčerpání limitu automaticky probudí, pokud takový mechanismus skutečně nemá ověřený. Ivan zatím vloží krátké zadání do Claude chatu a ručně potvrdí operace Allow once v Manual režimu. Při blokaci kvót žádné placené služby ani obcházení limitů. 
PAT má původně platnost 30 dní do 9. 1. 2027, oprávnění Contents read/write a Metadata read-only pouze pro tento repozitář (a běžné čtení veřejných repozitářů). Připomeň Ivanovi obnovu před vypršením, pokud pokračuje používání; nikdy nevyžaduj, neukládej ani nezobrazuj hodnotu tokenu. Issue/PR oprávnění tohoto tokenu nejsou nastavena.

## Neměnné zásady
Offline Android, CZ/EN, bez registrace. Bezpečnostní informace, všechny dostupné druhy, základní hledání a cesta k veterináři zdarma. Premium jednorázově, pracovní cena 149 Kč, bez reklam a s komfortními funkcemi. Žádné reklamní či platební SDK nyní. Žádné placené služby, automatický merge, mazání či publikace. Odborná tvrzení dohledatelná, nepřenášet verdikty mezi druhy, neznámé není bezpečné, veterinární kontrola před zveřejněním. Zachovat čtyři stavy zelená/oranžová/červená/šedá a oddělený stav schválení. Změny Claude ukládá do samostatných větví.
