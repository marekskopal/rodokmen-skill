#!/usr/bin/env -S python3 -I
"""Náhrada příkazu `magick` (ImageMagick 7) pomocí GraphicsMagick (`gm`).

Nástroje skillu ji použijí samy, když je na počítači jen GraphicsMagick (příkaz `gm`) a ImageMagick chybí
(funkce magick() v nástrojích). Ručně: python3 -I tools/magick_gm.py <argumenty jako pro magick>.
Překládá jen to, co nástroje skillu používají:
  - `soubor[0] [-auto-orient] -format F info:`  → gm identify
  - závorky `( obr … )`                         → každá skupina zvlášť do dočasného MIFF
  - `-crop 100%xH+X+Y`                          → v GM procenta fungují jinak, šířka se dá velká
  - `+profile '!icc,*'`                          → smaže EXIF/IPTC/XMP, ICC nechá
  - `+set comment`                               → -comment ''
  - `-contrast-stretch Č%xB%`                    → -level z histogramu (volba --kontrast)
  - `-splice WxH` (s -gravity)                   → -extent o pruh větší s opačnou gravitací
  - `-annotate +X+Y text`                        → -draw "text X,Y 'text'"
  - `obr -geometry +X+Y -composite`             → -draw "image Over X,Y 0,0 'obr'" (skládání dlaždic)
Ostatní předá `gm convert` beze změny.
"""
import os, re, shutil, subprocess, sys, tempfile

GM = shutil.which("gm", path=os.environ.get("PATH", "") + os.pathsep + "/opt/homebrew/bin:/usr/local/bin") or "gm"


def composite(args):
    """`… obr -geometry +X+Y -composite` (GM convert ho nemá) → `-draw "image Over X,Y 0,0 'obr'"`."""
    if "-composite" not in args:
        return args
    out, i = [], 0
    while i < len(args):
        if i + 3 < len(args) and args[i + 1] == "-geometry" and args[i + 3] == "-composite":
            m = re.match(r"([+-]\d+)([+-]\d+)$", args[i + 2])
            x, y = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
            f = args[i].replace("\\", "\\\\").replace("'", "\\'")
            out += ["-draw", f"image Over {x},{y} 0,0 '{f}'"]
            i += 4
            continue
        out.append(args[i])
        i += 1
    return out


def fix(args):
    out, i = [], 0
    while i < len(args):
        a = args[i]
        if a == "-crop" and i + 1 < len(args):
            out += ["-crop", re.sub(r"^100%x", "999999x", args[i + 1])]
            i += 2
            continue
        if a == "+profile" and i + 1 < len(args) and args[i + 1].startswith("!"):
            for p in ("exif", "iptc", "xmp", "8bim"):
                out += ["+profile", p]
            i += 2
            continue
        if a == "-annotate" and i + 2 < len(args):   # GM: -draw "text X,Y 'str'" (respektuje -gravity)
            m = re.match(r"([+-]\d+)([+-]\d+)$", args[i + 1])
            x, y = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
            txt = args[i + 2].replace("\\", "\\\\").replace("'", "\\'")
            out += ["-draw", f"text {x},{y} '{txt}'"]
            i += 3
            continue
        if a == "+set" and i + 1 < len(args) and args[i + 1] == "comment":
            out += ["-comment", ""]
            i += 2
            continue
        out.append(a)
        i += 1
    return out


OPPOSITE = {"West": "East", "East": "West", "North": "South", "South": "North"}


def splice(args, tmp):
    """`-splice WxH` (GM ho nemá): spočítá rozměr obrazu před přepínačem a nahradí ho
    `-gravity <opačná> -extent (w+W)x(h+H) -gravity <původní>` – přidá pruh na stranu podle -gravity."""
    while "-splice" in args:
        i = args.index("-splice")
        m = re.match(r"(\d+)x(\d+)", args[i + 1])
        sw, sh = int(m.group(1)), int(m.group(2))
        grav = "West"
        for j in range(i - 1, -1, -1):
            if args[j] == "-gravity":
                grav = args[j + 1]
                break
        part = os.path.join(tmp, f"splice{i}.miff")
        if subprocess.run([GM, "convert", *fix(args[:i]), part]).returncode:
            return args
        wh = subprocess.run([GM, "identify", "-format", "%w %h", part], capture_output=True, text=True).stdout.split()
        w, h = int(wh[0]), int(wh[1])
        args = args[:i] + ["-gravity", OPPOSITE.get(grav, "Center"), "-extent", f"{w + sw}x{h + sh}",
                           "-gravity", grav] + args[i + 2:]
    return args


def info(args):
    fmt = args[args.index("-format") + 1]
    src = next(a for a in args[:-1] if not a.startswith(("-", "+")) and a != fmt)
    if "-auto-orient" in args:   # rozměry po otočení podle EXIF
        p1 = subprocess.Popen([GM, "convert", src, "-auto-orient", "miff:-"], stdout=subprocess.PIPE)
        r = subprocess.run([GM, "identify", "-format", fmt, "miff:-"], stdin=p1.stdout,
                           capture_output=True, text=True)
        p1.wait()
    else:
        r = subprocess.run([GM, "identify", "-format", fmt, src], capture_output=True, text=True)
    sys.stdout.write(r.stdout.rstrip("\n"))
    sys.stderr.write(r.stderr)
    return r.returncode


def stretch(args, tmp):
    """`-contrast-stretch Č%xB%` (GM ho nemá): obraz před přepínačem do MIFF, z histogramu zmenšené kopie
    spočítá prahy (Č % nejtmavších → černá, B % nejsvětlejších → bílá) a nahradí ho `-level`."""
    i = args.index("-contrast-stretch")
    m = re.match(r"([\d.]+)%?(?:x([\d.]+)%?)?$", args[i + 1])
    lo_p, hi_p = float(m.group(1)), float(m.group(2) or m.group(1))
    part = os.path.join(tmp, "stretch.miff")
    r = subprocess.run([GM, "convert", *fix(args[:i]), part])
    if r.returncode:
        return None
    px = subprocess.run([GM, "convert", part, "-resize", "600x600>", "-colorspace", "Gray", "-depth", "8", "gray:-"],
                        capture_output=True).stdout
    if not px:
        return None
    hist = [0] * 256
    for b in px:
        hist[b] += 1
    n, acc, lo, hi = len(px), 0, 0, 255
    for v in range(256):
        acc += hist[v]
        if acc > n * lo_p / 100:
            lo = v
            break
    acc = 0
    for v in range(255, -1, -1):
        acc += hist[v]
        if acc > n * hi_p / 100:
            hi = v
            break
    if hi <= lo:
        hi = min(255, lo + 1)
    return [part, "-level", f"{lo / 2.55:.1f}%,1.0,{hi / 2.55:.1f}%", *args[i + 2:]]


def main(args):
    args = composite(args)
    if "-contrast-stretch" in args and "(" not in args:
        with tempfile.TemporaryDirectory(prefix="magick_gm_") as tmp:
            rest = stretch(args, tmp)
            if rest is None:
                return 1
            return subprocess.run([GM, "convert", *fix(rest)]).returncode
    if args and args[0] in ("-version", "--version"):
        return subprocess.run([GM, "version"]).returncode
    if args and args[-1] == "info:":
        return info(args)
    with tempfile.TemporaryDirectory(prefix="magick_gm_") as tmp:
        flat, n, i = [], 0, 0
        while i < len(args):
            if args[i] == "(":
                j = args.index(")", i)
                part = os.path.join(tmp, f"p{n}.miff")
                n += 1
                r = subprocess.run([GM, "convert", *fix(splice(args[i + 1:j], tmp)), part])
                if r.returncode:
                    return r.returncode
                flat.append(part)
                i = j + 1
            else:
                flat.append(args[i])
                i += 1
        return subprocess.run([GM, "convert", *fix(splice(flat, tmp))]).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
