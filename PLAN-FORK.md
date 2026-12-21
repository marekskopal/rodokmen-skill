# Plán forku marekskopal/rodokmen-skill

Zdroj: `~/Rodokmen` (projekt na skillu 0.12.3) – `poznamky_pro_skill.md`, lokální úpravy `tools/export_web.py`,
`CLAUDE.md` projektu a samostatný web `marekskopal/rodokmen-web`. Stav forku: `main` = upstream 0.12.3 (9d3ef0d),
remote `upstream` = sarsonj/rodokmen-skill.

## Fáze 0 – infrastruktura forku
1. **Větve:** `main` sleduje upstream (merge `upstream/main`, žádný rebase – fork je veřejný). Každá změna ve vlastní
   větvi + PR do `main` forku; co je obecně užitečné, poslat i jako PR do upstreamu (autor o to v README žádá).
2. **Plugin z forku:** `.claude-plugin/marketplace.json` – jiné jméno marketplace (`rodokmen-skill-marek`), aby se
   nepletl s originálem; `plugin.json` verze se suffixem `0.12.3-ms.1`; `VERZE` stejně (ověřit, že `verze.py`
   suffix snese, jinak `0.12.3.1`). README: krátká sekce „Fork – co je navíc“ + instalace z forku.
3. **Přepnout `~/Rodokmen` na fork:** `claude plugin marketplace add marekskopal/rodokmen-skill`, odinstalovat původní,
   `novy_projekt.py .` → ověřit, že `tools/` a `web/` dopadnou stejně jako dnes (diff proti současnému stavu).
   Při tom smazat lokální `tools/trebon.py` – upstream ho odstranil na žádost SOA Třeboň (0c7faff).
4. **Testy:** projít `tests/` (jak se spouštějí, CI?) – každá změna v `tools/` dostane test ve stávajícím stylu.

## Fáze 1 – úpravy, které už v projektu běží a aktualizace je smaže (priorita 1)
Hotový kód je v `~/Rodokmen/tools/export_web.py` (diff proti skillu ~40 řádků):
1. **Kontrola příbuzenských slov** `check_relation_words()` – LINES, zajímavosti, dotazy, příběh; varuje, když
   „(pra)dědeček/babička + jméno“ nesedí se vztahem k osobě č. 1. Přidat do `kontrola.py` (nejen export) a do
   `reference/data.md`/`pribehy.md`: „texty z pohledu osoby 1, kořen rodu = pra-“.
2. **SIDE: `rel`, `y`, `nejisty`** → JSON `rel`, `y`, `unsure`. Doplnit do Astro karty osoby (řádek „Sourozenci“,
   sourozenci předka mezi „Děti“ rodičů, řazení podle roku) a do `reference/data.md`; `kontrola.py` ať hlásí
   souhrnné položky „Sourozenci X“.
3. **`RODOKMEN_PROGRESS=1`** – `@progress hotovo celkem` na stderr při kopírování obrázků (používá rodokmen-web).

## Fáze 2 – příběhy dalších rodů (priorita 1)
`data/pribehy/<slug-rodu>.md` (front matter `title`/`lead`) dnes umí jen `rodokmen-sync` z rodokmen-web.
1. `export_web.py`: exportovat do `web/src/generated/pribehy/<slug>.md`, přeskočit soubor, který není rod.
2. `kontrola.py`: nefunkční odkazy `/osoba/…/`, `/zdroj/…/`, `/rod/…/` a příbuzenská slova ve všech příbězích;
   upozornit na změnu slugů po doplnění roku narození.
3. Astro: `/pribeh/<rod>`, seznam na `/pribehy`, odkaz ze stránky rodu, menu, vyhledávání.
4. `reference/pribehy.md`, `web.md`, `SKILL.md`. Formát musí zůstat kompatibilní s rodokmen-web (manifest
   `md/*.md` – ověřit cesty, případně formát 2 v rodokmen-web).

## Fáze 3 – nástroje (priorita 2)
1. **GraphicsMagick:** jedna funkce pro volání obrázkového programu v `tools/` (detekce `magick` × `gm`), a místo
   nepodporovaných voleb: `info:` → `identify -format`, závorky v `aron_img.py`, `-contrast-stretch` → prahy
   z histogramu v Pythonu + `-level` (`vyrez.py`, `overit.py`), `-splice`/`-annotate` v `mapa_knihy.py`,
   `-crop 100%xH`. Pak lze zahodit shim `~/.local/bin/magick`. Instalace: GM jako podporovaná varianta.
2. **`zapis.py smaz <soubor> <klíč>`** – zaznamy/prepisy/zvyrazneni, varování na odkazy v `osoby.py`, výpis výřezů
   ke `git rm`; zachovat formát JSON (indent 1, ensure_ascii=False).
3. **`mista.py pridej … --znovu`** (přepočítat souřadnice existující obce, když se změnil dotaz) a v návodu
   doporučit `--souradnice` u místních částí a stejnojmenných obcí.
4. **`rozbal.py`** – ZIP s CP852 názvy bez UTF-8 příznaku (`unzip` na macOS padá s „disk full“).
5. **`kramerius.py`: MZK a ČDK (API v7)** – hledání v OCR a čtení `…/items/<pid>/ocr/text`; pasti (fragsize ≤ 120,
   snippets×fragsize ≤ 300, `--data-urlencode`); díla „private“ jen s tokenem přihlášeného uživatele (návod, ne kód).
6. **K rozhodnutí (citlivé vůči archivům):** `mza_dz.py` – MZA Acta Publica bez prohlížeče přes DeepZoom dlaždice
   (prototyp `pracovni/mza_dz.py`). Upstream kvůli žádosti archivu zrušil stahovač Třeboně a MZA vede jen
   v prohlížeči → spíš **nedělat**, nebo jen přes `slusne.py` s přísným limitem. Hledání knih podle obce bez
   prohlížeče (HTML seznam, všechny stránky s počtem stránek) je neškodné – to ano.
7. Evidence hrobů Brna (GeoServer WFS) – ověřit, co už je v `portaly.md`; případně malý `hroby_brno.py`.

## Fáze 4 – web (priorita 2–3)
1. **Portrét osoby** nahoře v kartě, ve stromu a vějíři; přiřaditelný i osobám ze SIDE. Navázat na stávající
   konvenci z GED importu („portrét“ v názvu dokumentu + jedna osoba) – ověřit, co už šablona umí.
2. **rodokmen-web jako alternativa** v `reference/web.md` (soukromý web na PHP/Dockeru, `rodokmen-sync`), včetně
   `rodokmen-web.env` do `.gitignore` šablony.
3. Volitelně převzít do Astro funkce z rodokmen-web, které jdou staticky: vyznačení předků vícekrát (SAME)
   ve vějíři/stromu, výročí na úvodní stránce, statistiky. Nízká priorita – kdo chce víc, má rodokmen-web.

## Fáze 5 – návody (priorita 2, jen text; dobré na PR do upstreamu)
- **`portaly.md` MZA:** 503 = přetížení → postupný odstup 5/10/20/40/60 min s jedním snímkem, teprve pak konec dne;
  403/429/bílý snímek = hned konec. Limit formulovat jako rozptyl (15–300 snímků/den, záleží na počtu přiblížení),
  ne pevné číslo. Acta Publica (`/iip-srv/`) a sčítací operáty (`/iipsrv/`) mají oddělené limity (ověřeno) –
  brzda `slusne.py` je rozlišit neumí (zvážit klíč podle cesty). 503 se ukáže jen v konzoli. Token 410: na obrazovce
  zůstane předchozí snímek → kontrola `performance.getEntriesByType('resource')`. JS: `goToPage` + čekat na `open`,
  `fitBounds` ve zlomcích, `.openseadragon-container >> nth=0`. Zemská porodnice Brno (hledat „porodnice“).
  Stejnojmenné obce ve výsledcích – projít všechny stránky. Rejstříky O bývají neúplné.
- **Claude in Chrome** jako rovnocenná volba k Playwrightu (screenshot, čtení z obrazovky, výřez až u nálezu).
- Smyčka `browser_run_code_unsafe` na pozadí nejde zastavit TaskStop → kontrolní `window.__stop`.
- **ZA Opava:** 404 dlaždic v `soal_zoomify.py` (postup přes screenshoty), CSS px × DPR, strop přiblížení, CAPTCHA
  po 40–60 snímcích a u „uložit“, hledání svazků, fary s knihami po obcích (Dubicko), gazetteer pro německá jména.
- **ARON:** u dvojstran vždy obě strany a celá výška; nejdřív rejstřík (případně nástroj na „pásky sloupce“).
- **Geneteka:** jen ručně přes formulář; fetch na `api/getAct.php` vrací podvržená data a označí session.
- **Litva / židovské matriky Ruského impéria:** LitvakSIG (JewishGen), FamilySearch LVIA f. 728, postup čtení.
- **`metodika.md` – mrtvé body:** sčítání 1880/1890 s přiloženými matričními výpisy (přesné rodiště); data narození
  z úmrtních zápisů ověřit sčítáním; podobná příjmení ve vsi ověřit rodiči/kmotry.
- **`matriky.md`:** zápisy narození z 90. let 19. st. (brněnská diecéze) s dopsaným sňatkem rodičů dole.
- **`data.md`:** GEDCOM z Brother's Keeper přes Family Gem ztrácí ř/č/ě – jména ověřit v matrice.

## Pořadí
0 → 1 → 2 (vydat `-ms.1`, přepnout ~/Rodokmen) → 5 (rovnou i PR upstreamu) → 3.1–3.5 → 4.1 → zbytek.
Po vydání: v `~/Rodokmen/poznamky_pro_skill.md` označit převzaté body.
