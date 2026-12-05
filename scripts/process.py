"""Radar des opportunités IT - tri et analyse des annonces brutes (Indeed + HelloWork via Apify).

Usage : python3 process.py raw.json hellowork.json out.json [offres_precedentes.json] [history.json]

raw.json contient aussi, sous les clés « lu » et « ch », les annonces de la section premium (Luxembourg via Indeed,
Suisse romande via jobs.ch). Elles passent par les mêmes filtres mais sont écrites à part (clé « intl ») :
elles n'entrent ni dans les chiffres, ni dans la carte, ni dans l'historique de la France.

Ce que fait ce script, dans l'ordre :
  1. lit les annonces brutes des deux sources ;
  2. écarte : hors France, hors informatique, annonces d'écoles, doublons, plus de 30 jours ;
  3. classe chaque annonce dans un métier (support, réseau, cyber, cloud) ;
  4. relève contrat, salaire, expérience, télétravail, certifications, compétences, prérequis ;
  5. conserve les opportunités de la semaine précédente encore valables (collecte incrémentale) ;
  6. écrit les données de la page et une ligne d'historique hebdomadaire.
"""
import json, os, re, sys, unicodedata, datetime as dt
from collections import Counter

RAW, HW, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
PREV = sys.argv[4] if len(sys.argv) > 4 else None
HIST = sys.argv[5] if len(sys.argv) > 5 else None
TODAY = dt.datetime.now(dt.timezone.utc).date()
MAX_AGE = 30


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", s)


# ------------------------------------------------------------------ géographie
REGIONS = {
    "ARA": ("Auvergne-Rhône-Alpes", "01 03 07 15 26 38 42 43 63 69 73 74"),
    "BFC": ("Bourgogne-Franche-Comté", "21 25 39 58 70 71 89 90"),
    "BRE": ("Bretagne", "22 29 35 56"),
    "CVL": ("Centre-Val de Loire", "18 28 36 37 41 45"),
    "COR": ("Corse", "2A 2B"),
    "GES": ("Grand Est", "08 10 51 52 54 55 57 67 68 88"),
    "HDF": ("Hauts-de-France", "02 59 60 62 80"),
    "IDF": ("Île-de-France", "75 77 78 91 92 93 94 95"),
    "NOR": ("Normandie", "14 27 50 61 76"),
    "NAQ": ("Nouvelle-Aquitaine", "16 17 19 23 24 33 40 47 64 79 86 87"),
    "OCC": ("Occitanie", "09 11 12 30 31 32 34 46 48 65 66 81 82"),
    "PDL": ("Pays de la Loire", "44 49 53 72 85"),
    "PAC": ("Provence-Alpes-Côte d'Azur", "04 05 06 13 83 84"),
    "DOM": ("Outre-mer", "971 972 973 974 976"),
}
DEP2REG = {d: r for r, (_, ds) in REGIONS.items() for d in ds.split()}
REGNAME2CODE = {norm(n): r for r, (n, _) in REGIONS.items()}
ISO_DOM = {"GP": "971", "MQ": "972", "GF": "973", "RE": "974", "YT": "976"}
FOREIGN = re.compile(r"\b(monaco|luxembourg|belgique|suisse|maroc|canada|quebec|allemagne|espagne|tunisie|senegal|royaume-uni)\b")


def dept_from_cp(cp):
    cp = (cp or "").strip()
    if not re.fullmatch(r"\d{5}", cp):
        return None
    if cp.startswith("97"):
        return cp[:3]
    if cp.startswith("20"):
        return "2A" if int(cp) < 20200 else "2B"
    return cp[:2]


# ------------------------------------------------------------------ mise en forme des textes
SMALL = {"de", "du", "des", "la", "le", "les", "et", "en", "au", "aux", "sur", "pour", "par", "a", "d", "l", "of", "and"}
ACRO = {"SNCF", "RATP", "CNRS", "INRAE", "INSERM", "AFPA", "APHP", "CPAM", "URSSAF", "MAIF", "MACIF", "MGEN", "CHU", "CGI", "SII",
        "SCC", "EDF", "BNP", "LCL", "SFR", "AXA", "CEA", "CNES", "DGA", "SPIE", "ESN", "IBM", "NTT", "TDF", "RTE", "GRDF"}
ACRO_T = {"IT", "SI", "N0", "N1", "N2", "N3", "L1", "L2", "L3", "VIP", "SOC", "CDI", "CDD", "RH", "DSI", "RSSI", "ERP", "SAP", "WMS",
          "AWS", "GCP", "SRE", "IAM", "LAN", "WAN", "VOIP", "TOIP", "IDF", "PACA", "NOC", "CERT", "CSIRT", "GRC", "MCO", "MCS", "OT",
          "EDR", "XDR", "SIEM", "BTS", "SIO", "SISR", "PME", "ESN", "DEVOPS", "DEVSECOPS", "WIFI", "IP", "MOE", "MOA", "PMO", "API"}
SPECIAL = {"DEVOPS": "DevOps", "DEVSECOPS": "DevSecOps", "WIFI": "Wi-Fi"}


def is_caps(s):
    letters = [c for c in s if c.isalpha()]
    return len(letters) > 5 and sum(c.isupper() for c in letters) > 0.7 * len(letters)


def smart_company(name):
    name = re.sub(r"\s+", " ", (name or "").strip())
    if not is_caps(name):
        return name

    def one(w, first):
        core = re.sub(r"[^\w]", "", w)
        if core.upper() in ACRO or any(ch.isdigit() for ch in core):
            return w
        if core.lower() in SMALL and not first:
            return w.lower()
        if len(core) <= 3 and "'" not in w and "’" not in w:
            return w
        parts = re.split(r"(['’\-])", w)
        out = []
        for p in parts:
            if p in ("'", "’", "-"):
                out.append(p)
            elif len(p) == 1 and p.lower() in ("d", "l"):
                out.append(p.lower())
            elif len(p) <= 3 and p.upper() == p and len(parts) > 1 and p.lower() not in SMALL:
                out.append(p)
            else:
                out.append(p[:1].upper() + p[1:].lower())
        return "".join(out)

    return " ".join(one(w, i == 0) for i, w in enumerate(name.split(" ")))


HF = re.compile(r"[\(\[]?\s*\b(?:h\s*/\s*f|f\s*/\s*h|h\s*-\s*f|f\s*-\s*h|m\s*/\s*f|f\s*/\s*m|m\s*/\s*w)(?:\s*/\s*[xdn])?\b\s*[\)\]]?", re.I)


def clean_title(t):
    t = re.sub(r"\s+", " ", t or "").strip()
    t = re.sub(r"\(IT\)\s*/\s*Freelance", "", t, flags=re.I)
    t = HF.sub(" ", t)
    t = re.sub(r"\(\s*(?:h|f|x|d)\s*\)", " ", t, flags=re.I)
    t = re.sub(r"\[\s*\d{3,}\s*\]", " ", t)
    t = re.sub(r"\(\s*\)|\[\s*\]", " ", t)
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"^[\s\-–—|/,:·•]+|[\s\-–—|/,:·•]+$", "", t)
    t = re.sub(r"\s[\-–—|]\s[\-–—|]\s", " - ", t)
    if is_caps(t):
        out = []
        for w in t.split(" "):
            core = re.sub(r"[^\w]", "", w).upper()
            if core in SPECIAL:
                out.append(w.upper().replace(core, SPECIAL[core]))
            elif core in ACRO_T or any(ch.isdigit() for ch in core):
                out.append(w.upper())
            else:
                out.append(w.lower())
        t = " ".join(out)
        t = t[:1].upper() + t[1:]
    return t[:110].strip()


# ------------------------------------------------------------------ pertinence et métiers
ROLE_EX = re.compile(
    r"genie civil|\bbtp\b|travaux|chantier|electri|electro|hydrau|pneuma|\bcvc\b|chauffag|plomb|frigor|usinage|soudu|soudeu|"
    r"mecani|mecatron|optron|ascenseur|radar|\brf\b|radiofreq|\bradio\b|reseaux? mobiles?|satellite|avionique|\badas\b|robot|"
    r"sous vide|missile|sonar|chaleur|fuite|eau potable|assainissement|\bgaz\b|boucle locale|cuivre|fibre|ftth|raccordeur|"
    r"tireur de cable|monteur|biomedical|\bessais?\b|bureau d.etudes|\basic\b|\bfpga\b|verilog|\bvhdl\b|semi-?conducteur|"
    r"silicon|automatisme|automaticien|sprinkler|thermique|ventilation|\bivvq?\b|inertiel|securite passive|securite incendie|"
    r"ssiap|agent de securite|surete|gardiennage|\bhse\b|\bqse\b|commercial|vendeu|\bventes?\b|business developer|"
    r"account manager|avant-?vente|pre-?sales|ingenieur\S* d.affaires|charge\S* d.affaires|comptab|juridique|avocat|\brh\b|"
    r"ressources humaines|recruteu|talent acquisition|infirmi|cariste|developpeu|developer|developpement|software engineer|"
    r"ingenieur\S* logiciel|full[ -]?stack|front[ -]?end|back[ -]?end|data scien|data analyst|data engineer|machine learning|"
    r"product owner|product manager|scrum|business analyst|\bchef(fe)? de projets?|project manager|\bpmo\b|formateur|formatrice|"
    r"enseignant|professeur|administratif|rfid|imprim(eur|erie)|telephonie mobile|"
    r"technicien\S* de maintenance(?! informatique)|maintenance industrielle|\bsav\b|clientele|etat des lieux")
# secteurs : ne disqualifient que si le titre ne dit pas clairement qu'il s'agit d'informatique
SECTOR = re.compile(r"aeronaut|spatial|automobile|automotive|vehicule|ferroviaire|naval|industriel|embarque|laboratoire|medical|logistique|signalisation")
NEG_DESC = re.compile(
    r"eau potable|assainissement|canalisation|fuites?\b|reseaux? de chaleur|chauffage urbain|\bgaz\b|electricite|\bhta\b|"
    r"basse tension|haute tension|enedis|grdf|fibre optique|tirage de cable|genie civil|voirie|terrassement|hydraulique|"
    r"branchements?|compteurs? d.eau")
NET_ROLE = re.compile(r"(ingenieur\S*|administrat\S*|architecte|expert\S*|consultant\S*|responsable|tech ?lead) (\S+ ){0,2}?reseaux?")

CATS = [
    ("cyber", re.compile(
        r"cyber|securite (des )?(si\b|systemes d.information|informatique|reseau|operationnelle|cloud|it\b)|\bsoc\b|pentest|"
        r"test(eur)? d.intrusion|\brssi\b|\bcsirt\b|\bcert\b|(analyste|ingenieur\S*|consultant\S*|architecte|expert\S*|auditeur\S*) (en )?securite|"
        r"\bgrc\b|iso ?27001|\bsiem\b|threat|forensic|red team|blue team|securite it|ethical hack|\biam\b|\bedr\b|"
        r"information security|(it )?security (officer|engineer|analyst|operations|expert|consultant|architect|specialist)|"
        r"identity (and|&) access")),
    ("cloud", re.compile(
        r"cloud|devops|devsecops|\bsre\b|site reliability|kubernetes|openshift|platform engineer|ingenieur\S* plateforme|"
        r"azure|\baws\b|\bgcp\b|finops|terraform")),
    ("reseau", re.compile(
        r"reseau|network|systeme|system|infra|sysadmin|admin sys|linux|unix|windows server|ingenieur\S* (de )?production|"
        r"exploitation|telecom|voip|toip|virtualisation|vmware|datacenter|integrateur|architecte technique|stockage|"
        r"sauvegarde|middleware|\bnoc\b|supervision|telephonie ip")),
    ("support", re.compile(
        r"support|helpdesk|help ?desk|hotline|service ?desk|proximite|deploiement|poste de travail|assistance (informatique|utilisateurs)|"
        r"gestionnaire de parc|parc informatique|assistant\S* informatique|informaticien|technicien\S* (informatique|info\b|it\b|si\b|micro|bureautique)|"
        r"\bn[012]\b|niveau [12]|desktop|infogerance")),
]
# marqueurs sans ambiguïté dans le titre ; sinon la description doit prouver que c'est de l'informatique
STRONG_TITLE = re.compile(
    r"informatique|\bit\b|helpdesk|help ?desk|service ?desk|hotline|utilisateur|poste de travail|\bn[0-3]\b|niveau [123]|"
    r"sys\w* ?(et|&|/|,)? ?res(eaux?)?\b|reseaux? ?(et|&|/|,) ?(sys|secu|telecom)|linux|windows|unix|devops|devsecops|cloud|cyber|"
    r"pentest|virtualis|vmware|kubernetes|openshift|azure|\baws\b|\bgcp\b|d.information|\bsi\b|\bdsi\b|datacenter|"
    r"securite (informatique|des si\b|si\b|it\b|operationnelle|reseau|des systemes d)|firewall|fortinet|cisco|microsoft|"
    r"active directory|sysops|netdevops|\bsre\b|middleware|\bsiem\b|\bgrc\b|\brssi\b|\biam\b|\bedr\b|\bsoc\b|sysadmin|"
    r"system administrator|network (engineer|administrator)|\bnoc\b|wi-?fi|\blan\b|\bwan\b|sd-wan|voip|toip|terraform|finops|"
    r"support (de )?proximite|technicien\S* (de )?proximite|proximite vip|support vip|support (logiciel|applicatif)|"
    r"telecoms? ?(et|&) ?reseaux?|\bsic\b|infogerance|telephonie ip|\bipbx\b|information security|security officer|"
    r"identity (and|&) access|it security|systemadministrator|systemtechniker|informatiker")
IT_STRONG = [re.compile(p) for p in [
    r"active directory", r"windows server", r"windows 1[01]", r"office 365|microsoft 365|\bo365\b|\bm365\b", r"\bglpi\b", r"servicenow",
    r"\btickets?\b|ticketing", r"helpdesk|help desk|service desk", r"postes? de travail", r"parc informatique",
    r"prise en main a distance", r"support (aux )?utilisateurs?", r"\blinux\b", r"\bunix\b", r"vmware|hyper-v|virtualisation",
    r"\bserveurs?\b", r"sauvegardes?", r"tcp ?/ ?ip", r"\bvlan", r"\blan\b|\bwan\b", r"wi-?fi", r"\bswitch", r"routeurs?|routage",
    r"firewall|pare-feu", r"\bcisco\b", r"fortinet|fortigate", r"\bvpn\b", r"\bdns\b", r"\bdhcp\b", r"\bospf\b|\bbgp\b",
    r"\bazure\b", r"\baws\b", r"docker|kubernetes", r"ansible|terraform", r"powershell", r"\bbash\b", r"\bitil\b",
    r"systemes? d.information", r"datacenter", r"cybersecurite", r"\bsiem\b|\bedr\b|\bsoc\b", r"antivirus", r"messagerie|exchange",
    r"\bsccm\b|intune|\bmdm\b", r"imprimantes?", r"masteris", r"devops|ci ?/ ?cd|gitlab", r"infrastructures? (it|informatique|reseau|systeme)",
    r"administration (systeme|reseau)", r"supervision (reseau|systeme|des)|zabbix|nagios|centreon"]]
SOC_CHIP = re.compile(r"\basic\b|\bfpga\b|system on chip|soc design|verification|hardware|silicon")


def it_score(text):
    return sum(1 for rx in IT_STRONG if rx.search(text))


def classify(title, desc):
    t = norm(title)
    if ROLE_EX.search(t):
        return None
    cat = next((k for k, rx in CATS if rx.search(t)), None)
    if not cat:
        return None
    if cat == "cyber" and SOC_CHIP.search(t) and "cyber" not in t and "securite" not in t:
        return None
    if STRONG_TITLE.search(t):
        return cat
    d = norm(desc)
    score, neg = it_score(d), len(set(NEG_DESC.findall(d)))
    net = bool(NET_ROLE.search(t))
    if SECTOR.search(t):
        return cat if (net and score >= 4 and neg == 0) else None
    if neg >= 2 and score < 6:
        return None
    if net:
        return cat if (score >= 2 and neg == 0) or score >= 4 else None
    return cat if score >= 3 else None


SCHOOL_NAME = re.compile(
    r"\bcfa\b|academy|school|\becole\b|institut\b|campus|iscod|aurlom|\bstudi\b|redsup|nexa digital|mydigitalschool|\beemi\b|"
    r"\bafpa\b|\bepsi\b|enterprise professional services|\besgi\b|efrei|ipssi|aftec|doranco|\bm2i\b|openclassrooms|\bcesi\b|"
    r"esiea|epitech|supinfo|\bynov\b|hetic|estiam|\besic\b|\bgreta\b|pigier|ascencia|ensitech|guardia|ief2i|\bf2i\b|"
    r"sup de vinci|supdevinci|simplon|wild code|datascientest|jedha|ironhack|le wagon|human booster|\badrar\b|ecole 2600|"
    r"oteria|schola nova|\biris\b|\bitis\b|walter learning|skill and you|talis|\bip-?formation\b|formation\b")
SCHOOL_TEXT = re.compile(
    r"entreprises? partenaires?|notre reseau d.entreprises|frais de scolarite|nos (etudiants|apprenants)|"
    r"rejoignez (notre|la|nos) formation|poursui(vre|vez) (vos|tes) etudes")


# ------------------------------------------------------------------ contrat, expérience, télétravail
def contract(raw_ct, title, desc):
    c = norm(raw_ct); t = norm(title)
    if re.search(r"alternan|apprenti|professionnalisation", c) or re.search(r"alternan|apprenti", t):
        return "Alternance"
    if re.search(r"\bstage\b", c) or re.search(r"\bstage\b|stagiaire", t):
        return "Stage"
    if re.search(r"freelance|\(it\) ?/", t):
        return "Freelance"
    if "cdi" in c:
        return "CDI"
    if "cdd" in c or "saisonnier" in c:
        return "CDD"
    if "interim" in c:
        return "Intérim"
    if re.search(r"freelance|independant", c) or re.search(r"freelance|\(it\) ?/", t):
        return "Freelance"
    if "fonctionnaire" in c:
        return "Fonction publique"
    d = norm(desc[:900])
    for label, rx in (("CDI", r"\bcdi\b"), ("CDD", r"\bcdd\b"), ("Intérim", r"interim"), ("Freelance", r"freelance|portage salarial")):
        if re.search(rx, t) or re.search(r"(type de contrat|contrat)\s*:?\s*" + rx, d):
            return label
    m = re.search(r"\bcdi\b|\bcdd\b", d)
    return m.group(0).upper() if m else ""


XP_RX = [re.compile(p) for p in [
    r"(\d{1,2})\s*(?:a|-|/|ou)\s*\d{1,2}\s*ans?\s*(?:minimum\s*)?d.?\s*exp",
    r"(\d{1,2})\s*ans?\s*(?:minimum|min\.?|au moins)?\s*d.?\s*exp",
    r"exp\w*\s*(?:\w+\s+){0,4}?(?:de|d.au moins|minimum de|min\.? de|superieure a|d.environ)\s*(\d{1,2})\s*(?:a \d{1,2}\s*)?an",
    r"au moins\s*(\d{1,2})\s*an", r"minimum\s*(\d{1,2})\s*an", r"(\d{1,2})\s*annees?\s*d.?\s*exp"]]
JR_TITLE = re.compile(r"junior|debutant|alternan|apprenti|stagiaire|\bstage\b")
JR_TEXT = re.compile(
    r"debutants? accepte|debutant\(e\)|profils? debutant|sans experience|aucune experience (n.est )?(requise|exigee|necessaire)|"
    r"experience non (requise|exigee)|pas d.experience (requise|exigee|necessaire)|jeunes? diplome|sortie d.ecole|"
    r"fraichement diplome|premier emploi|profils? junior|juniors? accepte|debutant ou (confirme|experimente)|"
    r"y compris (les )?stages?|stages? (et alternances? )?(compris|inclus)")
EXP_SIG = re.compile(
    r"experience (significative|solide|confirmee|reussie|probante|d.au moins|minimum|de plusieurs)|plusieurs annees|"
    r"profil confirme|vous justifiez|experience similaire|sur un poste similaire")
ENTRY_TITLE = re.compile(r"^(technicien|assistant|operat|agent|hotliner|helpdesk|conseiller)")
NOT_ENTRY = re.compile(r"\bn ?2\b|niveau 2|\bl2\b|n2 ?/ ?n3|niveau 2 ?- ?3")
SR_TITLE = re.compile(r"senior|expert|\blead\b|principal|architecte|confirme|\bstaff\b|\bhead\b|responsable|manager|\bn ?3\b|\bl3\b|niveau 3|referent")


def experience(title, desc, hw_field):
    t = norm(title); d = norm(desc)
    vals = [int(m.group(1)) for rx in XP_RX for m in rx.finditer(d) if int(m.group(1)) <= 15]
    xp = min(vals) if vals else None
    senior = bool(SR_TITLE.search(t)) or (xp is not None and xp >= 5) or (xp is None and hw_field == "7 ans")
    junior = False
    if JR_TITLE.search(t):
        junior = True
    elif not senior:
        if xp == 0:
            junior = True
        elif xp is None and JR_TEXT.search(d):
            junior = True
        elif (xp is None and hw_field == "Sans expérience requise" and ENTRY_TITLE.search(t) and not NOT_ENTRY.search(t)
              and not EXP_SIG.search(d)):
            junior = True
        elif xp is not None and xp <= 1 and JR_TEXT.search(d):
            junior = True
    if xp is None and hw_field == "7 ans":
        xp = 7
    return xp, junior, senior


TT_POS = re.compile(r"teletravail|remote|home ?office|travail a distance|distanciel")
TT_NEG = re.compile(
    r"(pas de|aucun|sans|non eligible au|pas eligible au|pas ouvert au|n.est pas (ouvert|eligible) au|pas compatible avec le)\s+"
    r"(possibilite de\s+)?teletravail|teletravail\s*:?\s*(non|aucun|pas |impossible)|100 ?% (sur site|presentiel)|"
    r"full presen|presentiel (uniquement|obligatoire|a 100)|pas de remote|no remote")


def remote(desc):
    d = norm(desc)
    return bool(TT_POS.search(d)) and not TT_NEG.search(d)


# ------------------------------------------------------------------ certifications, référentiels, compétences
CERTS = [(n, re.compile(p)) for n, p in [
    ("CCNA", r"\bccna\b"), ("CCNP", r"\bccnp\b"), ("CCIE", r"\bccie\b"), ("Cisco CCST", r"\bccst\b"),
    ("CompTIA A+", r"comptia a\+|\ba\+ (certif|comptia)|certifi\w* a\+"), ("CompTIA Network+", r"network\+"),
    ("CompTIA Security+", r"security\+|securite\+"), ("CompTIA CySA+", r"cysa\+"), ("CompTIA PenTest+", r"pentest\+"),
    ("CompTIA Linux+", r"linux\+"), ("CEH", r"\bceh\b"), ("OSCP", r"\boscp\b"), ("CISSP", r"\bcissp\b"), ("CISM", r"\bcism\b"),
    ("CISA", r"\bcisa\b"), ("CRISC", r"\bcrisc\b"), ("GIAC", r"\bgiac\b|\bgc(ih|ia|fa|fe)\b|\bgsec\b|\bgpen\b"),
    ("eJPT / CRTO", r"\bejpt\b|\bcrto\b|\bbscp\b|\bcpts\b|\bosep\b|\boswe\b"),
    ("ISO 27001 Lead", r"iso ?27001\s*(lead|la\b|li\b)|lead (auditor|implementer)"),
    ("ISO 27005 RM", r"iso ?27005\s*(risk manager|rm\b)|risk manager iso"),
    ("ITIL Foundation", r"certifi\w*\s+(?:\w+\s+){0,2}?itil|itil\s+(?:v?[34]\s+)?(foundation|practitioner|certifi)"),
    ("Azure AZ-900", r"az-?900"), ("Azure AZ-104", r"az-?104"), ("Azure AZ-500", r"az-?500"), ("Azure AZ-305", r"az-?305"),
    ("Azure AZ-400", r"az-?400"), ("Microsoft SC-200", r"\bsc-?[1-4]00\b"), ("Microsoft MD-102", r"md-?102"),
    ("Microsoft MS-102", r"ms-?102"), ("Microsoft MCSA", r"\bmcs[ae]\b"),
    ("AWS Certified", r"aws certified|certifi\w*\s+(?:\w+\s+){0,3}?(aws|amazon web)|aws (solutions? architect|sysops|cloud practitioner)"),
    ("Google Cloud", r"google cloud certified|certifi\w*\s+(?:\w+\s+){0,3}?(gcp|google cloud)|professional cloud architect"),
    ("RHCSA", r"\brhcsa\b"), ("RHCE", r"\brhce\b"), ("LPIC", r"\blpic"),
    ("Fortinet NSE", r"\bnse ?[1-8]\b|fortinet certified|\bfcp\b|\bfcss\b|certifi\w*\s+(?:\w+\s+){0,3}?fortinet"),
    ("Palo Alto PCNSA", r"pcns[ae]"), ("Stormshield CSNA", r"\bcsna\b|\bcsne\b|certifi\w*\s+(?:\w+\s+){0,3}?stormshield"),
    ("VMware VCP", r"\bvcp\b"), ("Kubernetes CKA", r"\bcka\b|\bckad\b|\bcks\b|certifi\w*\s+(?:\w+\s+){0,3}?kubernetes"),
    ("Terraform Associate", r"terraform associate"),
    ("Certif. Microsoft", r"certifi\w*\s+(?:\w+\s+){0,3}?(microsoft|azure)|(microsoft|azure)\s+certifi"),
    ("Certif. Cisco", r"certifi\w*\s+(?:\w+\s+){0,3}?cisco|cisco\s+certifi"),
    ("Certif. Linux", r"certifi\w*\s+(?:\w+\s+){0,3}?(red ?hat|linux)|(red ?hat)\s+certifi"),
]]
VENDOR_GENERIC = {"Certif. Microsoft": ("Azure AZ", "Microsoft "), "Certif. Cisco": ("CCNA", "CCNP", "CCIE", "Cisco CCST"),
                  "Certif. Linux": ("RHCSA", "RHCE", "LPIC", "CompTIA Linux+")}


def find_certs(text):
    t = norm(text)
    found = [n for n, rx in CERTS if rx.search(t)]
    for generic, specifics in VENDOR_GENERIC.items():
        if generic in found and any(f != generic and f.startswith(specifics) for f in found):
            found.remove(generic)
    return found


SKILLS = ["Active Directory", "Windows Server", "Windows 11", "Office 365", "Microsoft 365", "Intune", "SCCM", "GLPI", "ServiceNow",
          "Linux", "VMware", "Hyper-V", "Proxmox", "Cisco", "Fortinet", "Stormshield", "Palo Alto", "pfSense", "VLAN", "TCP/IP", "DNS",
          "DHCP", "VPN", "Wi-Fi", "BGP", "OSPF", "SD-WAN", "Azure", "AWS", "GCP", "Docker", "Kubernetes", "Terraform", "Ansible",
          "PowerShell", "Python", "Bash", "Git", "CI/CD", "Jenkins", "GitLab", "SIEM", "Splunk", "EDR", "CrowdStrike", "Sentinel",
          "Veeam", "Zabbix", "Nagios", "Centreon", "Prometheus", "Grafana", "SQL", "Jira", "Exchange", "Citrix", "ToIP", "ITIL",
          "ISO 27001", "NIS2", "EBIOS RM", "RGPD", "DORA", "NIST", "SecNumCloud", "PASSI", "OWASP", "MITRE ATT&CK"]
SKILL_ALIASES = {"EBIOS RM": r"ebios", "NIS2": r"nis ?2", "ISO 27001": r"iso ?27001", "MITRE ATT&CK": r"mitre", "CI/CD": r"ci ?/ ?cd",
                 "Wi-Fi": r"wi-?fi", "TCP/IP": r"tcp ?/ ?ip", "Microsoft 365": r"microsoft 365|\bm365\b", "Office 365": r"office 365|\bo365\b",
                 "Sentinel": r"microsoft sentinel|azure sentinel|\bsentinel\b"}
SKILL_RX = [(s, re.compile(SKILL_ALIASES.get(s) or (r"(?<![a-z0-9])" + re.escape(norm(s)) + r"(?![a-z0-9])"))) for s in SKILLS]
REQS = [("Anglais", re.compile(
            r"anglais (courant|professionnel|technique|operationnel|bilingue|indispensable|exige|requis|obligatoire|niveau [bc][12])|"
            r"(bon|tres bon|excellent) niveau d.anglais|maitrise de l.anglais|fluent in english|english (is )?(required|mandatory)|"
            r"niveau d.anglais (courant|professionnel|b2|c1)|anglais\s*:\s*(courant|professionnel|b2|c1)|fluent english"), None),
        ("Allemand", re.compile(r"allemand (courant|professionnel|indispensable|exige|requis|obligatoire|un atout|souhaite|niveau [bc][12])|"
                                r"(bonnes?|tres bonnes?|excellentes?) connaissances? (de l.|en )allemand|maitrise de l.allemand|"
                                r"\bgerman\b|deutschkenntnisse|\bdeutsch\b|bilingue (francais ?[-/] ?allemand|allemand ?[-/] ?francais)"), None),
        ("Luxembourgeois", re.compile(r"luxembourgeois (courant|indispensable|exige|requis|un atout|souhaite)|luxembourgish|letzebuergesch"), None),
        ("Permis B", re.compile(r"permis b\b|permis de conduire"), None),
        ("Habilitation défense", re.compile(r"habilitation (secret|confidentiel|defense|de securite)|habilitable|secret defense|confidentiel defense"), None),
        ("Astreintes", re.compile(r"\bastreintes?\b"), re.compile(r"(pas|sans|aucune) d?.?\s*astreinte"))]


def find_skills(text):
    t = norm(text)
    return [s for s, rx in SKILL_RX if rx.search(t)][:9]


def find_reqs(text):
    t = norm(text)
    return [n for n, rx, neg in REQS if rx.search(t) and not (neg and neg.search(t))]


# ------------------------------------------------------------------ salaires
FACT = {"YEAR": 1, "MONTH": 12, "HOUR": 1820, "WEEK": 52}


def salary(mn, mx, unit, ct):
    """Renvoie (bas, haut, tjm, fiable) en brut annuel. Rien n'est estimé : seul le salaire écrit dans l'annonce est repris."""
    unit = (unit or "").upper()
    vals = [v for v in (mn, mx) if isinstance(v, (int, float)) and v > 0]
    if not vals:
        return None, None, None, 0
    lo, hi = min(vals), max(vals)
    if unit == "DAY":
        tj = round((lo + hi) / 2)
        return (None, None, tj, 0) if ct == "Freelance" and 150 <= tj <= 1500 else (None, None, None, 0)
    if unit == "YEAR" and hi < 10000:
        unit = "MONTH"
    if unit == "MONTH" and lo > 15000:
        unit = "YEAR"
    f = FACT.get(unit)
    if not f or (unit == "HOUR" and lo > 100):
        return None, None, None, 0
    lo, hi = round(lo * f), round(hi * f)
    if lo < 16000 or hi > 200000:
        return None, None, None, 0
    reliable = 1
    if hi > 1.8 * lo or (ct not in ("Alternance", "Stage") and lo < 21000):
        reliable = 0
    return lo, hi, None, reliable


CH_CANTON = {"GE": "Genève", "VD": "Vaud", "VS": "Valais", "NE": "Neuchâtel", "FR": "Fribourg", "JU": "Jura", "BE": "Berne"}


def parse_money(txt):
    """Salaire écrit en clair (jobs.ch) : « CHF 90'000 - 110'000 », « 7 500 CHF par mois ». Renvoie (min, max, unité)."""
    t = norm(txt or "")
    if not t:
        return None, None, None
    nums = [int(re.sub(r"[ '’\u202f\u00a0.]", "", m)) for m in re.findall(r"\d{1,3}(?:[ '’\u202f\u00a0.]\d{3})+|\d{4,6}", t)]
    nums = [n for n in nums if 1000 <= n <= 400000]
    if not nums:
        return None, None, None
    unit = "MONTH" if re.search(r"mois|month|monat|mensuel", t) else "HOUR" if re.search(r"heure|hour|stunde", t) else "YEAR"
    return min(nums), max(nums), unit


def salary_intl(mn, mx, unit, ct):
    """Comme salary(), en devise locale et avec des bornes adaptées aux salaires suisses et luxembourgeois."""
    vals = [v for v in (mn, mx) if isinstance(v, (int, float)) and v > 0]
    if not vals:
        return None, None, 0
    lo, hi, unit = min(vals), max(vals), (unit or "").upper()
    if unit == "YEAR" and hi < 15000:
        unit = "MONTH"
    if unit == "MONTH" and lo > 25000:
        unit = "YEAR"
    f = FACT.get(unit)
    if not f or (unit == "HOUR" and lo > 150):
        return None, None, 0
    lo, hi = round(lo * f), round(hi * f)
    if lo < 18000 or hi > 300000:
        return None, None, 0
    return lo, hi, int(hi <= 1.8 * lo and (ct in ("Alternance", "Stage") or lo >= 36000))


CITY_FIX = {"sjur": "Esch-sur-Alzette", "esch-sur": "Esch-sur-Alzette", "luxembourg city": "Luxembourg", "geneva": "Genève",
            "lausanne": "Lausanne"}
CH_PERMIT = re.compile(r"nationalite suisse|permis d.etablissement|permis de travail (suisse|valable)|autorisation de travail|"
                       r"work permit|au benefice d.un permis|permis (b|c|g) (ou|valable)|permis valable")
DE_W = re.compile(r"\b(und|der|die|das|mit|fur|wir|sie|ihre|eine|einen|bei)\b")
EN_W = re.compile(r"\b(the|and|with|you|your|our|will|for|team|experience)\b")
FR_W = re.compile(r"\b(le|la|les|et|des|vous|nous|pour|avec|une|votre)\b")


def intl_lang(desc):
    """Langue de rédaction de l'annonce, si ce n'est pas le français."""
    t = norm(desc[:3000])
    de, en, fr = len(DE_W.findall(t)), len(EN_W.findall(t)), len(FR_W.findall(t))
    if de >= 12 and de > fr:
        return "Allemand"
    if en >= 15 and en > fr:
        return "Anglais"
    return ""


def intl_offers():
    """Annonces de la section premium, au même format que les annonces françaises avant tri."""
    raw = json.load(open(RAW))
    res = []
    for it in raw.get("lu", []):
        loc = it.get("location") or {}
        sal = it.get("baseSalary") or {}
        d = it.get("description")
        desc = (d or {}).get("text", "") if isinstance(d, dict) else (d or "")
        if (loc.get("countryCode") or "LU") != "LU":
            continue
        res.append(dict(src="Indeed", id="lu" + it["key"], co="LU", cur=sal.get("currencyCode") or "EUR", title=it.get("title") or "",
                        company=(it.get("employer") or {}).get("name") or "", city=loc.get("city") or "", zone="",
                        date=(it.get("datePublished") or "")[:10], expiry="", url=it.get("url") or it.get("jobUrl"),
                        ct=", ".join((it.get("jobTypes") or {}).values()), desc=desc, salmin=sal.get("min"), salmax=sal.get("max"),
                        unit=sal.get("unitOfWork")))
    for it in raw.get("ch", []):
        mn, mx, unit = parse_money(it.get("salary_text"))
        et = norm(it.get("employment_type"))
        ct = ("Stage" if "intern" in et else "Alternance" if "apprentic" in et else "CDD" if "temporary" in et
              else "Freelance" if "freelance" in et or "contract" in et else "")
        loc = re.sub(r"^\d{4}\s+", "", it.get("location") or "").strip()
        wl = (it.get("workload_min"), it.get("workload_max"))
        desc = it.get("description_full") or it.get("description_md") or it.get("description_snippet") or ""
        res.append(dict(src="jobs.ch", id="ch" + str(it.get("id")), co="CH", cur="CHF", title=it.get("title") or "",
                        company=it.get("company_name") or it.get("company") or "", city=re.sub(r"\s+[A-Z]{2}$", "", loc),
                        zone=CH_CANTON.get(it.get("canton") or "", it.get("canton") or ""),
                        date=(it.get("posted_at") or it.get("first_published_at") or "")[:10], expiry=(it.get("expires_at") or "")[:10],
                        url=it.get("source_url") or it.get("original_job_url") or it.get("apply_url"), ct=ct, desc=desc,
                        salmin=mn, salmax=mx, unit=unit,
                        wl=(f"{wl[0]} %" if wl[0] == wl[1] else f"{wl[0]} à {wl[1]} %") if wl[0] and wl[1] and wl[0] < 100 else ""))
    return res


def main():
    stats = Counter()
    offers = []
    raw = json.load(open(RAW))
    for it in raw.get("indeed", []):
        loc = it.get("location") or {}
        sal = it.get("baseSalary") or {}
        d = it.get("description")
        desc = (d or {}).get("text", "") if isinstance(d, dict) else (d or "")
        dep = loc.get("admin2Code") or dept_from_cp(loc.get("postalCode")) or ""
        dep = ISO_DOM.get(dep, dep)
        offers.append(dict(src="Indeed", id="in" + it["key"], title=it.get("title") or "", company=(it.get("employer") or {}).get("name") or "",
                           city=loc.get("city") or "", dep=dep, region="", date=(it.get("datePublished") or "")[:10], expiry="",
                           url=it.get("url") or it.get("jobUrl"), ct=", ".join((it.get("jobTypes") or {}).values()), desc=desc,
                           salmin=sal.get("min"), salmax=sal.get("max"), unit=sal.get("unitOfWork"), hwxp=None,
                           foreign=(loc.get("countryCode") or "FR") != "FR"))
    for it in json.load(open(HW)):
        loc = it.get("location") or ""
        dep = dept_from_cp(it.get("postalCode")) or ""
        if not dep:
            m = re.search(r" - (\d{2,3}|2[AB])$", loc)
            dep = m.group(1) if m else ""
        offers.append(dict(src="HelloWork", id="hw" + str(it.get("jobId")), title=it.get("title") or "", company=it.get("company") or "",
                           city=it.get("city") or "", dep=dep, region=REGNAME2CODE.get(norm(it.get("city") or ""), ""),
                           date=(it.get("datePosted") or "")[:10], expiry=(it.get("validThrough") or "")[:10], url=it.get("jobUrl"),
                           ct=it.get("contractType") or "", desc=it.get("descriptionText") or "", salmin=it.get("salaryMin"),
                           salmax=it.get("salaryMax"), unit=it.get("salaryPeriod"), hwxp=it.get("experience"),
                           foreign=bool(FOREIGN.search(norm(loc))) or (it.get("country") or "France") != "France"))
    stats["lues"] = len(offers)

    kept = {}
    keyof = lambda title, comp, dep, city: (re.sub(r"[^a-z0-9]+", " ", norm(title))[:60].strip(), norm(comp)[:30], dep or norm(city))
    for o in offers:
        try:
            age = (TODAY - dt.date.fromisoformat(o["date"])).days
        except Exception:
            stats["sans_date"] += 1; continue
        if age > MAX_AGE or age < -1:
            stats["trop_vieilles"] += 1; continue
        if o["expiry"] and o["expiry"] < TODAY.isoformat():
            stats["expirees"] += 1; continue
        if o["foreign"]:
            stats["hors_france"] += 1; continue
        if not o["url"]:
            stats["sans_lien"] += 1; continue
        cat = classify(o["title"], o["desc"])
        if not cat:
            stats["hors_sujet"] += 1; continue
        company, via = o["company"], ""
        m = re.search(r"L.entreprise (.{2,60}?) recherche actuellement", o["desc"])
        if "talents handicap" in norm(company) and m:
            company, via = m.group(1).strip(), "Talents Handicap"
        ct = contract(o["ct"], o["title"], o["desc"])
        head = norm(o["desc"][:700])
        if (SCHOOL_NAME.search(norm(company)) or re.match(r"formation\b", norm(o["title"]))
                or (ct == "Alternance" and (SCHOOL_TEXT.search(head) or re.search(r"\bformation\b|\bbts\b|bachelor|mastere", norm(o["title"]))))):
            stats["ecoles"] += 1; continue
        title = clean_title(o["title"])
        if len(title) < 4:
            stats["hors_sujet"] += 1; continue
        full = o["title"] + " " + o["desc"]
        xp, junior, senior = experience(o["title"], o["desc"], o["hwxp"])
        if ct in ("Alternance", "Stage"):
            junior, senior = True, False
        lo, hi, tj, ok = salary(o["salmin"], o["salmax"], o["unit"], ct)
        dep = o["dep"] if (o["dep"] in DEP2REG) else ""
        rec = dict(i=o["id"], t=title, c=(smart_company(company) or "Entreprise confidentielle")[:60], v=o["city"].strip()[:40], d=dep,
                   g=DEP2REG.get(dep) or o["region"], p=o["date"], u=o["url"], s=o["src"], k=cat, ct=ct, lo=lo, hi=hi, tj=tj, w=ok,
                   r=remote(o["desc"]), j=junior, sr=senior, x=xp, ce=find_certs(full), sk=find_skills(full), rq=find_reqs(full))
        if o["expiry"]:
            rec["e"] = o["expiry"]
        if via:
            rec["via"] = via
        key = keyof(title, rec["c"], dep, rec["v"])
        old = kept.get(key)
        if old:
            stats["doublons"] += 1
            rank = lambda r: (0 if r.get("via") else 1, 1 if r["lo"] else 0, r["w"], r["p"])
            if rank(rec) <= rank(old):
                continue
        kept[key] = rec
    clean = list(kept.values())
    stats["nouvelles"] = len(clean)
    if PREV and os.path.exists(PREV) and len(clean) < 50:
        sys.exit(f"Collecte anormalement faible ({len(clean)} annonces retenues) : la page précédente est conservée.")

    # ---------- fusion avec la semaine précédente (les annonces encore valables sont conservées)
    if PREV:
        try:
            prev = json.load(open(PREV))["offers"]
        except Exception:
            prev = []
        ids = {o["i"] for o in clean}
        keys = set(kept)
        for o in prev:
            if o.get("i") in ids or "ct" not in o or "g" not in o:
                continue
            try:
                age = (TODAY - dt.date.fromisoformat(o["p"])).days
            except Exception:
                continue
            if age > MAX_AGE or (o.get("e") and o["e"] < TODAY.isoformat()):
                continue
            key = keyof(o["t"], o["c"], o["d"], o["v"])
            if key in keys:
                continue
            keys.add(key); ids.add(o["i"]); clean.append(o); stats["conservees"] += 1
    stats["gardees"] = len(clean)
    clean.sort(key=lambda x: (x["p"], x["i"]), reverse=True)

    # ---------- section premium : Suisse romande et Luxembourg (même tri, données à part)
    istats, ikept = Counter(), {}
    for o in intl_offers():
        istats["lues_" + o["co"]] += 1
        try:
            age = (TODAY - dt.date.fromisoformat(o["date"])).days
        except Exception:
            continue
        if age > MAX_AGE or age < -1 or (o["expiry"] and o["expiry"] < TODAY.isoformat()) or not o["url"]:
            continue
        cat = classify(o["title"], o["desc"])
        if not cat:
            istats["hors_sujet"] += 1; continue
        ct = contract(o["ct"], o["title"], o["desc"]) or ("CDI" if o["co"] == "LU" and re.search(r"\bcdi\b|permanent|unbefristet", norm(o["ct"] + " " + o["desc"][:900])) else "")
        if o["co"] == "CH" and not ct and re.search(r"\bcdi\b|duree indeterminee|poste fixe|unbefristet", norm(o["desc"][:1500])):
            ct = "CDI"
        if SCHOOL_NAME.search(norm(o["company"])):
            continue
        title = clean_title(re.sub(r"\s*\(?(?:\bde\s+)?\b\d{2,3}\s*%?\s*(?:(?:[-–/]|\ba\b|à)\s*\d{2,3}\s*)?%\)?", "", o["title"]))
        if len(title) < 4:
            continue
        full = o["title"] + " " + o["desc"]
        xp, junior, senior = experience(o["title"], o["desc"], None)
        if ct in ("Alternance", "Stage"):
            junior, senior = True, False
        lo, hi, ok = salary_intl(o["salmin"], o["salmax"], o["unit"], ct)
        rq = find_reqs(full)
        lang = intl_lang(o["desc"])            # une annonce rédigée en allemand ou en anglais exige cette langue
        if lang and lang not in rq:
            rq.insert(0, lang)
        if o["co"] == "CH":                    # en Suisse, « permis B » désigne aussi un titre de séjour : on lève l'ambiguïté
            rq = ["Permis de conduire" if r == "Permis B" else r for r in rq]
            if CH_PERMIT.search(norm(o["desc"])):
                rq.append("Permis de travail suisse exigé")
        city = next((v for k, v in CITY_FIX.items() if k in norm(o["city"])), o["city"])
        rec = dict(i=o["id"], co=o["co"], cur=o["cur"] if lo else "", t=title, c=(smart_company(o["company"]) or "Entreprise confidentielle")[:60],
                   v=city.strip()[:40], z=o["zone"], d="", g="", p=o["date"], u=o["url"], s=o["src"], k=cat, ct=ct, lo=lo, hi=hi,
                   tj=None, w=ok, r=remote(o["desc"]), j=junior, sr=senior, x=xp, ce=find_certs(full), sk=find_skills(full),
                   rq=rq)
        if o["expiry"]:
            rec["e"] = o["expiry"]
        if o.get("wl"):
            rec["wl"] = o["wl"]
        key = (o["co"],) + keyof(title, rec["c"], "", rec["v"])
        old = ikept.get(key)
        if old and (1 if old["lo"] else 0, old["p"]) >= (1 if lo else 0, rec["p"]):
            continue
        ikept[key] = rec
    intl = list(ikept.values())
    if PREV:
        try:
            iprev = json.load(open(PREV)).get("intl", [])
        except Exception:
            iprev = []
        ids = {o["i"] for o in intl}
        ikeys = set(ikept)
        for o in iprev:
            try:
                age = (TODAY - dt.date.fromisoformat(o["p"])).days
            except Exception:
                continue
            key = (o["co"],) + keyof(o["t"], o["c"], "", o["v"])
            if o["i"] in ids or key in ikeys or age > MAX_AGE or (o.get("e") and o["e"] < TODAY.isoformat()):
                continue
            ikeys.add(key); ids.add(o["i"]); intl.append(o)
    intl.sort(key=lambda x: (x["p"], x["i"]), reverse=True)
    istats.update({"CH": sum(1 for o in intl if o["co"] == "CH"), "LU": sum(1 for o in intl if o["co"] == "LU")})

    def median(vals):
        s = sorted(vals); n = len(s)
        return None if not n else (s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2)

    stat_ok = lambda o: o["lo"] and o["w"] and o["ct"] not in ("Alternance", "Stage")
    age_of = lambda o: (TODAY - dt.date.fromisoformat(o["p"])).days
    week = dict(date=TODAY.isoformat(), total=len(clean), new7=sum(1 for o in clean if age_of(o) <= 7),
                cats={k: sum(1 for o in clean if o["k"] == k) for k, _ in CATS},
                med={k: median([(o["lo"] + o["hi"]) / 2 for o in clean if o["k"] == k and stat_ok(o)]) for k, _ in CATS},
                junior=sum(1 for o in clean if o["j"]), sal=sum(1 for o in clean if o["lo"]),
                certs=Counter(c for o in clean for c in o["ce"]).most_common(10))
    history = []
    if HIST:
        try:
            history = json.load(open(HIST))
        except Exception:
            history = []
        history = [h for h in history if h.get("date") != week["date"]] + [week]
        history = history[-26:]
        json.dump(history, open(HIST, "w"), ensure_ascii=False, indent=1)

    json.dump(dict(generated=TODAY.isoformat(), stats=dict(stats), regions={k: v[0] for k, v in REGIONS.items()}, dep2reg=DEP2REG,
                   history=[dict(date=h["date"], total=h["total"], new7=h["new7"], cats=h["cats"]) for h in (history or [week])][-12:],
                   offers=clean, intl=intl, istats=dict(istats)), open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print(dict(stats))
    print("section premium", dict(istats), "| salaire affiché", sum(1 for o in intl if o["lo"]))
    print("métiers", week["cats"], "| médianes", week["med"])
    print("salaire affiché", week["sal"], "| débutant", week["junior"], "| avec certification", sum(1 for o in clean if o["ce"]),
          "| sans département", sum(1 for o in clean if not o["d"]))


if __name__ == "__main__":
    main()
