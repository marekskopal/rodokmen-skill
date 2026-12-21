# Správa repozitáře rodokmen-skill

Vydání nové verze: zvedni číslo ve třech místech najednou – `.claude-plugin/plugin.json` (`version`),
`skills/rodokmen/VERZE` (podle něj Claude u uživatele pozná, že má aktualizovat projekt) a README na dvou místech – nahoře „Aktuální verze: X.Y.Z (vydána D. M. RRRR)“ a v požadavcích
„Stav k D. M. RRRR (verze X.Y.Z)“, vždy s číslem verze i datem vydání.
Do `CHANGELOG.md` přidej nahoru sekci `## X.Y.Z – D. M. RRRR` (Nové / Opravy / Návody, krátké odrážky pro uživatele,
čísla issues jako `#11`). Po commitu a pushi vytvoř tag a vydání na GitHubu s textem té sekce:
`awk '/^## X.Y.Z /{f=1;next} /^## /{f=0} f' CHANGELOG.md > /tmp/notes.md && gh release create vX.Y.Z --target main --title "X.Y.Z" --notes-file /tmp/notes.md`.
Mění-li se formát mezi `tools/` a `template/web/`, otestuj i aktualizaci projektu založeného předchozí verzí
(`novy_projekt.py` na stejnou složku, `npm install`, `npm run data`, `npm run build`).

Návody (`skills/rodokmen/SKILL.md`, `reference/*.md`) nesmí kynout. Každé pravidlo je celé jen na jednom místě, jinde na něj
vede nejvýš věta s odkazem. Než přidáš nové (i z cizího PR), prohledej návody, jestli už tam není, a radši uprav
stávající. `SKILL.md` se čte při každém použití: patří do něj jen to, co platí vždy, podrobnosti do `reference/`.
Příklad jen tam, kde bez něj pravidlo není jasné. U každého vydání porovnej velikost návodů s předchozí verzí.

## Fork (marekskopal/rodokmen-skill)
- `main` sleduje upstream (`git fetch upstream && git merge upstream/main`, žádný rebase – fork je veřejný); vlastní
  změny ve větvích a PR do `main` forku. Obecně užitečné změny nabídnout i jako PR do sarsonj/rodokmen-skill.
- Verze forku: `X.Y.Z-ms.N`, kde X.Y.Z je poslední převzatá verze upstreamu a N se zvedá s každým vydáním forku
  (po převzetí nové verze upstreamu začíná znovu od 1). Claude Code plugin aktualizuje při jakékoli změně řetězce
  verze; `tools/verze.py` a `novy_projekt.py` suffix `-ms.N` umí porovnat. Vydání a tag `vX.Y.Z-ms.N` dělej na forku
  (`gh release create … --repo marekskopal/rodokmen-skill`) – `verze.py` se ptá na vydání forku.
- Jméno marketplace zůstává `rodokmen-skill` (stejné jako originál), plugin `rodokmen@rodokmen-skill`.
- Testy: každý `tests/*/test_*.py` má v hlavičce, jak ho spustit z kořene repa (argument je `skills/rodokmen`,
  `skills/rodokmen/tools` nebo cesta k nástroji). Měníš-li nástroj, spusť jeho testy.
