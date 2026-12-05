"""Radar des opportunités IT - collecte hebdomadaire via Apify (Indeed + HelloWork).

Usage : APIFY_TOKEN=... python3 collect.py raw.json hellowork.json [weekly|full]
  weekly : annonces des 7 derniers jours (les précédentes sont conservées par process.py)
  full   : Indeed 14 jours, HelloWork 1 mois (premier passage ou rattrapage)

Le script s'adapte au crédit Apify restant : il répartit ce qui reste sur les lundis du cycle de
facturation, sert Indeed d'abord (dix fois moins cher par annonce), puis HelloWork avec le solde.
S'il ne reste presque rien, la page est quand même mise à jour avec Indeed seul.
Réglages par variables d'environnement :
  RADAR_BUDGET_USD : dépense maximale par passage (2 $ par défaut ; un passage hebdomadaire coûte environ 1,15 $),
                     pour garder le reste du crédit Apify pour d'autres recherches ;
  INDEED_LIMIT, HW_LIMIT : annonces maximum par mot-clé.
"""
import json, os, sys, time, datetime as dt, urllib.request

T = os.environ["APIFY_TOKEN"]
RAW, HW = sys.argv[1], sys.argv[2]
MODE = sys.argv[3] if len(sys.argv) > 3 else "weekly"
KW = ["technicien support informatique", "technicien helpdesk", "technicien de proximité informatique",
      "administrateur systèmes et réseaux", "technicien réseau", "ingénieur réseau", "administrateur linux",
      "analyste SOC", "ingénieur cybersécurité", "pentest", "ingénieur cloud", "devops", "alternance technicien informatique"]
WANT_IN = int(os.environ.get("INDEED_LIMIT", 500))
WANT_HW = int(os.environ.get("HW_LIMIT", 200))
BUDGET = float(os.environ.get("RADAR_BUDGET_USD", 2))
PRICE_IN, PRICE_HW, START = 0.0001, 0.00113, 0.002   # dollars par annonce et par lancement (tarifs Apify, déc. 2026)
N = len(KW)


def api(method, path, body=None):
    req = urllib.request.Request(f"https://api.apify.com/v2{path}{'&' if '?' in path else '?'}token={T}",
                                 data=json.dumps(body).encode() if body is not None else None, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


def credit():
    """Crédit restant sur le cycle et nombre de passages (lundis) encore à financer, celui-ci compris."""
    try:
        d = api("GET", "/users/me/limits")["data"]
        left = d["limits"]["maxMonthlyUsageUsd"] - d["current"]["monthlyUsageUsd"]
        end = dt.datetime.fromisoformat(d["monthlyUsageCycle"]["endAt"].replace("Z", "+00:00")).date()
        day, runs = dt.date.today() + dt.timedelta(days=1), 1
        while day <= end:
            runs += day.weekday() == 0
            day += dt.timedelta(days=1)
        return left, runs
    except Exception as e:
        print("Crédit Apify illisible, plafonds prudents :", e)
        return 1.0, 1


def run_all(jobs, parallel=4):
    pending, live, done = list(jobs), {}, {}
    while pending or live:
        for key, rid in list(live.items()):
            r = api("GET", f"/actor-runs/{rid}")["data"]
            if r["status"] in ("SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"):
                done[key] = r; del live[key]
                print(" ", key[0], key[1], r["status"], round(r.get("usageTotalUsd") or 0, 3), "$", flush=True)
        while pending and len(live) < parallel:
            src, kw, actor, inp = pending.pop(0)
            live[(src, kw)] = api("POST", f"/acts/{actor}/runs", inp)["data"]["id"]
        if pending or live:
            time.sleep(20)
    return done


def items(run):
    out, off = [], 0
    while True:
        chunk = api("GET", f"/datasets/{run['defaultDatasetId']}/items?clean=true&format=json&limit=1000&offset={off}")
        out += chunk; off += len(chunk)
        if len(chunk) < 1000:
            return out


left, runs = credit()
per_run = min(BUDGET, left / runs * 0.9)
print(f"Crédit Apify restant : {left:.2f} $ sur le cycle ({runs} passage(s) à financer). Budget de ce passage : {per_run:.2f} $.")
lim_in = min(WANT_IN, int((per_run * 0.6 - N * START) / (N * PRICE_IN)))
if lim_in < 40:
    sys.exit("Crédit Apify insuffisant pour une collecte utile. Passez au forfait Starter ou attendez le prochain cycle.")
done = run_all([("indeed", k, "valig~indeed-jobs-scraper",
                 {"country": "fr", "title": k, "limit": lim_in, "datePosted": "14" if MODE == "full" else "7"}) for k in KW])
spent = sum((r.get("usageTotalUsd") or 0) for r in done.values())
lim_hw = min(WANT_HW, int((per_run - spent) / (N * PRICE_HW)))
print(f"Indeed : {lim_in} annonces max par mot-clé, {spent:.2f} $ dépensés. HelloWork : {max(lim_hw, 0)} annonces max par mot-clé.")
if lim_hw >= 10:
    done.update(run_all([("hellowork", "*", "solidcode~hellowork-scraper",
                          {"searchQueries": KW, "maxResults": lim_hw, "datePosted": "1m" if MODE == "full" else "1w",
                           "includeJobDetails": True})]))
else:
    print("HelloWork ignoré cette semaine : crédit insuffisant. La page est mise à jour avec Indeed seul.")

out, seen = {"indeed": [], "hellowork": []}, set()
for (src, kw), r in done.items():
    if r["status"] != "SUCCEEDED":
        continue
    for it in items(r):
        k = (src, it.get("key") or it.get("jobId"))
        if k not in seen:
            seen.add(k); out[src].append(it)
json.dump({"indeed": out["indeed"]}, open(RAW, "w"), ensure_ascii=False)
json.dump(out["hellowork"], open(HW, "w"), ensure_ascii=False)
total = sum((r.get("usageTotalUsd") or 0) for r in done.values())
print({k: len(v) for k, v in out.items()}, f"| coût du passage : {total:.2f} $")
if not out["indeed"] and not out["hellowork"]:
    sys.exit("Aucune annonce collectée : la page n'est pas modifiée.")
