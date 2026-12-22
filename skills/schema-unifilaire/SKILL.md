---
name: schema-unifilaire
description: Calcule le bilan de puissance d'une installation électrique BT (disjoncteurs, sections, chute de tension, longueurs protégées, court-circuit, différentiels 30 mA, équilibrage des phases, tranche d'abonnement SONABEL, groupe électrogène de secours) et dessine en DXF (AutoCAD, LibreCAD…) et en PDF le schéma unifilaire, le tableau et la nomenclature du matériel. À utiliser pour l'électricité d'une villa, d'un logement, d'une boutique ou d'un petit local, une demande de branchement SONABEL ou un exercice, au Burkina Faso et en Afrique de l'Ouest.
---

# Bilan de puissance et schéma unifilaire (électricité BT)

Prévu pour le réseau SONABEL : 230/400 V, 50 Hz, monophasé 2 fils ou triphasé 4 fils, schéma TT. Les calculs
s'inspirent de la NF C 15-100. Ils sont indicatifs : le dire, et rappeler qu'un électricien qualifié doit valider
l'installation avant la mise en service.

## Prérequis
`py -m pip install ezdxf matplotlib shapely` (sous Windows `py`, sinon `python3`).

## Étapes
1. Demander la liste des circuits : usage, puissance, longueur du tableau au point le plus éloigné. Demander aussi la
   distance du compteur au tableau et si un groupe électrogène est prévu. Si l'utilisateur décrit seulement la maison,
   proposer des circuits et dire ce qui a été supposé :
   - éclairage : 8 points au plus par circuit, environ 40 W par point LED ;
   - prises 16 A : 8 prises au plus par circuit, environ 200 W par prise (cuisine : 6 prises, 2 400 W) ;
   - un circuit par gros appareil : climatiseur 9 000 BTU ≈ 900 W, 12 000 BTU ≈ 1 200 W, 18 000 BTU ≈ 1 800 W,
     24 000 BTU ≈ 2 400 W ; lave-linge ≈ 2 200 W ; réfrigérateur et congélateur ≈ 500 W ; pompe 0,75 kW ≈ 1 000 W ;
     chauffe-eau ≈ 1 500 à 2 000 W ; four ≈ 2 500 W. Préférer la plaque signalétique quand elle est connue.
2. Écrire un JSON comme `exemples/villa_f4.json`.
3. Exécuter depuis le dossier du skill :
   `py scripts/generer.py donnees.json unifilaire.dxf --pdf unifilaire.pdf --png apercu.png --csv nomenclature.csv`
4. Donner la puissance installée et appelée, le courant par phase, la tranche SONABEL, la chute de tension maximale et
   la puissance du groupe s'il y en a un.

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
- `circuits` : `{id, designation, puissance (W), type, longueur (m)}`. `type` : "eclairage", "prises" ou "specialise".
  Facultatif : `phases` (1 ou 3), `courbe` ("B", "C" par défaut, "D" pour un moteur à fort démarrage), `secouru` (true si
  le circuit reste alimenté par le groupe).
- `branchement` : "mono" ou "tri". Sinon, triphasé au-delà de 30 A appelés ou dès qu'un circuit est triphasé.
- `cos_phi` (0,9), `coef_simultaneite` (0,7), `temperature_ambiante` (40 °C), `longueur_alimentation` (10 m).
- `icc_origine` : court-circuit au point de livraison en kA (3 par défaut, à confirmer par la SONABEL).
- `resistance_terre` : valeur mesurée en Ω, contrôlée par rapport à 100 Ω (différentiel de 500 mA).
- `parafoudre` : true par défaut. `groupe_electrogene` : true (puissance calculée) ou un nombre de kVA.
- `cartouche` : projet, plan, localisation, proprietaire, concu_par, verifie, date, ref (IE-01).

## Règles de calcul
- Ib = P / (230 · cos φ), ou P / (√3 · 400 · cos φ) en triphasé. Disjoncteur ≥ Ib, 10 A au moins pour l'éclairage et
  16 A pour le reste.
- Section selon le courant admissible corrigé à la température (k = 0,87 à 40 °C), augmentée si la chute de tension
  dépasse 3 % (éclairage) ou 5 % (autres), ou si le circuit est plus long que Lmax = 0,8 · 230 · S / (2 · ρ · Im).
- Au moins deux différentiels 30 mA type A, 8 circuits au plus chacun, chaque usage réparti entre eux.
- Phases équilibrées par recherche exhaustive jusqu'à 12 circuits monophasés.
- Groupe : puissance des circuits secourus × simultanéité / 0,8, plus 25 %. Faire vérifier le démarrage des
  compresseurs par le fournisseur.
- Tranches SONABEL selon la grille du 1er octobre 2023 : monophasé 1 à 3 A (type A), 5 à 15 A ou 20 à 30 A (type B) ;
  triphasé 10 à 15 A ou 20 à 30 A (type C). Au-delà, la SONABEL applique un autre tarif : la consulter.

## Limites
Pas de sélectivité détaillée, de groupement de câbles, de photovoltaïque ni de liaison équipotentielle : les signaler
si le projet en a besoin.

## Calques
E-BARRES, E-CIRCUITS, E-SYMBOLES, E-TERRE, E-TABLEAU, E-TEXTES, E-CADRE.
