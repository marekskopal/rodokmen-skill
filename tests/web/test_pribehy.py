"""Test exportu příběhů dalších rodů (data/pribehy/<rod>.md) v tools/export_web.py.

Z kořene repozitáře:
  python3 -I tests/web/test_pribehy.py skills/rodokmen
Založí ukázkový projekt (novy_projekt.py --ukazka) v dočasné složce a pustí export. Nic nestahuje, web nestaví.
"""
import json, os, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []


def check(nazev, ok, out=""):
    VYSLEDKY.append(ok)
    print(("[OK ] " if ok else "[CHYBA] ") + nazev + ("" if ok else "\n" + str(out)))


def export(d):
    r = subprocess.run(PY + [os.path.join(d, "tools", "export_web.py")], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


tmp = tempfile.mkdtemp(prefix="pribehy_")
try:
    d = os.path.join(tmp, "projekt")
    subprocess.run(PY + [os.path.join(SKILL, "tools", "novy_projekt.py"), d, "--ukazka", "--bez-hlidace"],
                   capture_output=True, check=True)
    gen = os.path.join(d, "web", "src", "generated", "pribehy")
    site = lambda: json.load(open(os.path.join(d, "web", "src", "data", "site.json"), encoding="utf-8"))

    kod, out = export(d)
    st = site()["stories"]
    check("ukázka: příběh Kučerových v site.json", kod == 0 and [s["slug"] for s in st] == ["kucerovi"], out)
    check("frontmatter: title a lead", st and st[0]["title"] == "Mlýn ve Slatiňanech" and st[0]["lead"].startswith("Pět"), st)
    text = open(os.path.join(gen, "kucerovi.md"), encoding="utf-8").read()
    check("vygenerovaný soubor bez komentářů <!-- -->", "<!--" not in text and "Mlýn" in text, text[:200])
    check("ukázka bez upozornění", "POZOR" not in out, out)

    pd = os.path.join(d, "data", "pribehy")
    with open(os.path.join(pd, "nekdo.md"), "w", encoding="utf-8") as f:
        f.write("---\ntitle: X\n---\nText\n")
    with open(os.path.join(pd, "novakove.md"), "w", encoding="utf-8") as f:   # rod 8 má hlavní příběh
        f.write("---\ntitle: Y\n---\nText\n")
    with open(os.path.join(pd, "pokorni.md"), "w", encoding="utf-8") as f:
        f.write("---\ntitle: \"Statek: čp. 7\"\nlead: 'Sedláci'\n---\nDědeček [Jan](/osoba/neexistuje/) Pokorný.\n")
    kod, out = export(d)
    st = {s["slug"]: s for s in site()["stories"]}
    check("soubor, který není rod: přeskočí s upozorněním", "nekdo.md" in out and "nekdo" not in st, out)
    check("příběh hlavního rodu v pribehy/: přeskočí s upozorněním", "novakove.md" in out and "novakove" not in st, out)
    check("uvozovky ve frontmatteru", st.get("pokorni", {}).get("title") == "Statek: čp. 7" and st["pokorni"]["lead"] == "Sedláci", st)
    check("nefunkční odkaz v příběhu rodu", "/osoba/neexistuje/" in out and "pribehy/pokorni.md" in out, out)

    os.remove(os.path.join(pd, "pokorni.md"))
    export(d)
    check("smazaný příběh zmizí i z vygenerovaných", not os.path.exists(os.path.join(gen, "pokorni.md")), os.listdir(gen))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} správně")
sys.exit(0 if all(VYSLEDKY) else 1)
