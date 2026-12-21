# Voitures de particuliers

Page statique, un onglet par jour. Tout est dans `index.html` : aucune ressource extérieure, donc elle s'ouvre aussi derrière un pare-feu d'entreprise.
`index.html` est fabriqué, on ne le modifie jamais à la main : on change les données, puis on lance `build.py`.

| Fichier | Rôle |
|---|---|
| `data/offres.json` | toutes les offres, le journal de chaque jour, la date de mise à jour |
| `data/modeles.json` | entretien et solidité par modèle, réutilisés d'un jour à l'autre |
| `data/marques.json` | chiffres par marque qui servent à calculer un nouveau modèle |
| `template.html` | la page sans les données |
| `build.py` | vérifie les données puis écrit `index.html` ; refuse d'écrire si une donnée est fausse |
| `outils.py` | commandes du matin |

## Mise à jour du matin

1. `python3 outils.py deja-vues` : ce qui a déjà été proposé.
2. `python3 outils.py a-controler 40` : les annonces à recontrôler aujourd'hui, les moins récemment vues d'abord.
3. Écrire `controle.json` puis `python3 outils.py controle controle.json` :
   `[{"id": "101283843"}, {"id": "101263847", "prix": 50000}, {"id": "101087203", "expiree": true}]`
   Une ligne par annonce contrôlée. `prix` si tu l'as lu, `expiree` si la page n'existe plus, `lien` pour remplacer un lien court.
   Le plus rapide : ouvrir la liste dubizzle de chaque marque, par exemple `https://uae.dubizzle.com/motors/used-cars/mazda/?price__gte=15000&price__lte=60000&year__gte=2018&seller_type=OW`, qui montre d'un coup plusieurs annonces suivies avec leur prix, puis n'ouvrir que celles qui n'y sont pas.
   Enregistrer toujours le lien complet de l'annonce : les liens courts `dubizzle.com/s/…` et les profils de vendeurs ne se lisent pas avec un outil de lecture web.
4. `python3 outils.py modele CLE MARQUE NOM [sport|v8]` pour chaque modèle absent de `modeles.json`.
   Si le modèle a un défaut connu (rappel moteur, boîte fragile), baisse ensuite sa `solidite` d'un point dans `modeles.json` et écris la raison dans `note`.
5. Écrire `jour.json`, les nouvelles d'abord, chaque groupe classé de la meilleure offre à la moins bonne, puis `python3 outils.py ajouter jour.json`. Si l'onglet du jour existe déjà, le garder tel quel et passer à l'étape 6.
6. `python3 build.py`. S'il refuse, corriger la donnée signalée et relancer.
7. Publier (voir plus bas). Supprimer `controle.json` et `jour.json`.

## Une offre dans `jour.json`

```json
{"note": "Une phrase sur la journée.",
 "ecartees": [{"nom": "Audi Q3 2018 à 29 000 AED", "raison": "Pourquoi elle est écartée.", "lien": "https://…"}],
 "offres": [{
   "id": "101283843", "cat": "SUV", "modele": "infiniti-qx30", "nom": "Infiniti QX30 Premium", "annee": 2018,
   "prix": 33000, "km": 47000, "specs": "GCC", "ville": "Ajman",
   "vendeur": "solide", "photos": "vues", "publiee": "2026-12-14",
   "pourquoi": "Achetée neuve, une seule conductrice, compte de 2011.",
   "averifier": "L'annonce dit « No major accidents » : demande le détail.",
   "lien": "https://ajman.dubizzle.com/…",
   "comparables": [[38000, 2018, 60000, true], [41000, 2019, 80000, true]]}]}
```

- `id` : numéro de l'annonce sur dubizzle, à défaut la dernière partie du lien.
- `cat` : `SUV`, `Sport`, `Confort` (berlines et compactes) ou `Garantie` (récente, garantie déclarée par le vendeur).
- `specs` : `GCC`, `US`, `Canada`, `Japon`, `Europe`, `Corée`…
- `vendeur` : `solide` (indices concrets) ou `probable` (texte générique). Un pro n'entre jamais dans le fichier.
- `photos` : `vues` seulement si tu les as vraiment regardées, sinon `non vues`.
- `publiee` : la date contenue dans le lien (année/mois/jour). « Posted on » change chaque fois que le vendeur remonte son annonce.
- `averifier` : hors GCC, rappeler toujours de demander le VIN, sinon `build.py` refuse.
- `comparables` : `[prix, année, km, GCC ou non]` d'annonces du même modèle. Le prix de marché, la revente et la décote en sont déduits. Le site n'affiche l'écart au marché qu'à partir de 3 comparables.
- `groupe` (facultatif) : `sportive` pour une vraie sportive, dont la revente tient mieux ; sinon celui de la marque.
- Textes courts, en français, sans nom ni numéro du vendeur.

## Nouvelles et plus anciennes

Une annonce est nouvelle si `publiee` est la veille ou le jour de la sélection. Une annonce remontée par son vendeur n'est pas nouvelle : seule compte la date contenue dans le lien.
L'onglet d'un jour montre d'abord les nouvelles ; les autres attendent derrière le bouton « Voir N annonces plus anciennes ». La page fait le tri toute seule.
Classer les nouvelles en premier (`rang`). 15 nouvelles et 15 plus anciennes au maximum par jour, sinon `build.py` refuse.
`"tout_montrer": true` dans le journal d'un jour coupe cette séparation (c'est le cas du 18 au 20 décembre 2026).

## Publier

- **Dépôt GitHub** (il fait foi dès qu'il existe) : `git add -A && git commit -m "Offres du JJ/MM" && git push origin main`. GitHub Pages remet la page en ligne en une à deux minutes. Au premier envoi, ajouter un fichier vide `.nojekyll` à la racine.
- **Artifact** (aperçu privé, tant que le dépôt n'existe pas) : `python3 build.py --artifact`, puis republier `apercu.html` sous le nom `index.html`, avec `data/offres.json` et `data/modeles.json`.
