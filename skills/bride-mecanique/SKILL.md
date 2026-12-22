---
name: bride-mecanique
description: Génère en DXF (AutoCAD, LibreCAD…) et en PDF à l'échelle le plan de définition d'une bride (vue de face et coupe A-A cotées, tolérances ISO 2768-m, boulonnerie, masse) à partir de sa seule désignation EN 1092-1 (DN 15 à 400, PN 10 et PN 16, types 01, 05, 11, 12) ou de cotes sur mesure. À utiliser pour la tuyauterie, l'adduction d'eau, une station de pompage, un plan d'atelier ou un exercice de dessin industriel.
---

# Bride (construction mécanique, tuyauterie)

## Prérequis
`py -m pip install ezdxf matplotlib shapely` (sous Windows `py`, sinon `python3`).

## Étapes
1. Demander la désignation (DN, PN et type) ou les cotes en mm. En rénovation, faire mesurer le diamètre extérieur, le
   cercle de perçage et le nombre de trous : c'est ce qui distingue PN 10 et PN 16 à partir du DN 200.
2. Écrire un JSON comme `exemples/bride_dn100_pn16.json`. `DN`, `PN` et `type` suffisent.
   - "01" : plate à souder ; "05" : pleine ; "11" : à collerette à souder en bout ; "12" : à emmancher et souder.
3. Exécuter depuis le dossier du skill :
   `py scripts/generer.py donnees.json bride.dxf --pdf bride.pdf --png apercu.png --csv nomenclature.csv`
4. Donner la masse et la boulonnerie, puis demander de vérifier les cotes sur la norme ou le catalogue du fabricant
   avant toute fabrication.

## Livrer
- Regarder l'aperçu PNG avant de livrer, et corriger le JSON si un texte ou un objet en gêne un autre.
- Reprendre dans la réponse chaque ligne « À VÉRIFIER » affichée par le script : ne pas les taire.
- Remettre le DXF et le PDF dans un dossier que l'utilisateur peut ouvrir (Documents, par exemple).
- PDF : aux dimensions exactes du papier. L'imprimer à 100 %, sans « ajuster à la page », pour garder l'échelle.
- DXF : LibreCAD (gratuit, `winget install LibreCAD.LibreCAD`), QCAD, DraftSight ou AutoCAD. L'espace objet est en
  grandeur réelle, et la présentation porte la planche déjà mise à l'échelle.

## Options communes
`format` ("A3" par défaut, "A4" à "A0" ; le format supérieur est pris si le dessin ne tient pas), `echelle` (nombre
imposé, 2 pour 1:2 ; choisie automatiquement sinon), `titre`, `notes` (remplace les notes automatiques),
`cartouche`. Ne pas inventer de nom, de numéro de parcelle ni de référence : laisser vide ce que l'utilisateur n'a pas donné.

## Options propres
- Bride sur mesure, ou cote à modifier : `D_ext`, `D_percage`, `n_trous`, `d_trou`, `epaisseur` (portée de joint
  comprise), `D_alesage` (0 pour une bride pleine), `D_portee`, `h_portee`, `D_collerette`, `L_totale`, `D_bout` et
  `L_bout` (extrémité à souder du type 11). Une cote donnée remplace celle de la table.
- `matiere`, `masse_volumique` (7,85 g/cm³), `norme`, `etat_surface`, `joint` (3 mm), `vis` (diamètre) et `classe_vis` (8.8).
- `cartouche` : projet, localisation, dessine_par, verifie, date, ref (M-01).

## Points à dire
- Hors de la table (PN 6, 25, 40, ASME B16.5), demander les cotes : ne jamais les compléter de mémoire.
- DN 65 PN 16 : la table donne 8 trous ; des brides anciennes en ont 4.
- L'alésage du type 11 suit l'épaisseur de tube usuelle de la norme : l'adapter au tube réel avec `D_alesage`.
- La longueur des vis vaut pour deux brides identiques et un joint plat. Les congés et chanfreins ne sont pas dessinés.

## Calques
M-VISIBLE, M-CACHE, M-AXES, M-HACHURES, M-COTES, M-TABLEAU, M-TEXTES, M-CADRE.
