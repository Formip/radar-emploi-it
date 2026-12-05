"""Radar des opportunités IT - assemblage.

Usage :
  python3 build.py docs/offers.json docs/                        -> docs/radar.js et docs/index.html
  python3 build.py docs/offers.json docs/ --inline apercu.html   -> en plus, une page autonome, données intégrées

Sources (à modifier) : scripts/radar.css, scripts/radar.html, scripts/app.js, scripts/index.html, data/map.json.
docs/radar.js est généré : il sert à la fois la page GitHub Pages et la page Thinkific (bloc HTML de 2 lignes).
"""
import html, json, os, re, shutil, sys, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
read = lambda p: open(p, encoding="utf-8").read()

offers_path, out = sys.argv[1], sys.argv[2]
inline = sys.argv[sys.argv.index("--inline") + 1] if "--inline" in sys.argv else None
os.makedirs(out, exist_ok=True)

data = json.loads(read(offers_path))
css, body, app, shell = (read(os.path.join(HERE, n)) for n in ("radar.css", "radar.html", "app.js", "index.html"))
mp = json.dumps(json.loads(read(os.path.join(ROOT, "data", "map.json"))), ensure_ascii=False, separators=(",", ":"))

js = ("/* Radar des opportunités IT (Formip). Fichier généré par scripts/build.py à partir de scripts/radar.css, "
      "scripts/radar.html et scripts/app.js : modifiez ces fichiers-là, pas celui-ci. */\n"
      "(function () {\n\"use strict\";\n"
      f"var CSS = {json.dumps(css, ensure_ascii=False)};\n"
      f"var HTML = {json.dumps(body, ensure_ascii=False)};\n"
      f"var MAP = {mp};\n"
      f"{app}}})();\n")

names = {"support": "support", "reseau": "systèmes et réseaux", "cyber": "cybersécurité", "cloud": "cloud et DevOps"}
cats = {}
for o in data["offers"]:
    cats[o["k"]] = cats.get(o["k"], 0) + 1
day = dt.date.fromisoformat(data["generated"])
mois = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"][day.month - 1]
fr = lambda n: f"{n:,}".replace(",", " ")
desc = (f"{fr(len(data['offers']))} opportunités IT en France au {day.day} {mois} {day.year}, triées et notées par Formip : "
        + ", ".join(f"{fr(cats.get(k, 0))} en {n}" for k, n in names.items())
        + ". Carte par département, salaires affichés, certifications citées, mise à jour chaque lundi.")
page = shell.replace("__DESC__", html.escape(desc, quote=True))

open(os.path.join(out, "radar.js"), "w", encoding="utf-8").write(js)
open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(
    page.replace("__SCRIPT__", f'<script src="radar.js?v={data["generated"].replace("-", "")}" charset="utf-8"></script>'))
dst = os.path.join(out, "offers.json")
if os.path.abspath(offers_path) != os.path.abspath(dst):
    shutil.copyfile(offers_path, dst)
# résumé léger (moins de 1 Ko) pour afficher les chiffres du radar ailleurs sur le site sans charger offers.json
age = lambda o: (day - dt.date.fromisoformat(o["p"])).days
intl = data.get("intl", [])
summary = dict(date=data["generated"], total=len(data["offers"]), new7=sum(1 for o in data["offers"] if age(o) <= 7),
               sal=sum(1 for o in data["offers"] if o.get("lo")), junior=sum(1 for o in data["offers"] if o.get("j")),
               cats={k: cats.get(k, 0) for k in names}, ch=sum(1 for o in intl if o.get("co") == "CH"),
               lu=sum(1 for o in intl if o.get("co") == "LU"))
json.dump(summary, open(os.path.join(out, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(f"radar.js {len(js.encode()) // 1024} Ko | offers.json {os.path.getsize(dst) // 1024} Ko | {desc}")

if inline:
    safe_data = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    safe_js = re.sub(r"</(script)", r"<\\/\1", js, flags=re.I)
    open(inline, "w", encoding="utf-8").write(
        page.replace("__SCRIPT__", f"<script>window.RADAR_DATA = {safe_data};</script>\n<script>{safe_js}</script>"))
    print("aperçu autonome :", inline, os.path.getsize(inline) // 1024, "Ko")
