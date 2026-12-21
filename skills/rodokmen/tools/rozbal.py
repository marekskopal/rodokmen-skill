#!/usr/bin/env python3
"""Rozbalí ZIP od rodiny se správnými českými názvy souborů.

Použití: python3 -I tools/rozbal.py <soubor.zip> [<cílová složka>] [--kodovani cp852|cp1250|utf-8] [--jen-vypis]
  cílová složka  výchozí = složka vedle ZIPu se stejným jménem (dokumenty/zasilka.zip → dokumenty/zasilka/)
  --kodovani     kódování názvů bez příznaku UTF-8; výchozí: UTF-8, když jím názvy jdou přečíst, jinak cp852
                 (ZIP z Windows „Odeslat do → Komprimovaná složka“ a starých programů)
  --jen-vypis    jen vypíše názvy, nic nerozbalí (zkontroluj, že čeština sedí)

Proč: ZIP z Windows ukládá české názvy v kódování CP852 bez příznaku UTF-8. `unzip` na macOS pak spadne s nesmyslnou
hláškou „write error (disk full?)“ a jiné programy vyrobí názvy jako „Fotky ¦ Ů“. Existující soubory nepřepisuje,
cesty mimo cílovou složku (../, absolutní) a odkazy přeskočí.
"""
import os, sys, zipfile
if sys.argv[1:2] in (["-h"], ["--help"]) or len(sys.argv) < 2:   # nápověda místo pádu
    sys.exit(__doc__.strip())
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


def nazev(info, kodovani):
    """Název položky: s příznakem UTF-8 (bit 11) ho zipfile už přečetl správně, jinak ho přečetl jako cp437."""
    if info.flag_bits & 0x800:
        return info.filename
    raw = info.filename.encode("cp437")
    for kod in ([kodovani] if kodovani else ["utf-8", "cp852"]):
        try:
            return raw.decode(kod)
        except UnicodeDecodeError:
            continue
    return raw.decode("cp852", errors="replace")


def main():
    args = sys.argv[1:]
    kodovani = None
    if "--kodovani" in args:
        i = args.index("--kodovani")
        if i + 1 >= len(args):
            sys.exit("--kodovani potřebuje název kódování, např. --kodovani cp852")
        kodovani = args[i + 1]
        del args[i:i + 2]
        try:
            "".encode(kodovani)
        except LookupError:
            sys.exit(f"Neznámé kódování „{kodovani}“ – zkus cp852, cp1250 nebo utf-8.")
    jen_vypis = "--jen-vypis" in args
    args = [a for a in args if a != "--jen-vypis"]
    if not args or len(args) > 2:
        sys.exit(__doc__.strip())
    zdroj = args[0]
    cil = os.path.abspath(args[1] if len(args) > 1 else os.path.splitext(zdroj)[0])
    try:
        z = zipfile.ZipFile(zdroj)
    except (OSError, zipfile.BadZipFile) as e:
        sys.exit(f"{zdroj} nejde otevřít jako ZIP ({e}).")
    with z:
        polozky = [(i, nazev(i, kodovani)) for i in z.infolist()]
        if jen_vypis:
            for i, n in polozky:
                print(f"{i.file_size:>12}  {n}")
            return
        hotovo, preskoceno = 0, []
        for info, n in polozky:
            rel = n.replace("\\", "/")
            if rel.startswith("/") or ":" in rel.split("/")[0] or ".." in rel.split("/"):
                preskoceno.append(f"{n} (cesta mimo cílovou složku)")
                continue
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                preskoceno.append(f"{n} (odkaz)")
                continue
            out = os.path.join(cil, *[c for c in rel.split("/") if c])
            if not os.path.realpath(out).startswith(os.path.realpath(cil) + os.sep) and os.path.realpath(out) != os.path.realpath(cil):
                preskoceno.append(f"{n} (cesta mimo cílovou složku)")
                continue
            if rel.endswith("/"):
                os.makedirs(out, exist_ok=True)
                continue
            if os.path.lexists(out):
                preskoceno.append(f"{n} (už existuje)")
                continue
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with z.open(info) as src, open(out, "xb") as dst:
                while True:
                    blok = src.read(1 << 20)
                    if not blok:
                        break
                    dst.write(blok)
            hotovo += 1
    print(f"Rozbaleno {hotovo} souborů do {cil}")
    for p in preskoceno:
        print("přeskočeno:", p)


if __name__ == "__main__":
    main()
