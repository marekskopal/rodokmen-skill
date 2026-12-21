#!/usr/bin/env python3
"""Hledání v plném textu digitálních knihoven Kramerius (noviny, ročenky, adresáře) a čtení OCR stránky.

Použití:
  kramerius.py 'DOTAZ' [počet] [--knihovna nkp|mzk|cdk] [--v-dile <uuid díla>] [--verejna]
      hledá v OCR stránek; DOTAZ je dotaz Solr nad polem text_ocr, např.
      kramerius.py 'text_ocr:"Jan Novák" AND datum_begin:[1860 TO 1920]'            (NK ČR, API v5)
      kramerius.py 'text_ocr:(Novák)' --knihovna mzk --v-dile uuid:…               (MZK, jen v jednom díle)
      kramerius.py 'text_ocr:"Jan Novák"' --knihovna cdk                           (Česká digitální knihovna)
      nkp = Národní knihovna (výchozí, API v5; roky: datum_begin), mzk = Moravská zemská knihovna (adresáře Brna,
      moravské noviny), cdk = Česká digitální knihovna (souhrn knihoven) – obě API v7 (roky: date.min, date.max)
  kramerius.py ocr <uuid stránky> [--knihovna mzk|cdk|nkp]
      vypíše OCR text jedné stránky (i u děl „private“, kde hledání úryvky nevrací – u některých je ale 403)

Ukáže i neveřejná díla a označí je NEVEŘEJNÉ (úryvek je stopa, celý text server obvykle nevydá).
--verejna = jen veřejně přístupná díla. Úryvky (zvýraznění) API v7 vrací jen u veřejných děl; diakritiku piš normálně, nástroj ji zakóduje.
Díla jen pro přihlášené (DNNT) nástroj nepřečte – ať je uživatel otevře v prohlížeči (reference/portaly.md → Noviny).
Dotazy jdou přes brzdu tools/slusne.py.
"""
import json, re, sys, urllib.error, urllib.parse, urllib.request
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import slusne  # noqa: E402 – brzda proti zablokování archivem (společný limit dotazů, tools/slusne.py)
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
    sys.exit(__doc__.strip())

V7 = {"mzk": "https://api.kramerius.mzk.cz/search/api/client/v7.0",
      "cdk": "https://api.ceskadigitalniknihovna.cz/search/api/client/v7.0"}
NKP = "https://kramerius5.nkp.cz/search/api/v5.0"


def get(url, text=False):
    req = urllib.request.Request(url, headers={"User-Agent": "rodokmen-skill", "Accept": "text/plain" if text else "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            data = r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        sys.exit(f"Kramerius vrátil HTTP {e.code}" + (" – dílo je jen pro přihlášené (otevři ho v prohlížeči)"
                                                       if e.code in (401, 403) else ""))
    return data if text else json.loads(data)


def volba(args, jmeno, vychozi=None):
    if jmeno in args:
        i = args.index(jmeno)
        if i + 1 >= len(args):
            sys.exit(f"{jmeno} potřebuje hodnotu")
        hodnota = args[i + 1]
        del args[i:i + 2]
        return hodnota
    return vychozi


def main():
    args = sys.argv[1:]
    knihovna = volba(args, "--knihovna", "nkp")
    dilo = volba(args, "--v-dile")
    verejne = "--verejna" in args or "--verejne" in args   # --verejne = starší jméno ve forku
    args = [a for a in args if a not in ("--verejna", "--verejne")]
    if any(a.startswith("--") for a in args):   # překlep ve volbě nesmí tiše hledat jinak
        sys.exit(__doc__.strip())
    if knihovna not in ("nkp", *V7):
        sys.exit("--knihovna je nkp, mzk nebo cdk")
    if args[:1] == ["ocr"]:
        if len(args) != 2 or not args[1].startswith("uuid:"):
            sys.exit("Použití: kramerius.py ocr <uuid:… stránky> [--knihovna mzk|cdk|nkp]")
        url = (f"{NKP}/item/{args[1]}/streams/TEXT_OCR" if knihovna == "nkp"
               else f"{V7[knihovna]}/items/{urllib.parse.quote(args[1])}/ocr/text")
        print(get(url, text=True))
        return
    if not args or len(args) > 2:
        sys.exit(__doc__.strip())
    q, rows = args[0], args[1] if len(args) > 1 else "30"
    if not re.fullmatch(r"\d+", rows):
        sys.exit("počet výsledků musí být číslo")
    if knihovna == "nkp":
        fq = (f' AND root_pid:"{dilo}"' if dilo else "") + (' AND dostupnost:public' if verejne else "")
        p = {"q": f"({q}) AND fedora.model:page" + fq, "fl": "PID,root_title,root_pid,datum_str,details,dostupnost",
             "rows": rows, "wt": "json", "hl": "true", "hl.fl": "text_ocr", "hl.fragsize": "250"}
        d = get(f"{NKP}/search?" + urllib.parse.urlencode(p))
        pole = ("PID", "root_title", "datum_str", "dostupnost")
    else:
        # API v7: hl.fragsize nejvýš 120 a hl.snippets × hl.fragsize nejvýš 300 – jinak odpověď bez „response“
        p = [("q", q), ("fq", "model:page"), ("fl", "pid,root.title,root.pid,date.str,accessibility,page.number"),
             ("rows", rows), ("hl", "true"), ("hl.fl", "text_ocr"), ("hl.fragsize", "120"), ("hl.snippets", "2")]
        if dilo:
            p.append(("fq", f'root.pid:"{dilo}"'))
        if verejne:   # jako filtr, ne v dotazu – jinak se ztratí úryvky
            p.append(("fq", "accessibility:public"))
        d = get(f"{V7[knihovna]}/search?" + urllib.parse.urlencode(p))
        pole = ("pid", "root.title", "date.str", "accessibility")
    if "response" not in d:
        sys.exit(f"Kramerius odpověď bez výsledků: {str(d)[:300]}")
    print("nalezeno", d["response"]["numFound"])
    hl = {k.split("!")[-1]: v for k, v in d.get("highlighting", {}).items()}   # v7: klíč „root!stránka“
    pid, titul, datum, pristup = pole
    for x in d["response"]["docs"]:
        h = " | ".join(hl.get(x[pid], {}).get("text_ocr", []))[:400].replace("\n", " ")
        det = x.get("details")
        det = " ".join(str(v).split("##")[0].strip() for v in det) if isinstance(det, list) else det
        strana = det or (f"str. {x['page.number']}" if x.get("page.number") else "")
        print("-", x.get(datum), "|", str(x.get(titul))[:60], "|", strana, "|", x[pid], "|",
              "public" if x.get(pristup) == "public" else f"NEVEŘEJNÉ ({x.get(pristup)})")
        if h:
            print("   ", h)


if __name__ == "__main__":
    main()
