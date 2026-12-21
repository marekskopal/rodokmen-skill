"""Test příkazu `zapis.py smaz` (smazání položky z data/*.json se zachováním formátu souboru).

Z kořene repozitáře:
  python3 -I tests/zapis/test_smaz.py skills/rodokmen
Založí ukázkový projekt (novy_projekt.py --ukazka) v dočasné složce. Nic nestahuje.
"""
import json, os, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []


def check(nazev, ok, out=""):
    VYSLEDKY.append(ok)
    print(("[OK ] " if ok else "[CHYBA] ") + nazev + ("" if ok else "\n" + str(out)[:2000]))


tmp = tempfile.mkdtemp(prefix="zapis_smaz_")
try:
    d = os.path.join(tmp, "projekt")
    subprocess.run(PY + [os.path.join(SKILL, "tools", "novy_projekt.py"), d, "--ukazka", "--bez-hlidace"],
                   capture_output=True, check=True)
    zapis = lambda *a: subprocess.run(PY + [os.path.join(d, "tools", "zapis.py"), *a], capture_output=True, text=True,
                                      encoding="utf-8", cwd=d)
    cti = lambda n: open(os.path.join(d, "data", n + ".json"), encoding="utf-8").read()

    r = zapis("smaz", "zaznamy", "neexistuje")
    check("neexistující klíč: chyba a nic nezmění", r.returncode != 0 and "není" in (r.stdout + r.stderr), r.stdout + r.stderr)

    # zápis s odkazy v osoby.py, přepisem a zvýrazněním
    klic = "ukazka_krest_jan_novak_1890"
    os.makedirs(os.path.join(d, "vyrezy"), exist_ok=True)
    r = zapis("smaz", "zaznamy", klic)
    out = r.stdout + r.stderr
    check("zápis: vypíše odkaz z osoby 8", "osoba 8" in out, out)
    check("zápis: upozorní na přepis / zvýraznění", "zvyrazneni" in out, out)
    check("zápis: výřezy ke git rm", "git rm" in out and klic in out, out)
    check("bez --vse zvýraznění zůstane", klic in json.loads(cti("zvyrazneni")))

    klic = "ukazka_snatek_jan_novak_josefa_pokorna_1919"
    r = zapis("smaz", "zaznamy", klic, "--vse")
    check("--vse smaže i zvýraznění a přepis", klic not in json.loads(cti("zvyrazneni")) and klic not in json.loads(cti("prepisy")),
          r.stdout + r.stderr)

    for nazev, pole in (("zaznamy", "klic"), ("svazky", None)):
        for kde in ("prostřední", "první", "poslední"):
            text = cti(nazev)
            data = json.loads(text)
            klice = [x[pole] for x in data] if pole else list(data)
            if len(klice) < 2:
                continue
            klic = {"první": klice[0], "poslední": klice[-1], "prostřední": klice[len(klice) // 2]}[kde]
            r = zapis("smaz", nazev, klic)
            po = cti(nazev)
            data_po = json.loads(po)
            zbyle = [x[pole] for x in data_po] if pole else list(data_po)
            check(f"{nazev}: smazání {kde} položky", r.returncode == 0 and zbyle == [k for k in klice if k != klic],
                  r.stdout + r.stderr)
            puv = [l.rstrip(",") for l in text.splitlines()]   # poslední zbylé položce ubude čárka
            check(f"{nazev}: zbytek souboru doslova ({kde})", all(l.rstrip(",") in puv for l in po.splitlines()), po[:300])
            check(f"{nazev}: konec řádku na konci souboru ({kde})", po.endswith("\n") == text.endswith("\n"))

    # jediná položka
    with open(os.path.join(d, "data", "mista.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write('{\n "Holice": {"lat": 50.06, "lon": 15.98}\n}\n')
    r = zapis("smaz", "mista", "Holice")
    check("jediná položka: zůstane prázdný slovník", r.returncode == 0 and json.loads(cti("mista")) == {}, r.stdout + r.stderr)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} správně")
sys.exit(0 if all(VYSLEDKY) else 1)
