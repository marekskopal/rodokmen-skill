"""Test kontroly příbuzenských slov (z pohledu osoby 1) a položek SIDE v tools/kontrola.py (+ export_web.py).

Z kořene repozitáře:
  python3 -I tests/kontrola/test_pribuzenstvi.py skills/rodokmen/tools
Každý případ si postaví dočasný projekt s vymyšlenou rodinou, zkopíruje do něj kontrola.py a export_web.py
a pustí kontrolu. Nic nestahuje, jen standardní knihovna.
"""
import json, os, shutil, subprocess, sys, tempfile

TOOLS = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen/tools")
PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []

P = {1: dict(n="Petr Novák", y="2020", st="fam"), 2: dict(n="Karel Novák", y="1990", st="fam"),
     4: dict(n="Josef Novák", y="1960", st="fam"), 8: dict(n="Jan Novák", y="1930", st="fam"),
     9: dict(n="Anna Malá", y="1932", st="fam")}


def kontrola(soubory, side=(), lines=None):
    tmp = tempfile.mkdtemp(prefix="kontrola_pribuz_")
    try:
        os.makedirs(os.path.join(tmp, "data", "pribehy"))
        os.makedirs(os.path.join(tmp, "tools"))
        with open(os.path.join(tmp, "data", "osoby.py"), "w", encoding="utf-8") as f:
            f.write(f"P = {P!r}\nSIDE = {list(side)!r}\nLINES = {lines or {}!r}\n")
        for jm in ("zaznamy.json",):
            with open(os.path.join(tmp, "data", jm), "w", encoding="utf-8") as f:
                json.dump([], f)
        for cesta, text in soubory.items():
            with open(os.path.join(tmp, "data", cesta), "w", encoding="utf-8") as f:
                f.write(text)
        for t in ("kontrola.py", "export_web.py"):
            shutil.copy(os.path.join(TOOLS, t), os.path.join(tmp, "tools", t))
        r = subprocess.run(PY + [os.path.join(tmp, "tools", "kontrola.py")], capture_output=True, text=True, encoding="utf-8")
        return r.stdout + r.stderr
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check(nazev, ok, out=""):
    VYSLEDKY.append(ok)
    print(("[OK ] " if ok else "[CHYBA] ") + nazev + ("" if ok else "\n" + out))


out = kontrola({"zajimavosti.md": "Náš dědeček Jan Novák byl kovář."})
check("zajímavosti: „dědeček Jan Novák“ je z pohledu osoby 1 pradědeček", "pradědeček Jan Novák" in out and "zajimavosti.md" in out, out)
out = kontrola({"zajimavosti.md": "Pradědeček Jan Novák byl kovář. Dědeček Josef Novák taky."})
check("správná slova: bez upozornění", "příbuzenské slovo" not in out, out)
out = kontrola({"zajimavosti.md": "Annin dědeček Jan Novák."})
check("vztah k jiné osobě („Annin dědeček“) se přeskočí", "příbuzenské slovo" not in out, out)
out = kontrola({"pribehy/novakovi.md": "---\ntitle: X\n---\nBabička Anna Malá vařila."})
check("příběh rodu v data/pribehy/: babička → prababička", "prababička Anna Malá" in out and "pribehy/novakovi.md" in out, out)
out = kontrola({}, lines={8: ("Novákové", "Rod začíná dědečkem Janem Novákem."), 9: ("Malí", "Babička Anna Malá z Holic.")})
check("LINES: popis rodu se kontroluje", "popisu rodu Malí" in out, out)
out = kontrola({"zajimavosti.md": "Zemřela i babička Anna. Malé Marii bylo pět let."})
check("jen křestní jméno (babička jiné osoby z textu) se nehlásí", "příbuzenské slovo" not in out, out)
out = kontrola({"zajimavosti.md": "<!-- dědeček Jan Novák -->\nNic."})
check("komentáře se nekontrolují", "příbuzenské slovo" not in out, out)

out = kontrola({}, side=[dict(k=4, n="Marie Nováková (1962)", t="sestra", r=[], rel="nevlastní sestra")])
check("SIDE: rel „sestra“ bez „sourozenec“ = upozornění, ne chyba", "slovem „sourozenec“" in out and "CHYBA" not in out, out)
out = kontrola({}, side=[dict(k=4, n="Eva Malá (1961)", t="", r=[], rel="manželka (1. manželství)")])
check("SIDE: volný vztah (manželka) bez hlášení o rel", "rel" not in out.replace("kontrola", ""), out)
out = kontrola({}, side=[dict(k=4, n="Sourozenci Josefa", t="Marie, Karel", r=[])])
check("SIDE: souhrnná položka „Sourozenci …“ = upozornění", "souhrnná položka" in out, out)
out = kontrola({}, side=[dict(k=4, n="Marie Nováková (1962)", t="sestra", r=[], rel="sourozenec", y="? – ?")])
check("SIDE: y bez roku = upozornění", "y bez roku" in out, out)
out = kontrola({}, side=[dict(k=4, n="Marie Nováková (1962)", t="sestra", r=[], rel="sourozenec", y="asi 1962 – 2001")])
check("SIDE: y jako rozpětí s rokem projde", "y bez roku" not in out, out)
out = kontrola({}, side=[dict(k=4, n="Marie Nováková (1962)", t="sestra", r=[], rel="sourozenec", y=1962, nejisty=True)])
check("SIDE: správná položka bez hlášení", "boční příbuzný" not in out, out)

print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} v pořádku")
sys.exit(0 if all(VYSLEDKY) else 1)
