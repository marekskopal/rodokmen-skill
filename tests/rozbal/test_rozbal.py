"""Test tools/rozbal.py (ZIP s českými názvy v CP852 bez příznaku UTF-8).

Z kořene repozitáře:
  python3 -I tests/rozbal/test_rozbal.py skills/rodokmen/tools
Vyrobí ZIPy v dočasné složce, nic nestahuje.
"""
import os, shutil, subprocess, sys, tempfile, zipfile

TOOLS = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen/tools")
PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []


def check(nazev, ok, out=""):
    VYSLEDKY.append(ok)
    print(("[OK ] " if ok else "[CHYBA] ") + nazev + ("" if ok else "\n" + str(out)))


tmp = tempfile.mkdtemp(prefix="rozbal_")
try:
    # ZIP s CP852 sestavíme ručně přes nízkoúrovňové API (bez příznaku UTF-8)
    z = os.path.join(tmp, "zasilka.zip")
    nazvy = {"Fotky/Babička Růžena.jpg": b"jpg", "Dopis dědečkovi.txt": b"txt"}
    # zipfile ne-ASCII názvy vždy uloží jako UTF-8 s příznakem: zapíšeme ASCII zástupce stejné délky v bajtech
    # a v hotovém souboru je přepíšeme bajty CP852 (1 znak = 1 bajt) – jako ZIP z Windows bez příznaku UTF-8
    zastupci = {n: "".join(c if c.isascii() else "_" for c in n) for n in nazvy}
    with zipfile.ZipFile(z, "w") as zf:
        for n, data in nazvy.items():
            zf.writestr(zastupci[n], data)
    raw = open(z, "rb").read()
    for n, a in zastupci.items():
        raw = raw.replace(a.encode("ascii"), n.encode("cp852"))
    open(z, "wb").write(raw)
    r = subprocess.run(PY + [os.path.join(TOOLS, "rozbal.py"), z], capture_output=True, text=True, encoding="utf-8")
    cil = os.path.join(tmp, "zasilka")
    check("CP852: české názvy", os.path.exists(os.path.join(cil, "Fotky", "Babička Růžena.jpg"))
          and os.path.exists(os.path.join(cil, "Dopis dědečkovi.txt")), r.stdout + r.stderr)
    r2 = subprocess.run(PY + [os.path.join(TOOLS, "rozbal.py"), z], capture_output=True, text=True, encoding="utf-8")
    check("znovu: nic nepřepíše", "už existuje" in r2.stdout and open(os.path.join(cil, "Dopis dědečkovi.txt"), "rb").read() == b"txt", r2.stdout)

    z2 = os.path.join(tmp, "utf.zip")
    with zipfile.ZipFile(z2, "w") as zf:
        zf.writestr("Žďár/čp. 12.txt", b"x")   # zipfile uloží s příznakem UTF-8
        zf.writestr(zipfile.ZipInfo("../ven.txt"), b"x")
    r = subprocess.run(PY + [os.path.join(TOOLS, "rozbal.py"), z2, os.path.join(tmp, "u")], capture_output=True, text=True, encoding="utf-8")
    check("UTF-8 s příznakem", os.path.exists(os.path.join(tmp, "u", "Žďár", "čp. 12.txt")), r.stdout + r.stderr)
    check("cesta ../ se přeskočí", not os.path.exists(os.path.join(tmp, "ven.txt")) and "mimo" in r.stdout, r.stdout)

    r = subprocess.run(PY + [os.path.join(TOOLS, "rozbal.py"), z, "--jen-vypis"], capture_output=True, text=True, encoding="utf-8")
    check("--jen-vypis vypíše české názvy", "Babička Růžena.jpg" in r.stdout, r.stdout)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} správně")
sys.exit(0 if all(VYSLEDKY) else 1)
