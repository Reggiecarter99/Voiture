#!/usr/bin/env python3
"""Vérifie les données et fabrique index.html.

  python3 build.py                 vérifie puis écrit index.html
  python3 build.py --artifact      écrit aussi apercu.html (à publier sous le nom index.html dans l'artifact)
"""
import base64, json, re, sys
from datetime import date
from pathlib import Path

R = Path(__file__).resolve().parent
D = json.loads((R / "data/offres.json").read_text("utf-8"))
M = json.loads((R / "data/modeles.json").read_text("utf-8"))
O = D["offres"]

erreurs, avis = [], []
CHAMPS = {"id": str, "jour": str, "rang": int, "cat": str, "modele": str, "nom": str, "annee": int, "prix": int, "prix_hist": list,
          "comparables": int, "km": int, "specs": str, "ville": str, "vendeur": str, "photos": str, "decote": int, "revente": int,
          "publiee": str, "vue_le": str, "pourquoi": str, "averifier": str, "lien": str}
def jour(s):
    try: return date.fromisoformat(s)
    except (TypeError, ValueError): return None

maj = jour(D["mis_a_jour"])
if not maj: erreurs.append("mis_a_jour n'est pas une date AAAA-MM-JJ")
vus, rangs, sosies = set(), set(), {}
for o in O:
    qui = f'{o.get("id")} {o.get("nom")} {o.get("annee")}'
    E = lambda t: erreurs.append(f"{qui} : {t}")
    manque = [c for c, t in CHAMPS.items() if not isinstance(o.get(c), t)]
    if manque or "expiree_le" not in o or "marche" not in o:
        E("champs absents ou du mauvais type : " + ", ".join(manque or ["expiree_le ou marche"])); continue
    if o["id"] in vus: E("identifiant en double")
    vus.add(o["id"])
    j = jour(o["jour"])
    if not j or j > maj: E("jour invalide ou dans le futur")
    for c in ("publiee", "vue_le"):
        if not jour(o[c]) or jour(o[c]) > maj: E(c + " invalide ou dans le futur")
    if o["expiree_le"] and (not jour(o["expiree_le"]) or not j <= jour(o["expiree_le"]) <= maj): E("expiree_le invalide")
    if o["cat"] not in ("SUV", "Sport", "Confort", "Garantie"): E("cat inconnue")
    if o["vendeur"] not in ("solide", "probable"): E("vendeur doit être solide ou probable")
    if o["photos"] not in ("non vues", "vues"): E("photos doit être « non vues » ou « vues »")
    neuve = o["jour"] == D["mis_a_jour"]
    if neuve and o["prix"] > 55000: E("au-dessus de 55 000 AED")
    if o["annee"] < 2018: E("avant 2018")
    if neuve and o["decote"] > 50: E("décote au-dessus de 50 %")
    if abs(o["prix"] * (1 - o["decote"] / 100) - o["revente"]) > 600: E("revente et décote ne collent pas")
    if not o["prix_hist"] or o["prix_hist"][-1][1] != o["prix"]: E("prix différent du dernier prix_hist")
    if o["modele"] not in M: E(f'modele « {o["modele"]} » absent de modeles.json')
    if not re.match(r"https://([a-z]+\.)?dubizzle\.com/", o["lien"]): E("lien qui n'est pas sur dubizzle.com")
    if re.search(r"(\+?971|\b0)\s?5\d([\s-]?\d){7}", o["pourquoi"] + o["averifier"]): E("numéro de téléphone dans le texte")
    if not o["pourquoi"]: E("pourquoi est vide")
    if o["specs"] != "GCC" and "VIN" not in o["averifier"]: E("hors GCC : averifier doit rappeler de demander le VIN")
    cle = (o["jour"], o["cat"] if D["journal"].get(o["jour"], {}).get("par_categorie") else "", o["rang"])
    if cle in rangs: E(f"rang {o['rang']} en double ce jour-là")
    rangs.add(cle)
    s = (o["modele"], o["annee"], round(o["km"] / 1000), o["ville"])
    if s in sosies: avis.append(f"{qui} ressemble à {sosies[s]} : même voiture republiée ?")
    sosies[s] = qui
for k, m in M.items():
    if not isinstance(m.get("entretien"), int) or m.get("confiance") not in ("bonne", "moyenne", "faible", "aucune") \
       or (m["solidite"] is None) != (m["confiance"] == "aucune"): erreurs.append(f"modeles.json : {k} incomplet")
for j in {o["jour"] for o in O if o.get("jour")}:
    if j not in D["journal"]: erreurs.append(f"journal : il manque le {j}"); continue
    # nouvelle : publiée la veille ou le jour même (la page montre d'abord celles-là)
    neuves = sum(o.get("jour") == j and bool(jour(o.get("publiee"))) and (jour(j) - jour(o["publiee"])).days <= 1 for o in O)
    vieilles = sum(o.get("jour") == j for o in O) - neuves
    if max(neuves, vieilles) > 15 and not D["journal"][j].get("par_categorie"): erreurs.append(f"{j} : {neuves} nouvelles et {vieilles} plus anciennes, 15 au maximum de chaque")
for a in avis: print("À regarder :", a)
if erreurs:
    print("\n".join(erreurs)); sys.exit("index.html n'a pas été modifié.")

police = lambda f: base64.b64encode((R / "polices" / f).read_bytes()).decode()
css = "".join(f'@font-face{{font-family:"{n}";font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{police(f)}) format("woff2")}}\n'
              for n, w, f in (("Barlow", 400, "barlow-latin-400-normal.woff2"), ("Barlow", 600, "barlow-latin-600-normal.woff2"),
                              ("Barlow Condensed", 700, "barlow-condensed-latin-700-normal.woff2")))
utiles = {k: {c: M[k][c] for c in ("entretien", "solidite")} for k in sorted({o["modele"] for o in O})}
donnees = json.dumps({**D, "modeles": utiles}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
page = (R / "template.html").read_text("utf-8").replace("/*POLICES*/", css).replace("/*DONNEES*/", donnees)
(R / "index.html").write_text(page.replace("<!--META-->\n", "").replace("/*APERCU*/\n", ""), "utf-8")
print(f'index.html : {len(O)} offres, {sum(1 for o in O if o["expiree_le"])} expirées, {len({o["jour"] for o in O})} jour(s)')

if "--artifact" in sys.argv:
    meta = ('<meta name="claude:search" content="Liste de voitures d\'occasion vendues par des particuliers à Dubaï, classées par jour. On choisit une date, '
            'on trie par prix, décote, entretien ou solidité, on filtre et on ouvre l\'annonce. Noir et blanc avec des dates en plaques d\'immatriculation jaunes. '
            'Autres noms : site d\'annonces, comparateur de voitures, top 15 du jour.">\n')
    extra = """const H = window.claude?.hot, CASES = ['gcc', 'surs', 'cacher', 'gardees'];
H?.snapshot(() => ({...etat, cases: CASES.filter(i => $('#' + i).checked)}));
H?.ready(d => { if (!d?.tri) return; const {cases, ...e} = d; Object.assign(etat, e); if (!dates.includes(etat.jour) && etat.jour) etat.jour = dates[0];
  CASES.forEach(i => { $('#' + i).checked = (cases || []).includes(i); }); $('#max').value = etat.max; $('#cherche').value = etat.mot; dessiner(); });
addEventListener('claude:export', e => e.detail.setRows('#liste', offres.map(o => ({Voiture: `${o.nom} ${o.annee}`, Jour: o.jour, Catégorie: NOMCAT[o.cat], Prix: o.prix, Km: o.km, Specs: o.specs, Ville: o.ville, Décote: `${o.decote} %`, Revente: o.revente, Entretien: o.entretien, Solidité: o.solidite ?? '?', Vendeur: o.vendeur, État: o.finie ? `expirée le ${o.expiree_le}` : 'en ligne', Pourquoi: o.pourquoi, 'À vérifier': o.averifier, Lien: o.lien, Gardée: garde.has(o.id) ? 'oui' : 'non'}))));
"""
    (R / "apercu.html").write_text(page.replace("<!--META-->\n", meta).replace("/*APERCU*/\n", extra), "utf-8")
    print("apercu.html écrit")
