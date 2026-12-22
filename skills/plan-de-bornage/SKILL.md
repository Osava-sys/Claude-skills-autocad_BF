---
name: plan-de-bornage
description: Génère en DXF (AutoCAD, LibreCAD…) et en PDF à l'échelle le plan de bornage d'une parcelle avec tableau de bornage (gisements, distances, coordonnées, superficie en m² et ha a ca), coordonnées GPS et export Google Earth. Part de coordonnées, d'un fichier CSV ou d'un cheminement (gisements et distances) avec fermeture et compensation. Convertit entre UTM 30N, UTM 31N et BFTM. À utiliser pour un levé topographique, un bornage, un dossier de parcelle, un champ ou un exercice de topographie, notamment au Burkina Faso.
---

# Plan de bornage (topographie)

## Prérequis
`py -m pip install ezdxf matplotlib shapely` (sous Windows `py`, sinon `python3`).

## Étapes
1. Demander les mesures : coordonnées des bornes (X = Est, Y = Nord, en mètres), fichier CSV, ou carnet de
   cheminement (gisement et distance de chaque côté depuis un point connu).
2. Confirmer le système de coordonnées, sans le deviner :
   - `BFTM` : système national (décret n° 2012-443 du 24 mai 2012 : ITRF 2008, méridien central 1°30' O, X0 = 600 000 m).
     Le même décret impose d'y rattacher les travaux topographiques ;
   - `UTM30N` : la plupart des GPS à l'ouest du méridien 0° ; `UTM31N` : à l'est (Diapaga, Kantchari…).
   Un X proche de 660 000 à Ouagadougou indique UTM 30N ; proche de 598 000, BFTM.
3. Écrire un JSON comme `exemples/parcelle_ouaga.json` ou `exemples/cheminement_champ.json`.
4. Exécuter depuis le dossier du skill :
   `py scripts/generer.py donnees.json plan.dxf --pdf plan.pdf --png apercu.png --csv bornes.csv --kml parcelle.kml`
5. Donner la superficie, le périmètre et, pour un cheminement, l'écart de fermeture. Proposer d'ouvrir le KML dans
   Google Earth pour contrôler l'emplacement : c'est le moyen le plus rapide de repérer une erreur de zone.
6. Rappeler que le plan n'a de valeur légale que signé par un géomètre-expert agréé.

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
- Source, une seule des trois :
  - `bornes` : liste de `{id, x, y}` dans l'ordre de parcours ;
  - `fichier_bornes` : CSV avec les colonnes `id;x;y` (point-virgule ou virgule, virgule décimale acceptée) ;
  - `cheminement` : `depart` `{id, x, y}`, `cotes` (liste de `{vers, gisement, distance}`, la dernière revient au
    départ) et `tolerance` (2000 pour 1/2000, à remplacer par celle du cahier des charges). L'écart est réparti
    proportionnellement aux distances (Bowditch).
- `systeme` : `UTM30N` (défaut), `UTM31N`, `BFTM`, ou un texte libre pour un repère local (sans GPS ni KML).
- `convertir_vers` : un des trois codes. La conversion ne change pas de datum : WGS 84 et ITRF 2008 sont pris comme
  confondus, à quelques centimètres ou décimètres près selon l'époque de mesure. Pour un point Adindan, demander
  d'abord une transformation officielle à l'IGB.
- `angles` : `"gr"` (défaut) ou `"dms"`. En `dms`, un gisement peut s'écrire `"84°57'30\""`.
- `riverains` : un par côté, dans l'ordre (B1-B2, B2-B3…).
- `cartouche` : projet, plan, localisation, proprietaire, leve_par, verifie, date, ref (T-01).

## Contrôles automatiques
Contour croisé, nombre de riverains, fermeture hors tolérance, parcelle hors du Burkina Faso, facteur d'échelle de la
projection et superficie sur l'ellipsoïde.

## Calques
T-POLYGONE, T-BORNES, T-DISTANCES, T-ANGLES, T-RIVERAINS, T-QUADRILLAGE, T-TABLEAU, T-TEXTES, T-CADRE.
