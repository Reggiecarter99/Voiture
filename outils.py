#!/usr/bin/env python3
"""Outils pour la mise à jour du matin. Les dates sont celles de Dubaï.

  python3 outils.py deja-vues              voitures déjà proposées (à ne pas reproposer)
  python3 outils.py a-controler 40         annonces en ligne contrôlées le moins récemment
  python3 outils.py modele CLE MARQUE NOM [sport|v8]   ajoute un modèle à data/modeles.json
  python3 outils.py ajouter jour.json      ajoute la sélection du jour (voir LISEZMOI.md)
  python3 outils.py controle controle.json enregistre ce qui est en ligne, baissé ou expiré
"""
import json, os, statistics, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

R = Path(__file__).resolve().parent
OFFRES, MODELES = R / "data/offres.json", R / "data/modeles.json"
lire = lambda p: json.loads(Path(p).read_text("utf-8"))
ecrire = lambda p, d: Path(p).write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")
AUJ = os.environ.get("JOUR") or datetime.now(timezone(timedelta(hours=4))).date().isoformat()

# Repères calculés le 18/12/2026 sur 987 annonces dubizzle
PAR_AN, PAR_10000_KM, HORS_GCC, NEGOCIATION = .077, .017, .159, .93
REVENTE = {"japonaise": .725, "coréenne": .705, "allemande": .706, "américaine": .693, "européenne": .65, "chinoise": .60, "sportive": .748}

def estimer(prix, annee, km, gcc, groupe, comparables):
    """Prix de marché (médiane des comparables ramenés à la même année, aux mêmes km et specs), revente à 3 ans, décote."""
    L = []
    for p, a, k, g in comparables:
        p *= (1 - PAR_AN) ** (a - annee) * (1 - PAR_10000_KM) ** ((km - k) / 10000)
        if g and not gcc: p *= 1 - HORS_GCC
        if gcc and not g: p /= 1 - HORS_GCC
        L.append(p)
    marche = round(statistics.median(L)) if L else None
    base = prix if len(L) < 2 else (prix + marche) / 2
    revente = base * REVENTE[groupe] * NEGOCIATION
    return marche, len(L), round((1 - revente / prix) * 100), round(revente / 500) * 500

def note(v, pire, mieux): return max(1, min(5, 1 + 4 * (v - pire) / (mieux - pire)))

def modele(cle, marque, nom, version=""):
    m = lire(R / "data/marques.json").get(marque)
    if not m: sys.exit(f"{marque} n'est pas dans marques.json : cherche ses chiffres et ajoute-la d'abord.")
    k = {"": 1, "sport": 1.15, "v8": 1.25}[version.lower()]
    cout = m.get("entretien_aed") or m["repairpal"] * 5.5
    n = [note(m[c], *b) for c, b in (("repairpal", (1150, 428)), ("whatcar", (82, 98)), ("jdpower", (300, 150))) if c in m]
    s = sum(n) / len(n) if n else None
    if len(n) == 1: s = (s + 3) / 2
    M = lire(MODELES)
    M[cle] = {"marque": marque, "modele": nom, "entretien": round(cout * k / 100) * 100, "solidite": s and round(s, 1),
              "confiance": ["aucune", "moyenne" if m.get("recente") else "faible", "moyenne", "bonne"][len(n)],
              "note": f"Version {version} : + {round(k * 100 - 100)} %" if version else "", "verifie_le": AUJ}
    ecrire(MODELES, dict(sorted(M.items())))
    print(cle, M[cle])

def ajouter(fichier):
    J, D, M, marques = lire(fichier), lire(OFFRES), lire(MODELES), lire(R / "data/marques.json")
    j = J.get("jour", AUJ)
    connus = {o["id"]: o for o in D["offres"]}
    rang = max([o["rang"] for o in D["offres"] if o["jour"] == j], default=0)
    for x in J["offres"]:
        x = dict(x); x["id"] = str(x["id"])
        if x["id"] in connus: sys.exit(f'{x["id"]} {x["nom"]} est déjà dans le site : une baisse de prix passe par la commande controle.')
        if x["modele"] not in M: sys.exit(f'Modèle inconnu « {x["modele"]} » : lance d\'abord la commande modele.')
        groupe = x.pop("groupe", None) or marques[M[x["modele"]]["marque"]]["groupe"]
        marche, n, dec, rev = estimer(x["prix"], x["annee"], x["km"], x["specs"] == "GCC", groupe, x.pop("comparables", []))
        rang += 1
        D["offres"].append({"id": x.pop("id"), "jour": j, "rang": rang, **x, "prix_hist": [[j, x["prix"]]], "marche": marche, "comparables": n,
                            "decote": dec, "revente": rev, "vue_le": j, "expiree_le": None})
        print(f'{rang:2} {x["nom"]} {x["annee"]} | {x["prix"]} AED | marché {marche} ({n} comparables) | décote {dec} %')
    D["journal"][j] = {**D["journal"].get(j, {}), **{c: J[c] for c in ("note", "ecartees") if c in J}}
    D["mis_a_jour"] = max(D["mis_a_jour"], j)
    ecrire(OFFRES, D)

def controle(fichier):
    D = lire(OFFRES); par_id = {o["id"]: o for o in D["offres"]}
    for c in lire(fichier):
        o = par_id.get(str(c["id"])) or sys.exit(f'{c["id"]} n\'est pas dans le site')
        o["vue_le"] = AUJ
        if c.get("expiree"): o["expiree_le"] = AUJ; print("Expirée :", o["nom"], o["annee"]); continue
        o["expiree_le"] = None
        if c.get("lien"): o["lien"] = c["lien"]
        if c.get("prix") and c["prix"] != o["prix"]:
            print("Prix :", o["nom"], o["annee"], o["prix"], "devient", c["prix"])
            o["prix"] = c["prix"]; o["prix_hist"].append([AUJ, c["prix"]])
            o["revente"] = min(o["revente"], o["prix"])
            o["decote"] = round((1 - o["revente"] / o["prix"]) * 100)
    D["mis_a_jour"] = max(D["mis_a_jour"], AUJ)
    ecrire(OFFRES, D)

def deja_vues():
    for o in sorted(lire(OFFRES)["offres"], key=lambda o: (o["nom"], o["annee"])):
        print(o["id"], o["nom"], o["annee"], f'{o["prix"]} AED', f'{o["km"]} km', o["ville"], "(expirée)" if o["expiree_le"] else "", sep=" | ")

def a_controler(n=40):
    L = sorted((o for o in lire(OFFRES)["offres"] if not o["expiree_le"] and o["vue_le"] < AUJ), key=lambda o: (o["vue_le"], o["jour"]))[:int(n)]
    for o in sorted(L, key=lambda o: o["nom"]):
        print(o["id"], f'{o["nom"]} {o["annee"]}', f'{o["prix"]} AED', f'{o["km"]} km', "vue le " + o["vue_le"], o["lien"], sep=" | ")
    print(len(L), "annonces à contrôler")

if __name__ == "__main__":
    cmd = {"deja-vues": deja_vues, "a-controler": a_controler, "modele": modele, "ajouter": ajouter, "controle": controle}
    if len(sys.argv) < 2 or sys.argv[1] not in cmd: sys.exit(__doc__)
    cmd[sys.argv[1]](*sys.argv[2:])
