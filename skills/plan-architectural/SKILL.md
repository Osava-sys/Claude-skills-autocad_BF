---
name: plan-architectural
description: Génère en DXF (AutoCAD, LibreCAD…) et en PDF à l'échelle une vue en plan avec murs en agglos hachurés, portes, fenêtres, mobilier, cotes aux axes, surfaces, tableau des menuiseries, CES et avant-métré (agglos, enduits, sols), à partir d'une description des pièces. Contrôle les erreurs de dessin et la distance entre un forage et une fosse ou une latrine. À utiliser pour une villa, un logement, une boutique, un avant-projet, un dossier de permis de construire ou un exercice d'architecture, notamment au Burkina Faso.
---

# Vue en plan (architecture)

## Prérequis
`py -m pip install ezdxf matplotlib shapely` (sous Windows `py`, sinon `python3`).

## Étapes
1. Comprendre le programme : pièces, dimensions de la parcelle, position de la voie et du Nord. Si la demande est
   vague (« villa F3 sur 15 × 20 »), proposer une distribution et l'annoncer en une phrase avant de dessiner. Une
   villa courante compte séjour, chambres, douche-WC, cuisine, terrasse, cour et souvent un magasin ou une guérite.
2. Penser au climat : ouvertures au nord et au sud plutôt qu'à l'ouest, ventilation traversante, terrasse couverte.
3. Écrire un JSON comme `exemples/villa_f3.json`. Cotes en mètres, aux axes des murs, origine au coin inférieur
   gauche de la construction :
   - `pieces` : `{nom, x, y, largeur, longueur}`, rectangles jointifs ; les murs sont générés seuls. `decalage_x` et
     `decalage_y` déplacent le texte. `exterieur: true` pour une terrasse, une cour ou un garage sans murs.
     `sol` : carrelage, parquet, terrasse_bois, gazon, beton, paves. `niveau` en m ;
   - `portes` : `{x, y, mur, largeur}` avec x, y au centre de la baie, `mur` "h" ou "v", `ouvre` "+" (vers +y ou +x) ou
     "-", `charniere` "debut" ou "fin", `hauteur` (2,10), `description`. `"type": "baie"` : passage sans porte ;
   - `fenetres` : `{x, y, mur, largeur}`, `hauteur` (1,20), `allege` (1,00), `description` ;
   - `mobilier` : `{type, x, y, rot}`, x et y au coin inférieur gauche du bloc, rotation autour de ce point.
4. Exécuter depuis le dossier du skill :
   `py scripts/generer.py donnees.json plan.dxf --pdf plan.pdf --png apercu.png --csv metre.csv`
5. Donner la surface utile, l'emprise, le CES et le nombre d'agglos.

Blocs disponibles : lit, lit_1p, chevet, placard, bureau, canape, fauteuil, table_basse, meuble_tv, table_4, table_6, wc,
wc_turc, lavabo, douche, kitchenette, cuisine_equipee, refrigerateur, bac_a_laver, lave_linge, voiture, arbre, pot_fleurs,
portail, ventilateur, clim_split, clim_exterieur, groupe_electrogene, chateau_eau, fosse_septique, puisard, latrine,
forage, puits.

## Livrer
- Regarder l'aperçu PNG avant de livrer, et corriger le JSON si un texte ou un objet en gêne un autre.
- Reprendre dans la réponse chaque ligne « À VÉRIFIER » affichée par le script : ne pas les taire.
- Remettre le DXF et le PDF dans un dossier que l'utilisateur peut ouvrir (Documents, par exemple).
- PDF : aux dimensions exactes du papier. L'imprimer à 100 %, sans « ajuster à la page », pour garder l'échelle.
- DXF : LibreCAD (gratuit, `winget install LibreCAD.LibreCAD`), QCAD, DraftSight ou AutoCAD. L'espace objet est en
  grandeur réelle, et la présentation porte la planche déjà mise à l'échelle.

## Options communes
`format` ("A3" par défaut, "A4" à "A0" ; le format supérieur est pris si le dessin ne tient pas), `echelle` (nombre
imposé, 200 pour 1/200 ; choisie automatiquement sinon), `titre`, `notes` (remplace les notes automatiques),
`cartouche`. Ne pas inventer de nom, de numéro de parcelle ni de référence : laisser vide ce que l'utilisateur n'a pas donné.

## Options propres
- `mur_exterieur` (0,20), `mur_interieur` (0,15), `hauteur_murs` (3,00), `niveau_interieur` (0,15), en mètres.
- `parcelle` : `{x, y, largeur, longueur}` du lot ; `voie` : nom de la rue ; `nord` : angle du Nord en degrés, sens
  horaire, 0 = haut de la feuille.
- `distance_eau_assainissement` : distance minimale entre un point d'eau et une fosse, un puisard ou une latrine
  (25 m par défaut, valeur citée pour le Burkina Faso ; à confirmer avec le service d'hygiène ou l'ONEA).
- `coupes` : liste de `{nom, p1, p2, sens}`.
- `cartouche` : projet, plan, localisation, proprietaire, concu_par, verifie, date, ref (A-01).

## Contrôles automatiques
Porte ou fenêtre hors d'un mur, pièces qui se chevauchent, meuble dans un mur ou dans le débattement d'une porte, point
d'eau trop près de l'assainissement, baies exposées à l'ouest. L'avant-métré compte 12,5 agglos de 40 × 20 cm par m²,
plus 5 % de casse, vides déduits ; il ne couvre ni les fondations, ni la structure, ni la toiture.

## Limites
Ce plan ne remplace ni l'étude de structure, ni la signature d'un architecte quand le permis l'exige. Les règles
d'urbanisme (reculs, CES maximal) dépendent du lotissement : les demander, ne pas les supposer.

## Calques
A-MURS, A-MURS-HACHURES, A-PORTES, A-FENETRES, A-MOBILIER, A-SANITAIRES, A-SOLS, A-COTES, A-AXES, A-TEXTES,
A-MENUISERIES, A-RESEAUX, A-JARDIN, A-PARCELLE, A-COUPES, A-TABLEAU, A-CADRE. Portes, fenêtres et meubles sont des blocs.
