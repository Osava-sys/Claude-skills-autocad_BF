---
name: profil-en-long
description: Dessine en DXF (AutoCAD, LibreCAD…) et en PDF à l'échelle un profil en long avec ligne rouge, pentes, raccordements paraboliques, déblais et remblais, tableau des PK, cubatures et épure des terres. Contrôle déclivités et rayons selon la vitesse de référence et repère les points bas à équiper d'un ouvrage hydraulique. À utiliser pour une route, une piste rurale, une voirie, un caniveau, un canal ou un exercice de VRD, notamment au Burkina Faso (cotes NGB).
---

# Profil en long avec ligne rouge (génie civil, VRD)

## Prérequis
`py -m pip install ezdxf matplotlib shapely` (sous Windows `py`, sinon `python3`).

## Étapes
1. Demander le terrain naturel (PK et cote de chaque point, ou un fichier CSV), l'origine des altitudes et la vitesse
   de référence. Demander la ligne rouge ; si elle n'existe pas, en proposer une et dire laquelle a été retenue.
2. Écrire un JSON comme `exemples/piste_rurale.json`.
3. Exécuter depuis le dossier du skill :
   `py scripts/generer.py donnees.json profil.dxf --pdf profil.pdf --png apercu.png --csv tableau.csv`
4. Donner les volumes de déblai et de remblai, l'excédent ou le déficit, les points bas et les alertes de tracé.

## Livrer
- Regarder l'aperçu PNG avant de livrer, et corriger le JSON si un texte ou un objet en gêne un autre.
- Reprendre dans la réponse chaque ligne « À VÉRIFIER » affichée par le script : ne pas les taire.
- Remettre le DXF et le PDF dans un dossier que l'utilisateur peut ouvrir (Documents, par exemple).
- PDF : aux dimensions exactes du papier. L'imprimer à 100 %, sans « ajuster à la page », pour garder l'échelle.
- DXF : LibreCAD (gratuit, `winget install LibreCAD.LibreCAD`), QCAD, DraftSight ou AutoCAD. L'espace objet est en
  grandeur réelle, et la présentation porte la planche déjà mise à l'échelle.

## Options communes
`format` ("A3" par défaut, "A4" à "A0" ; le format supérieur est pris si le dessin ne tient pas), `titre`, `notes` (remplace les notes automatiques),
`cartouche`. Ne pas inventer de nom, de numéro de parcelle ni de référence : laisser vide ce que l'utilisateur n'a pas donné.

## Options propres
- `terrain` : liste de `[pk, cote]`, ou `fichier_terrain` : CSV avec les colonnes `pk;cote`.
- `ligne_rouge` : sommets `[pk, cote]` ou `[pk, cote, R]`. Le raccordement a pour longueur L = R × |p2 − p1|. Les
  sommets doivent couvrir tout le terrain.
- `vitesse_reference` : 40, 60, 80, 100 ou 120 km/h. Valeurs contrôlées (ministère des Infrastructures, 2006) :

  | Vitesse (km/h) | Déclivité max. | Saillant absolu / normal (m) | Rentrant absolu / normal (m) |
  |---|---|---|---|
  | 40 | 8 % | 500 / 1 600 | 700 / 1 500 |
  | 60 | 7 % | 1 600 / 4 500 | 1 500 / 2 200 |
  | 80 | 6 % | 4 500 / 10 000 | 2 200 / 3 000 |
  | 100 | 5 % | 10 000 / 17 000 | 3 000 / 4 200 |
  | 120 | 4 % | 17 000 / 25 000 | 4 200 / 6 000 |

- `profil_type` : `{largeur_plateforme, talus_deblai (1.0), talus_remblai (1.5)}`, talus en H/V. Nécessaire pour les
  volumes et l'épure des terres. Le terrain est supposé horizontal en travers : sur un versant, le dire et demander
  des profils en travers.
- `epaisseur_chaussee` (m) : les terrassements sont comptés jusqu'au fond de forme, sous la chaussée.
- `coef_remblai` (1,0) : volume de déblai nécessaire pour 1 m³ de remblai compacté ; à prendre dans l'étude géotechnique.
- `pente_min` (0,5 %) et `creux_min` (0,5 m) : seuils des alertes d'écoulement et des points bas « OH ? ».
- `echelle_h`, `exageration_verticale` (automatiques), `intervalle_tableau` (20 m), `altimetrie` (« NGB (Nivellement
  Général du Burkina) » ; à changer si les cotes sont locales).
- `cartouche` : projet, plan, localisation, maitre_ouvrage, concu_par, verifie, date, ref (PL-01).

## Limites
Un point bas signalé demande une étude hydrologique : le skill ne dimensionne ni dalot ni buse.

## Calques
V-TERRAIN, V-LIGNE-ROUGE, V-FOND-FORME, V-RACCORDEMENTS, V-DEBLAI, V-REMBLAI, V-GRILLE, V-OUVRAGES,
V-TABLEAU, V-TEXTES, V-CADRE.
