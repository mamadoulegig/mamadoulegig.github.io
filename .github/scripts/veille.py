import json, os, time, urllib.parse, urllib.request

MOTS = ["électronique", "instrumentation", "capteurs", "systèmes embarqués"]
TOKEN_URL = "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=%2Fpartenaire"
SEARCH_URL = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"
VUES = "vues.json"


def appel(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=30) as r:
        corps = r.read()
    return json.loads(corps) if corps else {}


def main():
    cid, secret, topic = (os.environ.get(k) for k in ("FT_CLIENT_ID", "FT_CLIENT_SECRET", "NTFY_TOPIC"))
    if not (cid and secret and topic):
        raise SystemExit("Il manque un secret : FT_CLIENT_ID, FT_CLIENT_SECRET ou NTFY_TOPIC.")
    jeton = appel(TOKEN_URL, urllib.parse.urlencode({
        "grant_type": "client_credentials", "client_id": cid, "client_secret": secret,
        "scope": "api_offresdemploiv2 o2dsoffre"}).encode())["access_token"]
    vues = json.load(open(VUES)) if os.path.exists(VUES) else []
    deja = set(vues)
    nouvelles = []
    for mot in MOTS:
        q = urllib.parse.urlencode({"motsCles": mot, "natureContrat": "E2,FS", "publieeDepuis": 3, "range": "0-49"})
        for o in appel(SEARCH_URL + "?" + q, headers={"Authorization": "Bearer " + jeton}).get("resultats", []):
            if o["id"] not in deja:
                deja.add(o["id"])
                nouvelles.append(o)
        time.sleep(1)
    print(len(nouvelles), "nouvelle(s) offre(s)")
    # 20 au maximum par passage : les autres partiront au passage suivant
    for o in nouvelles[:20]:
        lien = o.get("origineOffre", {}).get("urlOrigine") or "https://candidat.francetravail.fr/offres/recherche/detail/" + o["id"]
        message = (o.get("entreprise", {}).get("nom") or "Entreprise non précisée") + " - " + o.get("lieuTravail", {}).get("libelle", "")
        appel("https://ntfy.sh/", json.dumps({"topic": topic, "title": o.get("intitule", "Offre en alternance"),
                                             "message": message, "click": lien}).encode())
        vues.append(o["id"])
        json.dump(vues[-5000:], open(VUES, "w"))
        time.sleep(2)
    json.dump(vues[-5000:], open(VUES, "w"))


if __name__ == "__main__":
    main()
