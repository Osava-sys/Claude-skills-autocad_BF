# Skills de DAO pour Claude, version Burkina Faso

Cinq skills qui font dessiner à Claude des plans techniques à l'échelle, en DXF (AutoCAD, LibreCAD, QCAD, DraftSight) et
en PDF, à partir d'une simple demande en français. Les règles, les unités et les exemples sont ceux du Burkina Faso, et
la plupart conviennent aux autres pays francophones d'Afrique de l'Ouest.

[![Tests](https://github.com/Osava-sys/Claude-skills-autocad_BF/actions/workflows/tests.yml/badge.svg)](https://github.com/Osava-sys/Claude-skills-autocad_BF/actions/workflows/tests.yml)

AutoCAD n'est pas nécessaire : Python suffit pour produire les fichiers, et LibreCAD (gratuit) pour les modifier.

| Skill | Ce qu'il produit | Adaptation locale |
|---|---|---|
| [`plan-de-bornage`](skills/plan-de-bornage/SKILL.md) | Plan et tableau de bornage, coordonnées GPS, fichier Google Earth | BFTM, UTM 30N et 31N, superficie en ha a ca |
| [`plan-architectural`](skills/plan-architectural/SKILL.md) | Vue en plan cotée, menuiseries, surfaces, avant-métré | Agglos, nacos, forage, latrine, fosse, façade ouest |
| [`profil-en-long`](skills/profil-en-long/SKILL.md) | Profil, ligne rouge, cubatures, épure des terres | Cotes NGB, valeurs du ministère des Infrastructures |
| [`bride-mecanique`](skills/bride-mecanique/SKILL.md) | Plan de définition, boulonnerie, masse | EN 1092-1 PN 10 et PN 16 (adduction d'eau, pompage) |
| [`schema-unifilaire`](skills/schema-unifilaire/SKILL.md) | Bilan de puissance, schéma, nomenclature | SONABEL, schéma TT, 40 °C, groupe électrogène, foudre |

## Aperçus

| | |
|---|---|
| ![Plan de bornage d'une parcelle à Ouagadougou](apercus/parcelle_ouaga.png) | ![Vue en plan d'une villa F3](apercus/villa_f3.png) |
| ![Profil en long d'une piste rurale](apercus/piste_rurale.png) | ![Bride DN 100 PN 16](apercus/bride_dn100_pn16.png) |
| ![Schéma unifilaire d'une villa F4 avec trois climatiseurs](apercus/villa_f4.png) | ![Champ levé par cheminement](apercus/cheminement_champ.png) |

Le fond sombre est celui de l'aperçu à l'écran. Le PDF sort en noir et gris sur blanc, aux dimensions du papier.

## Installation

Il faut d'abord [Python](https://www.python.org/downloads/) 3.10 ou plus récent et trois bibliothèques :

```
py -m pip install ezdxf matplotlib shapely
```

Sous Linux ou macOS, remplacer `py` par `python3`.

**Claude Code, en plugin (conseillé).** Dans Claude Code :

```
/plugin marketplace add Osava-sys/Claude-skills-autocad_BF
/plugin install autocad-bf@osava-autocad
```

**Claude Code, par copie.** Copier les dossiers voulus de `skills/` dans `~/.claude/skills/`
(`C:\Users\<nom>\.claude\skills\` sous Windows), puis relancer Claude Code.

**Application Claude.** Télécharger un fichier de [`zips/`](zips) et l'ajouter dans les réglages des skills. L'exécution de
code doit être activée, et les trois bibliothèques doivent pouvoir s'y installer. Cette voie n'a pas encore été testée.

## Utilisation

Décrire le besoin en français, par exemple :

- « Fais le plan de bornage de ce champ à partir de mon carnet de cheminement, en BFTM. »
- « Dessine une villa F3 sur une parcelle de 15 × 20 m à Ouagadougou, avec un forage et une fosse septique. »
- « Trace le profil en long de cette piste, vitesse de référence 40 km/h, chaussée de 30 cm. »
- « Plan de la bride DN 200 PN 10 à souder en bout, avec la boulonnerie. »
- « Schéma unifilaire d'une villa F4 avec 3 climatiseurs et un groupe de secours. »

Chaque générateur s'emploie aussi sans Claude :

```
py skills/schema-unifilaire/scripts/generer.py skills/schema-unifilaire/exemples/villa_f4.json villa.dxf --pdf villa.pdf --png villa.png --csv materiel.csv
```

Le script affiche les résultats, puis une ligne « À VÉRIFIER » par point douteux : fermeture hors tolérance, forage trop
près d'une fosse, rayon insuffisant, déséquilibre des phases…

## Différences avec le projet d'origine

Ce dépôt part de [autocad-claude-skills](https://github.com/santmun/autocad-claude-skills) de Santiago (licence MIT).
Les principaux apports :

- **Échelle réelle.** L'échelle du cartouche est celle du papier, choisie parmi les échelles usuelles, avec passage
  automatique au format supérieur (A4 à A0) et une présentation DXF prête à imprimer.
- **Bornage.** Conversion BFTM et UTM, lecture d'un cheminement avec fermeture et compensation, CSV et KML.
- **Architecture.** Contrôle des erreurs de plan, distance entre point d'eau et assainissement, avant-métré.
- **Profil en long.** Volumes jusqu'au fond de forme, contrôle des déclivités et des rayons, points bas, épure des terres.
- **Brides.** Cotes tirées de la désignation (DN 15 à 400, types 01, 05, 11 et 12), boulonnerie et masse.
- **Électricité.** Court-circuit et longueurs protégées, répartition des différentiels, parafoudre, groupe et nomenclature.

## Limites

Ces plans aident à concevoir et à préparer un dossier ; ils n'engagent aucun professionnel. Un bornage se fait signer par
un géomètre-expert, une installation électrique se fait contrôler par un électricien qualifié, et une structure demande
un bureau d'études. Les valeurs reprises de textes officiels sont citées dans [`docs/references.md`](docs/references.md),
avec ce qui reste à confirmer. Les noms et les parcelles des exemples sont fictifs.

## Développement

```
py -m pip install -r requirements.txt
py outils/assembler.py             # recopie commun/planche.py et refait les zips ; --apercus redessine les images
py -m unittest discover -s tests
```

`commun/planche.py` contient ce que les cinq skills partagent (cadre, cartouche, tableaux, échelle, exports). Il est
recopié dans chaque skill pour que chacun reste installable seul : modifier l'original, puis lancer l'assembleur.

## Licence

[MIT](LICENSE).
