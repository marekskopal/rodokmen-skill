#!/usr/bin/env -S python3 -I
"""Zesílený snímek pro čtení vybledlého písma (inkoust i tužka, mikrofilm i barevný sken).

Použití:
  zesil_snimek.py <snimek.jpg> [x0,y0,x1,y1] [--zvetsit N]
      x0..y1 = volitelný výřez ve zlomcích šířky a výšky (0..1), jako u vyrez.py.
      Vedle snímku uloží <jméno>_zesil.jpg (zesílený) a <jméno>_porovnani.jpg (nahoře šedý originál, dole zesílený).

Úprava: odečte pozadí (dělení rozmazanou kopií: zmizí žloutnutí, tmavé okraje mikrofilmu a nerovnoměrné osvětlení)
a pak písmo ztmaví esovitou křivkou kontrastu (slabé tahy a tužka zčernají, papír zbělá).
Čti z porovnání: zesílení zvýrazní i skvrny a tečky na papíře a ztuční přeškrtnutí, originál rozhodne.
Výřez pro web (vyrez.py) dělej z originálu. Zesílení zvětšením (--zvetsit 2) pomůže u drobného písma.
Vyzkoušeno na mikrofilmech gruntovních knih (17.–19. st.), matrikách, sčítání a barevných skenech eBadatelny;
místní kontrast (CLAHE), samotné roztažení kontrastu ani barevné kanály navíc nepomohly.
Potřebuje ImageMagick (příkaz `magick`, na Linuxu stačí `convert`), nebo GraphicsMagick (`gm`): ten neumí esovitou
křivku, nástroj ji pak spočítá sám (tabulka jasů nad šedým PGM) – výsledek je stejný.
Převzato z vzoha/dejiny-domu-skill (MIT).
"""
import glob, math, os, shutil, subprocess, sys, tempfile
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ODECTENI_POZADI = ["(", "+clone", "-blur", "0x25", ")", "-compose", "Divide_Src", "-composite"]
ZTMAVENI_PISMA = ["-contrast-stretch", "1%x5%", "-sigmoidal-contrast", "6x92%"]
ZESILENI = ["-colorspace", "Gray", *ODECTENI_POZADI, *ZTMAVENI_PISMA]


GM = shutil.which("gm", path=os.environ.get("PATH", "") + os.pathsep + "/opt/homebrew/bin:/usr/local/bin")


def _zacatek(path):
    with open(path, "rb") as f:
        return f.read(4096)


def magick():
    """Cesta k ImageMagicku (None, když je jen GraphicsMagick); když chybí obojí, skončí srozumitelnou hláškou."""
    m = (shutil.which("magick") or next(iter(sorted(glob.glob(r"C:\Program Files\ImageMagick*\magick.exe"))), None)
         or (os.name != "nt" and shutil.which("convert")))   # ImageMagick 6 bez magick; na Windows je convert.exe jiný program
    if m and GM and os.path.isfile(m) and os.path.getsize(m) < 1_000_000 and b"GraphicsMagick" in _zacatek(m):
        m = None   # „magick“ je jen náhrada přes GraphicsMagick (magick_gm.py) – ta Divide_Src ani esovitou křivku neumí
    if not m and GM:
        return None
    if not m:
        sys.exit("Chybí ImageMagick (příkaz magick). Nainstaluj ho (macOS: brew install imagemagick, "
                 "Windows: winget install ImageMagick.ImageMagick a restart Claude Code) a spusť nástroj znovu. "
                 "Do té doby čti z vyrez.py … --kontrast (umí i GraphicsMagick).")
    return m


def vyrez_argumenty(m, src, box):
    """Argumenty ImageMagicku pro výřez zadaný ve zlomcích stránky."""
    w, h = (int(v) for v in subprocess.run([m, src + "[0]", "-auto-orient", "-format", "%w %h", "info:"],
                                           capture_output=True, text=True, check=True).stdout.split())
    x0, y0, x1, y1 = box
    return ["-crop", f"{round((x1 - x0) * w)}x{round((y1 - y0) * h)}+{round(x0 * w)}+{round(y0 * h)}", "+repage"]


def nacti_argumenty(a):
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    src, box, zvetsit = a.pop(0), None, 1.0
    while a:
        x = a.pop(0)
        if x == "--zvetsit":
            try:
                zvetsit = float(a.pop(0))
            except (IndexError, ValueError):
                zvetsit = 0
            if not 0 < zvetsit <= 8:
                sys.exit("--zvetsit čeká číslo od 0 do 8 (např. 2).")
        else:
            try:
                box = [float(v) for v in x.split(",")]
            except ValueError:
                box = []
            if len(box) != 4 or not all(0 <= v <= 1 for v in box) or box[0] >= box[2] or box[1] >= box[3]:
                sys.exit("Výřez zadej jako x0,y0,x1,y1 ve zlomcích 0..1 (x0<x1, y0<y1).")
    if not os.path.isfile(src):
        sys.exit(f"Soubor {src} neexistuje.")
    return src, box, zvetsit


def krivka(histogram, a=6.0, stred=0.92, cerna=0.01, bila=0.05):
    """Tabulka 256 jasů jako ImageMagick -contrast-stretch 1%x5% -sigmoidal-contrast 6x92% (pro GraphicsMagick)."""
    celkem, soucet = sum(histogram), 0
    lo = next((i for i, c in enumerate(histogram) if (soucet := soucet + c) > cerna * celkem), 0)
    soucet = 0
    hi = next((255 - i for i, c in enumerate(reversed(histogram)) if (soucet := soucet + c) > bila * celkem), 255)
    hi = max(hi, lo + 1)
    sig = lambda u: 1 / (1 + math.exp(a * (stred - u)))
    s0, s1 = sig(0), sig(1)
    return bytes(round(255 * (sig(min(max((v - lo) / (hi - lo), 0), 1)) - s0) / (s1 - s0)) for v in range(256))


def cti_pgm(path):
    """(šířka, výška, data) z 8bitového PGM (P5) bez komentářů, jak ho zapíše GraphicsMagick s -depth 8."""
    with open(path, "rb") as f:
        data = f.read()
    casti, pos = [], 0
    while len(casti) < 4:
        while data[pos:pos + 1].isspace():
            pos += 1
        konec = pos
        while not data[konec:konec + 1].isspace():
            konec += 1
        casti.append(data[pos:konec])
        pos = konec
    if casti[0] != b"P5" or casti[3] != b"255":
        sys.exit(f"Neočekávaný formát mezisouboru {path}.")
    return int(casti[1]), int(casti[2]), data[pos + 1:]


def zesil_gm(src, box, zvetsit, zesil, porovnani):
    """Totéž co ImageMagick v main(), jen GraphicsMagickem: dělení pozadím umí (composite -compose Divide),
    křivku spočítá krivka()."""
    run = lambda *a: subprocess.run([GM, *a], check=True, capture_output=True)
    with tempfile.TemporaryDirectory(prefix="zesil_") as tmp:
        sede, pozadi, deleno, krivkou = (os.path.join(tmp, f) for f in ("sede.miff", "pozadi.miff", "deleno.pgm", "krivka.pgm"))
        vyrez = []
        if box:
            w, h = (int(v) for v in subprocess.run([GM, "identify", "-format", "%w %h", src + "[0]"], capture_output=True,
                                                    text=True, check=True).stdout.split())
            x0, y0, x1, y1 = box
            vyrez = ["-crop", f"{round((x1 - x0) * w)}x{round((y1 - y0) * h)}+{round(x0 * w)}+{round(y0 * h)}", "+repage"]
        zvetseni = ["-filter", "Lanczos", "-resize", f"{zvetsit * 100:g}%"] if zvetsit != 1 else []
        run("convert", src + "[0]", "-auto-orient", "+profile", "*", *vyrez, "-colorspace", "Gray", sede)
        run("convert", sede, "-blur", "0x25", pozadi)
        run("composite", "-compose", "Divide", sede, pozadi, "-depth", "8", deleno)
        w, h, px = cti_pgm(deleno)
        hist = [0] * 256
        for v in range(256):
            hist[v] = px.count(v)
        with open(krivkou, "wb") as f:
            f.write(b"P5\n%d %d\n255\n" % (w, h) + px.translate(krivka(hist)))
        run("convert", krivkou, *zvetseni, "-quality", "92", zesil)
        sirka = subprocess.run([GM, "identify", "-format", "%w", zesil], capture_output=True, text=True, check=True).stdout.strip()
        if zvetseni:   # GM uplatní -resize i na obrázky načtené po něm – zvětšit šedý originál zvlášť
            run("convert", sede, *zvetseni, sede)
        run("convert", sede, "-size", f"{sirka}x8", "xc:white", zesil, "-append", "-quality", "88", porovnani)


def main():
    src, box, zvetsit = nacti_argumenty(sys.argv[1:])
    m = magick()
    base = os.path.splitext(src)[0]
    zesil, porovnani = f"{base}_zesil.jpg", f"{base}_porovnani.jpg"
    if m is None:
        zesil_gm(src, box, zvetsit, zesil, porovnani)
        print(porovnani)
        print(zesil)
        return
    # -strip: poškozený profil ICC z portálů jinak zaplaví výstup varováními
    vstup = [src + "[0]", "-auto-orient", "-strip"] + (vyrez_argumenty(m, src, box) if box else [])
    zvetseni = ["-filter", "Lanczos", "-resize", f"{zvetsit * 100:g}%"] if zvetsit != 1 else []
    # zesílit v původním rozlišení (rozmazání pozadí počítá s velikostí tahů), zvětšit až potom
    subprocess.run([m, *vstup, *ZESILENI, *zvetseni, "-quality", "92", zesil], check=True)
    subprocess.run([m, "(", *vstup, "-colorspace", "Gray", *zvetseni, ")", zesil,
                    "-background", "white", "-splice", "0x8", "-append", "-quality", "88", porovnani], check=True)
    print(porovnani)
    print(zesil)


if __name__ == "__main__":
    main()
