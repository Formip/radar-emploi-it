"""Radar des opportunités IT - e-mail hebdomadaire généré à partir des données de la semaine.

Usage : python3 email.py offers.json history.json sortie.html
Variable d'environnement RADAR_URL : adresse publique du radar (par défaut la page Thinkific formip.com/pages/opportunites-it).

Produit une page d'aperçu (objets proposés + e-mail mis en forme + version texte) à copier dans l'outil d'envoi.
L'indice d'opportunité reprend la formule de la page (scripts/app.js, fonction scoreOf) : gardez les deux alignées.
"""
import json, os, sys, html, datetime as dt
from collections import Counter

OFFERS, HIST, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
RADAR = os.environ.get("RADAR_URL", "https://www.formip.com/pages/opportunites-it")
CALL = "https://www.formip.com/pages/reservation-d-appel"
CATS = {"support": "Support & proximité", "reseau": "Systèmes & réseaux", "cyber": "Cybersécurité", "cloud": "Cloud & DevOps"}
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
TIPS = [
    ("Postulez dans les 72 heures", "Les premières candidatures sont souvent les premières lues. Dans le radar, filtrez sur « Moins de 7 jours » et traitez d'abord les annonces marquées « Nouveau »."),
    ("Reprenez les mots de l'annonce", "Les logiciels de tri cherchent l'intitulé exact, les outils et les certifications cités. Recopiez-les dans votre CV quand ils correspondent à ce que vous avez réellement fait."),
    ("Relancez au bout de 7 jours", "Une relance courte et polie remet votre candidature en haut de la pile. Dans le radar, votre sélection vous signale les candidatures à relancer."),
    ("Demandez la fourchette de salaire", "Cette semaine, {nosal} % des annonces n'affichent pas leur salaire. Poser la question dès le premier échange est normal et vous évite des entretiens inutiles."),
    ("Montrez vos labs", "Sans expérience, ce sont vos réalisations qui parlent : un lab réseau documenté, un serveur monté chez vous, une certification en cours avec sa date d'examen."),
    ("Appelez l'agence le jour même", "Beaucoup d'annonces de support passent par des sociétés de services et des agences d'intérim. Un appel le jour de votre candidature vous sort du lot."),
    ("Préparez deux phrases en anglais", "Cette semaine, {anglais} % des annonces demandent l'anglais. Deux phrases de présentation bien préparées suffisent souvent à passer le premier filtre."),
    ("Cinq candidatures soignées plutôt que cinquante", "Choisissez cinq opportunités par semaine dans votre sélection et adaptez votre CV à chacune : vous augmentez vos chances de réponse."),
]

data = json.load(open(OFFERS, encoding="utf-8"))
O = data["offers"]
try:
    hist = json.load(open(HIST, encoding="utf-8"))
except Exception:
    hist = []
day = dt.date.fromisoformat(data["generated"])
week = day.isocalendar()[1]
fr = lambda n: f"{n:,}".replace(",", " ")
ke = lambda v: (f"{v / 1000:.1f}".rstrip("0").rstrip(".").replace(".", ",") + " k€") if v else "n. c."
esc = html.escape
utm = f"utm_source=newsletter&utm_medium=email&utm_campaign=radar-{day.year}-s{week:02d}"
radar = RADAR + ("&" if "?" in RADAR else "?") + utm


def median(v):
    s = sorted(v); n = len(s)
    return None if not n else (s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2)


for o in O:
    o["a"] = max(0, (day - dt.date.fromisoformat(o["p"])).days)
    o["m"] = (o["lo"] + o["hi"]) / 2 if o["lo"] else None
    o["st"] = bool(o["lo"] and o["w"] and o["ct"] not in ("Alternance", "Stage"))
Q = {}
for k in CATS:
    v = sorted(o["m"] for o in O if o["k"] == k and o["st"])
    Q[k] = (v[int(.25 * (len(v) - 1))], median(v), v[int(.75 * (len(v) - 1))], len(v)) if v else (None, None, None, 0)


def score(o):
    a = o["a"]
    f = 30 if a <= 1 else 26 if a <= 3 else 20 if a <= 7 else 12 if a <= 14 else 6 if a <= 21 else 2
    s1 = 15 if o["lo"] else 10 if o["tj"] else 0
    q = Q[o["k"]]
    if o["st"] and q[3] >= 8:
        s2 = 20 if o["m"] >= q[2] else 14 if o["m"] >= q[1] else 8 if o["m"] >= q[0] else 3
    else:
        s2 = 8 if (o["lo"] or o["tj"]) else 0
    c = {"CDI": 15, "Fonction publique": 13, "Alternance": 12, "CDD": 9, "Freelance": 9, "Intérim": 7, "Stage": 6}.get(o["ct"], 5)
    n = len(o["sk"]); p = 10 if n >= 5 else 7 if n >= 3 else 4 if n >= 1 else 0
    return f + s1 + s2 + c + p + (4 if o["r"] else 0) + (3 if o["ce"] else 0) + (3 if o["j"] else 0)


for o in O:
    o["sc"] = score(o)

total, new7 = len(O), sum(1 for o in O if o["a"] <= 7)
sal_pct = round(100 * sum(1 for o in O if o["lo"] or o["tj"]) / max(1, total))
cert_pct = round(100 * sum(1 for o in O if o["ce"]) / max(1, total))
junior = sum(1 for o in O if o["j"])
gems = sum(1 for o in O if o["sc"] >= 80)
certs = Counter(c for o in O for c in o["ce"]).most_common(3)
deps = Counter((o["v"] if False else o["d"]) for o in O if o["d"]).most_common(5)
dep_names = {}
try:
    mp = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "map.json"), encoding="utf-8"))
    dep_names = {k: v[0] for k, v in mp.items()}
except Exception:
    pass
delta = ""
prev = [h for h in hist if h.get("date") < data["generated"]]
if prev and prev[-1].get("total"):
    d = round(100 * (total - prev[-1]["total"]) / prev[-1]["total"])
    delta = f" ({'+' if d >= 0 else ''}{d} % en une semaine)"

# cinq pépites : les meilleurs indices de la semaine, deux par métier au plus, une par entreprise, salaire affiché
picks, per_cat, seen_co = [], Counter(), set()
for o in sorted([o for o in O if o["a"] <= 7 and o["lo"] and o["ct"] in ("CDI", "CDD", "Alternance", "Fonction publique")],
                key=lambda o: (-o["sc"], o["a"])):
    if per_cat[o["k"]] >= 2 or o["c"] in seen_co or o["c"] == "Entreprise confidentielle":
        continue
    picks.append(o); per_cat[o["k"]] += 1; seen_co.add(o["c"])
    if len(picks) == 5:
        break
tip_t, tip_b = TIPS[week % len(TIPS)]
tip_b = tip_b.format(nosal=100 - sal_pct, anglais=round(100 * sum(1 for o in O if "Anglais" in o["rq"]) / max(1, total)))
top_by_cat = []
for k, name in CATS.items():
    c = Counter(x for o in O if o["k"] == k for x in o["ce"]).most_common(1)
    if c and c[0][1] >= 5:
        top_by_cat.append(f"{name} : {c[0][0]} ({c[0][1]})")
date_fr = f"{day.day} {MOIS[day.month - 1]} {day.year}"
subjects = [
    f"{fr(new7)} nouvelles opportunités IT cette semaine",
    f"Radar IT du {day.day} {MOIS[day.month - 1]} : {fr(total)} opportunités, {fr(gems)} pépites",
    "Support, réseau, cyber, cloud : où sont les opportunités cette semaine",
]
preheader = "Les chiffres du marché, cinq pépites à saisir et un conseil pour postuler."

rows = "".join(
    f'<tr><td style="padding:8px 10px;border-bottom:1px solid #E2E5E8">{CATS[k]}</td>'
    f'<td style="padding:8px 10px;border-bottom:1px solid #E2E5E8;text-align:right"><b>{fr(sum(1 for o in O if o["k"] == k))}</b></td>'
    f'<td style="padding:8px 10px;border-bottom:1px solid #E2E5E8;text-align:right">{ke(Q[k][1])}</td></tr>' for k in CATS)
# section premium : Suisse romande et Luxembourg (trois offres les plus récentes, en français de préférence)
I = [o for o in data.get("intl", []) if (day - dt.date.fromisoformat(o["p"])).days <= 30]
n_ch, n_lu = sum(1 for o in I if o["co"] == "CH"), sum(1 for o in I if o["co"] == "LU")
ip = sorted([o for o in I if not ({"Anglais", "Allemand"} & set(o["rq"]))], key=lambda o: o["p"], reverse=True)[:3] or sorted(I, key=lambda o: o["p"], reverse=True)[:3]
PAYS = {"CH": "Suisse", "LU": "Luxembourg"}
prem_url = RADAR + ("&" if "?" in RADAR else "?") + utm + "#suisse-luxembourg"
prem_html = (f'<h2 style="font-size:20px;margin:26px 0 8px">Premium : Suisse romande et Luxembourg</h2>'
             f'<p>{fr(n_ch)} opportunités IT en Suisse romande et {fr(n_lu)} au Luxembourg cette semaine, là où l\'informatique paie parmi les mieux d\'Europe. Trois à regarder :</p><ul>'
             + "".join(f'<li><a href="{esc(o["u"])}" style="color:#0C7699">{esc(o["t"])}</a> · {esc(o["c"])}, {esc(o["v"] or PAYS[o["co"]])} ({PAYS[o["co"]]})</li>' for o in ip)
             + f'</ul><p><a href="{esc(prem_url)}" style="color:#0C7699;font-weight:700">Voir toute la section premium</a></p>') if I else ""

pick_html = "".join(
    f'<p style="margin:0 0 14px"><b>{esc(o["t"])}</b><br>{esc(o["c"])}, {esc(o["v"])} · {esc(o["ct"])} · {ke(o["lo"])}'
    f'{" à " + ke(o["hi"]) if o["hi"] != o["lo"] else ""} brut par an<br>'
    f'<a href="{esc(o["u"])}" style="color:#0C7699">Voir l\'annonce</a> · indice d\'opportunité {o["sc"]}/100</p>' for o in picks)
dep_txt = ", ".join(f"{dep_names.get(d, d)} ({fr(n)})" for d, n in deps)
cert_txt = (f"{cert_pct} % des annonces citent une certification. La plus citée cette semaine : <b>{esc(certs[0][0])}</b> ({certs[0][1]} annonces)"
            + (f", devant {esc(certs[1][0])} et {esc(certs[2][0])}." if len(certs) >= 3 else ".")
            + (" Par métier : " + esc(" · ".join(top_by_cat)) + "." if top_by_cat else "")) if certs else ""
body = f"""<p>Bonjour,</p>
<p>La chance, ça se provoque. Voici ce que le Radar des opportunités IT a relevé pour vous cette semaine.</p>
<h2 style="font-size:20px;margin:26px 0 8px">Les chiffres de la semaine</h2>
<p><b>{fr(total)} opportunités actives</b> en France{delta}, dont <b>{fr(new7)} publiées ces 7 derniers jours</b>. {sal_pct} % affichent leur salaire, {fr(junior)} sont ouvertes aux débutants.</p>
<table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;border-collapse:collapse;font-size:15px;margin:10px 0 6px">
<tr><th style="text-align:left;padding:8px 10px;border-bottom:2px solid #15202B">Métier</th><th style="text-align:right;padding:8px 10px;border-bottom:2px solid #15202B">Opportunités</th><th style="text-align:right;padding:8px 10px;border-bottom:2px solid #15202B">Salaire médian affiché</th></tr>{rows}</table>
<p style="color:#5C6B7A;font-size:13px">Salaire brut annuel, calculé sur les annonces qui l'affichent, hors alternance et stages.</p>
<p>Les départements qui recrutent le plus : {dep_txt}.</p>
{f'<h2 style="font-size:20px;margin:26px 0 8px">Le chiffre à retenir</h2><p>{cert_txt}</p>' if cert_txt else ''}
<h2 style="font-size:20px;margin:26px 0 8px">Cinq pépites à saisir</h2>
<p style="color:#5C6B7A;font-size:13px">Les meilleurs indices d'opportunité de la semaine : annonces récentes, salaire affiché, contrat stable.</p>
{pick_html}
<p style="margin:24px 0"><a href="{esc(radar)}" style="background:#0F87B0;color:#ffffff;text-decoration:none;font-weight:700;padding:12px 20px;border-radius:10px;display:inline-block">Ouvrir le radar et choisir ma région</a></p>
{prem_html}<h2 style="font-size:20px;margin:26px 0 8px">Le conseil de la semaine : {esc(tip_t.lower())}</h2>
<p>{esc(tip_b)}</p>
<p>À lundi prochain,<br>Damien, Formip</p>
<p style="color:#5C6B7A;font-size:14px">P.-S. Une certification revient dans les annonces qui vous intéressent ? <a href="{CALL}?{utm}" style="color:#0C7699">Faites le point sur votre projet avec un conseiller</a>.</p>"""

text = (f"Bonjour,\n\nLa chance, ça se provoque. Voici ce que le Radar des opportunités IT a relevé pour vous cette semaine.\n\n"
        f"LES CHIFFRES DE LA SEMAINE\n{fr(total)} opportunités actives en France{delta}, dont {fr(new7)} publiées ces 7 derniers jours. "
        f"{sal_pct} % affichent leur salaire, {fr(junior)} sont ouvertes aux débutants.\n"
        + "".join(f"- {CATS[k]} : {fr(sum(1 for o in O if o['k'] == k))} opportunités, salaire médian affiché {ke(Q[k][1])}\n" for k in CATS)
        + f"Les départements qui recrutent le plus : {dep_txt}.\n\n"
        + (f"LE CHIFFRE À RETENIR\n{cert_pct} % des annonces citent une certification. La plus citée : {certs[0][0]} ({certs[0][1]} annonces)."
           + (" Par métier : " + " · ".join(top_by_cat) + "." if top_by_cat else "") + "\n\n" if certs else "")
        + "CINQ PÉPITES À SAISIR\n"
        + "".join(f"- {o['t']} · {o['c']}, {o['v']} · {o['ct']} · {ke(o['lo'])}{' à ' + ke(o['hi']) if o['hi'] != o['lo'] else ''} · {o['u']}\n" for o in picks)
        + f"\nOuvrir le radar : {radar}\n\n"
        + (f"PREMIUM : SUISSE ROMANDE ET LUXEMBOURG\n{fr(n_ch)} opportunités IT en Suisse romande et {fr(n_lu)} au Luxembourg cette semaine.\n"
           + "".join(f"- {o['t']} · {o['c']}, {o['v'] or PAYS[o['co']]} ({PAYS[o['co']]}) · {o['u']}\n" for o in ip) + f"Toute la section : {prem_url}\n\n" if I else "")
        + f"LE CONSEIL DE LA SEMAINE : {tip_t.upper()}\n{tip_b}\n\nÀ lundi prochain,\nDamien, Formip\n")

page = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>E-mail du radar, semaine du {date_fr}</title>
<style>body{{margin:0;background:#F4F4F1;color:#15202B;font:16px/1.6 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}}
.w{{max-width:700px;margin:0 auto;padding:24px 16px 60px}}.box{{background:#fff;border:1px solid #E2E5E8;border-radius:14px;padding:18px 22px;margin:14px 0}}
h1{{font-size:24px;margin:0 0 4px}}.h{{font-size:12px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:#5C6B7A;margin:0 0 6px}}
ol{{margin:0;padding-left:20px}}pre{{white-space:pre-wrap;font:13px/1.5 ui-monospace,Menlo,monospace;margin:0}}.mail{{font-size:16px}}.mail p{{margin:0 0 12px}}</style></head>
<body><div class="w"><h1>E-mail du radar, semaine du {date_fr}</h1><p style="color:#5C6B7A;margin:0">Généré automatiquement à partir des données de la semaine. Sélectionnez le contenu de l'e-mail, copiez, collez dans votre outil d'envoi.</p>
<div class="box"><p class="h">Objets proposés</p><ol>{''.join(f'<li>{esc(s)}</li>' for s in subjects)}</ol><p class="h" style="margin-top:12px">Pré-en-tête</p><p style="margin:0">{esc(preheader)}</p></div>
<div class="box mail" id="mail">{body}</div>
<div class="box"><p class="h">Version texte</p><pre>{esc(text)}</pre></div></div></body></html>"""
open(OUT, "w", encoding="utf-8").write(page)
json.dump({"date": data["generated"], "subjects": subjects, "preheader": preheader, "html": body, "text": text},
          open(os.path.splitext(OUT)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("E-mail généré :", subjects[0], "|", len(picks), "pépites |", OUT)
