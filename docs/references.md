# Références et points à confirmer

## Topographie

- [Décret n° 2012-443 du 24 mai 2012](https://faolex.fao.org/docs/pdf/bkf139523.pdf) : système BFTM (ITRF 2008, ellipsoïde
  GRS80, méridien central 1°30' O, X0 = 600 000 m, Y0 = 0, k0 = 0,9996), altitudes rattachées au Nivellement Général du
  Burkina, obligation de rattachement des travaux.
- Conversions vérifiées au millimètre avec PROJ (pyproj) sur des points de Ouagadougou, Bobo-Dioulasso et Fada N'Gourma.
- **À confirmer** : la tolérance de fermeture (1/2000 par défaut) n'est pas tirée d'un texte burkinabè. Reprendre celle du
  cahier des charges.

## Architecture

- [Distances de sécurité entre latrines et points d'eau, DEW Point, 2009](https://assets.publishing.service.gov.uk/media/57a08b3c40f0b652dd000ba6/DEWPoint_A0304_Nov2009_National_regulations_safe_distance_latrines.pdf) :
  25 m cités pour le Burkina Faso. Source indirecte : **à confirmer** avec le service d'hygiène.
- Avant-métré : 12,5 agglos de 40 × 20 cm par m² (joints compris) et 5 % de casse, valeurs usuelles.

## Routes et pistes

- [Communication du ministère des Infrastructures à l'AIPCR, mars 2006](https://www.piarc.org/ressources/documents/897,Communication-de-Mr-Zebret-Burkina.pdf) :
  déclivités et rayons en profil en long selon la vitesse de référence. **À confirmer** : une version plus récente peut exister.

## Tuyauterie

- EN 1092-1:2018, relevée dans les tableaux publiés par Savoy Piping
  ([PN 10](https://www.savoypipinginc.com/material-data-sheet/en-1092-1-pn-10-dimension-weight-flanges.pdf),
  [PN 16](https://www.savoypipinginc.com/material-data-sheet/en-1092-1-pn-16-dimension-weight-flanges.pdf)) et, pour la
  portée de joint, par Wermac ([PN 10](https://wermac.org/din/dim_wn_flg_pn10.html), [PN 16](https://wermac.org/din/dim_wn_flg_pn16.html)).
- **À confirmer** sur la norme elle-même avant fabrication. Le skill compte la portée de joint dans l'épaisseur ; les masses
  obtenues sont proches de celles des catalogues.

## Électricité

- [Grille tarifaire de la SONABEL au 1er octobre 2023](https://eis.ecowas.int/assets/front/medias/doc/media_20230913095016.pdf) :
  tranches d'intensité en basse tension.
- NF C 15-100 : principes de calcul (courants admissibles, chute de tension, différentiels, longueurs protégées). La norme
  n'est pas reproduite ici.
- **À confirmer** : le courant de court-circuit au point de livraison (3 kA par défaut) auprès de la SONABEL. Le parafoudre
  est un conseil lié au climat, sans texte burkinabè trouvé qui l'impose.

## Projet d'origine

- [autocad-claude-skills](https://github.com/santmun/autocad-claude-skills), Santiago, licence MIT.
