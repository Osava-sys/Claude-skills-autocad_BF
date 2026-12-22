"""Plan de définition d'une bride à l'échelle : vue de face, coupe A-A, cotes, tolérances, boulonnerie et masse.
Dimensions EN 1092-1 (PN 10 et PN 16, types 01, 05, 11, 12) intégrées, ou bride sur mesure.

Usage : python generer.py donnees.json bride.dxf [--pdf bride.pdf] [--png apercu.png] [--csv nomenclature.csv]
Format du JSON : voir SKILL.md.
"""
import math
from shapely.geometry import Polygon
from planche import CART_L, FORMATS, MARGE, TA, ErreurDonnees, Planche, echelle_auto, executer, exiger, fr, g

# EN 1092-1:2018, tableaux 12 (PN 10) et 13 (PN 16) ; d1 et f1 : portée de joint forme B.
# DN: (D, K, L, nombre, vis, A, B1, C01, C11/12, C05, H12, H11, H3, N1, N2, S, d1, f1)
PN16 = {
    15: (95, 65, 14, 4, 12, 21.3, 22.0, 14, 16, 16, 22, 38, 6, 32, 35, 2.0, 45, 2),
    20: (105, 75, 14, 4, 12, 26.9, 27.5, 16, 18, 18, 26, 40, 6, 40, 45, 2.3, 58, 2),
    25: (115, 85, 14, 4, 12, 33.7, 34.5, 16, 18, 18, 28, 40, 6, 46, 52, 2.6, 68, 2),
    32: (140, 100, 18, 4, 16, 42.4, 43.5, 18, 18, 18, 30, 42, 6, 56, 60, 2.6, 78, 2),
    40: (150, 110, 18, 4, 16, 48.3, 49.5, 18, 18, 18, 32, 45, 7, 64, 70, 2.6, 88, 3),
    50: (165, 125, 18, 4, 16, 60.3, 61.5, 20, 18, 18, 28, 45, 8, 74, 84, 2.9, 102, 3),
    65: (185, 145, 18, 8, 16, 76.1, 77.5, 20, 18, 18, 32, 45, 10, 92, 104, 2.9, 122, 3),
    80: (200, 160, 18, 8, 16, 88.9, 90.5, 20, 20, 20, 34, 50, 10, 105, 118, 3.2, 138, 3),
    100: (220, 180, 18, 8, 16, 114.3, 116.0, 22, 20, 20, 40, 52, 12, 131, 140, 3.6, 158, 3),
    125: (250, 210, 18, 8, 16, 139.7, 141.5, 22, 22, 22, 44, 55, 12, 156, 168, 4.0, 188, 3),
    150: (285, 240, 22, 8, 20, 168.3, 170.5, 24, 22, 22, 44, 55, 12, 184, 195, 4.5, 212, 3),
    200: (340, 295, 22, 12, 20, 219.1, 221.5, 26, 24, 24, 44, 62, 16, 235, 246, 6.3, 268, 3),
    250: (405, 355, 26, 12, 24, 273.0, 276.5, 29, 26, 26, 46, 70, 16, 292, 298, 6.3, 320, 3),
    300: (460, 410, 26, 12, 24, 323.9, 327.5, 32, 28, 28, 46, 78, 16, 344, 350, 7.1, 378, 4),
    350: (520, 470, 26, 16, 24, 355.6, 359.5, 35, 30, 30, 57, 82, 16, 390, 400, 8.0, 438, 4),
    400: (580, 525, 30, 16, 27, 406.4, 411.0, 38, 32, 32, 63, 85, 16, 445, 456, 8.0, 490, 4)}
PN10 = {dn: v for dn, v in PN16.items() if dn <= 150} | {
    200: (340, 295, 22, 8, 20, 219.1, 221.5, 24, 24, 24, 44, 62, 16, 234, 246, 6.3, 268, 3),
    250: (395, 350, 22, 12, 20, 273.0, 276.5, 26, 26, 26, 46, 68, 16, 292, 298, 6.3, 320, 3),
    300: (445, 400, 22, 12, 20, 323.9, 327.5, 26, 26, 26, 46, 68, 16, 342, 350, 7.1, 370, 4),
    350: (505, 460, 22, 16, 20, 355.6, 359.5, 30, 26, 26, 53, 68, 16, 385, 400, 7.1, 430, 4),
    400: (565, 515, 26, 16, 24, 406.4, 411.0, 32, 26, 26, 57, 72, 16, 440, 456, 7.1, 482, 4)}
NORME = {10: PN10, 16: PN16}
TYPES = {"01": "PLATE À SOUDER", "05": "PLEINE", "11": "À COLLERETTE À SOUDER EN BOUT", "12": "À COLLERETTE À EMMANCHER ET SOUDER"}
ECROU = {10: 8.4, 12: 10.8, 16: 14.8, 20: 18, 24: 21.5, 27: 23.8, 30: 25.6, 33: 28.7, 36: 31}   # ISO 4032, hauteur
RONDELLE = {10: 2, 12: 2.5, 16: 3, 20: 3, 24: 4, 27: 4, 30: 4, 33: 5, 36: 5}                    # ISO 7089, épaisseur
TROU_VIS = {11: 10, 14: 12, 18: 16, 22: 20, 26: 24, 30: 27, 33: 30, 36: 33, 39: 36}


def cotes_norme(dn, pn, typ):
    if pn not in NORME: raise ErreurDonnees(f"PN {pn} absent de la table intégrée (PN 10 et 16) : donner les cotes de la norme.")
    if typ not in TYPES: raise ErreurDonnees(f"type « {typ} » inconnu : {', '.join(TYPES)}.")
    if dn not in NORME[pn]: raise ErreurDonnees(f"DN {dn} absent de la table : {', '.join(map(str, NORME[pn]))}.")
    D, K, L, n, vis, A, B1, c01, c11, c05, h12, h11, h3, n1, n2, S, d1, f1 = NORME[pn][dn]
    q = dict(D_ext=D, D_percage=K, d_trou=L, n_trous=n, vis=vis, D_portee=d1, h_portee=f1)
    q |= {"01": dict(epaisseur=c01, D_alesage=B1), "05": dict(epaisseur=c05, D_alesage=0),
          "11": dict(epaisseur=c11, D_alesage=round(A - 2 * S, 1), D_collerette=n1, L_totale=h11, D_bout=A, L_bout=h3),
          "12": dict(epaisseur=c11, D_alesage=B1, D_collerette=n2, L_totale=h12)}[typ]
    return q


def valider(d):
    if "DN" in d:
        exiger(d, ("DN#", "PN#"), "bride"); d.setdefault("type", "11")
        for k, v in cotes_norme(d["DN"], d["PN"], str(d["type"]).zfill(2)).items(): d.setdefault(k, v)
        typ = str(d["type"]).zfill(2)
        d.setdefault("titre", f"BRIDE {TYPES[typ]} DN {d['DN']} PN {d['PN']}")
        d.setdefault("norme", f"EN 1092-1 / {typ} / B / DN {d['DN']} / PN {d['PN']}")
    exiger(d, ("D_ext#", "D_percage#", "n_trous#", "d_trou#", "epaisseur#"), "bride (ou donner DN, PN et type)")
    d.setdefault("D_alesage", 0); d.setdefault("D_portee", 0); d.setdefault("h_portee", 0)
    if not d.get("D_collerette"): d["D_collerette"], d["L_totale"] = 0, d["epaisseur"]
    d.setdefault("L_totale", d["epaisseur"])
    D, K, L, n, C = (d[k] for k in ("D_ext", "D_percage", "d_trou", "n_trous", "epaisseur"))
    if n < 3 or int(n) != n: raise ErreurDonnees("« n_trous » : au moins 3, en nombre entier.")
    regles = [(K + L < D, "les trous débordent du bord extérieur"), (K - L > d["D_alesage"], "les trous coupent l'alésage"),
              (K * math.sin(math.pi / n) > L, "les trous se chevauchent"), (0 <= d["h_portee"] < C, "la portée de joint dépasse l'épaisseur"),
              (d["L_totale"] >= C, "la longueur totale est inférieure à l'épaisseur"), (d["D_portee"] < D, "la portée dépasse le diamètre extérieur"),
              (not d["D_collerette"] or d["D_alesage"] < d["D_collerette"], "l'alésage dépasse la collerette")]
    for ok, s in regles:
        if not ok: raise ErreurDonnees(f"géométrie impossible : {s}.")


def profil(d):
    """Demi-section (x depuis la face de joint, rayon). L'épaisseur C comprend la portée de joint, comme dans l'EN 1092-1."""
    ri, R, C, f = d["D_alesage"] / 2, d["D_ext"] / 2, d["epaisseur"], d["h_portee"]
    pts = [(0, ri)] + ([(0, d["D_portee"] / 2), (f, d["D_portee"] / 2)] if f else []) + [(f, R), (C, R)]
    if d["D_collerette"]:
        rc, Lt = d["D_collerette"] / 2, d["L_totale"]; pts.append((C, rc))
        pts += [(Lt - d.get("L_bout", 0), d["D_bout"] / 2), (Lt, d["D_bout"] / 2)] if d.get("D_bout") else [(Lt, rc)]
    return pts + [(pts[-1][0], ri)]


def masse(d):
    """Théorème de Guldin sur la demi-section, trous déduits."""
    q = Polygon(profil(d)); f, C = d["h_portee"], d["epaisseur"]
    vol = 2 * math.pi * q.centroid.y * q.area - d["n_trous"] * math.pi / 4 * d["d_trou"] ** 2 * (C - f)
    return vol * d.get("masse_volumique", 7.85) / 1e6


def boulon(d):
    """Vis d'un assemblage de deux brides identiques, joint de 3 mm : (diamètre, longueur arrondie aux 5 mm)."""
    vis = d.get("vis") or TROU_VIS.get(d["d_trou"])
    if vis not in ECROU: return None
    L = 2 * d["epaisseur"] + d.get("joint", 3) + 2 * RONDELLE[vis] + ECROU[vis] + vis / 3
    return vis, math.ceil(L / 5) * 5


def dessiner(d, fmt):
    D, K, n, L, C, f = (d[k] for k in ("D_ext", "D_percage", "n_trous", "d_trou", "epaisseur", "h_portee"))
    n = int(n); R, Rb, Lt, col, ri = D / 2, K / 2, d["L_totale"], d["D_collerette"], d["D_alesage"] / 2
    FL, FH = FORMATS[fmt]; bas = MARGE + 64; zone = (MARGE + 5, bas, FL - 2 * MARGE - 10, FH - MARGE - 14 - bas)
    fixe_l, fixe_h = 132, 46                              # mm : cotes, intervalle entre les vues, titres
    E = next((e for e in ([d["echelle"]] if d.get("echelle") else [0.2, 0.5, 1, 2, 5, 10, 20])
              if (D + Lt) / e + fixe_l <= zone[2] and D / e + fixe_h <= zone[3]), None)
    if not E: return None
    p = Planche("M", [("VISIBLE", 7, "CONTINUOUS"), ("CACHE", 8, "HIDDEN"), ("AXES", 1, "CENTER"), ("HACHURES", 4, "CONTINUOUS")], fmt, E, 1)
    u = p.u; titre = d.get("titre", "BRIDE")
    for k, v in dict(dimdec=1, dimzin=8).items(): p.doc.dimstyles.get("PLAN").dxf.set(k, v)
    X = R + 72 * u                                        # abscisse de la face de joint dans la coupe
    p.centrer((-R - 10 * u, -R - 26 * u, X + Lt + 40 * u, R + 18 * u), zone)
    p.cadre(titre)

    # ---- vue de face, côté joint, centrée en (0, 0)
    for r in {R, d["D_portee"] / 2, ri} - {0}: p.cercle((0, 0), r / u, "VISIBLE", 50)
    if col: p.cercle((0, 0), col / 2 / u, "CACHE")
    p.cercle((0, 0), Rb / u, "AXES", 13)
    for k in range(n):
        a = math.pi / 2 + math.pi / n + math.tau * k / n; c, s = math.cos(a), math.sin(a)
        p.cercle((Rb * c, Rb * s), L / 2 / u, "VISIBLE", 50); l = L / 2 + 2 * u
        p.ligne(((Rb - l) * c, (Rb - l) * s), ((Rb + l) * c, (Rb + l) * s), "AXES", 13)
    e = R + 5 * u
    p.ligne((-e, 0), (e, 0), "AXES", 13); p.ligne((0, -e), (0, e), "AXES", 13)
    for s in (1, -1):
        p.ligne((0, s * (e + 6 * u)), (0, s * (e + 1 * u)), "VISIBLE", 70); p.texte("A", (3.5 * u, s * (e + 4 * u)), 3)
    p.msp.add_diameter_dim(center=(0, 0), radius=R, angle=205, dimstyle="PLAN", override={"dimtoh": 1},
                           dxfattribs={"layer": p.c("COTES")}).render()
    a = math.pi / 2 - math.pi / n; h = (Rb * math.cos(a) + L / 2 * 0.71, Rb * math.sin(a) + L / 2 * 0.71)
    coude = (max(R * 0.75, h[0] + 6 * u), R + 9 * u)
    p.msp.add_leader([h, coude, (coude[0] + 5 * u, coude[1])], dimstyle="PLAN", dxfattribs={"layer": p.c("COTES")})
    p.texte(f"{n} trous Ø{g(L)} équirépartis", (coude[0] + 6 * u, coude[1] + 1.6 * u), 2.2, TA.MIDDLE_LEFT)
    p.texte(f"sur Ø{g(K)}", (coude[0] + 6 * u, coude[1] - 1.6 * u), 2.2, TA.MIDDLE_LEFT)
    p.texte("VUE DE FACE", (0, -R - 21 * u), 2.8)

    # ---- coupe A-A : les trous, à cheval sur les axes, sont ramenés dans le plan de coupe
    for s in (1, -1):
        q = [(X + x, s * r) for x, r in profil(d)]
        trou = [(X + f, s * (Rb - L / 2)), (X + C, s * (Rb - L / 2)), (X + C, s * (Rb + L / 2)), (X + f, s * (Rb + L / 2))]
        p.poly(q, "VISIBLE", bool(ri), 50)              # bride pleine : pas de trait sur l'axe
        p.poly(trou, "VISIBLE", ep=50); p.hachure([q, trou], "ANSI31", "HACHURES", 0.7 * u, 4)
        p.ligne((X - 3 * u, s * Rb), (X + C + 3 * u, s * Rb), "AXES", 13)
    if ri: p.ligne((X, ri), (X, -ri), "VISIBLE", 50); p.ligne((X + Lt, ri), (X + Lt, -ri), "VISIBLE", 50)
    p.ligne((X - 5 * u, 0), (X + Lt + 5 * u, 0), "AXES", 13)
    p.cote((X, -R if not f else -d["D_portee"] / 2), (X + C, -R), (0, -R - 7 * u))
    if col: p.cote((X, -ri), (X + Lt, -(d.get("D_bout") or col) / 2), (0, -R - 14 * u))
    if f: p.cote((X, d["D_portee"] / 2), (X + f, R), (0, R + 6 * u))
    droite, k = X + Lt + 8 * u, 0
    for x, dia in ((X + Lt, d.get("D_bout")), (X + C, col), (X + C, D)):
        if dia: p.cote((x, -dia / 2), (x, dia / 2), (droite + k * 9 * u, 0), 90, "Ø<>"); k += 1
    k = 0
    for dia in (2 * ri, d["D_portee"]):
        if dia: p.cote((X, -dia / 2), (X, dia / 2), (X - (8 + k * 9) * u, 0), 90, "Ø<>"); k += 1
    etat = d.get("etat_surface", "Ra 3,2 à 12,5 µm")
    if f:
        q = (X - 24 * u, R + 7 * u); p.ligne((X, d["D_portee"] / 2 - 2 * u), q, "COTES", 18)
        p.ligne(q, (q[0] - 1.5 * u, q[1] + 2.6 * u), "COTES", 18); p.ligne(q, (q[0] + 3 * u, q[1] + 5.2 * u), "COTES", 18)
        p.ligne((q[0] + 3 * u, q[1] + 5.2 * u), (q[0] + 22 * u, q[1] + 5.2 * u), "COTES", 18)
        p.texte(etat, (q[0] + 4 * u, q[1] + 5.8 * u), 1.7, TA.BOTTOM_LEFT, largeur=18)
    p.texte("COUPE A-A", (X + Lt / 2, -R - 21 * u), 2.8)

    # ---- bandeau inférieur
    kg, vis = masse(d), boulon(d); y = bas - 4
    libre = FL - 2 * MARGE - CART_L - 10
    notes = d.get("notes", ["Cotes en millimètres. L'épaisseur comprend la portée de joint.", "Ébavurer et casser les angles vifs.",
                            *([f"Portée de joint à rainures concentriques ou spiralées, {etat}."] if f else []),
                            "Trous à cheval sur les axes principaux, ramenés dans le plan de coupe.",
                            "Marquage sur la périphérie : fabricant, DN, PN, type, matière et n° de coulée.",
                            "Projection européenne (1er dièdre)."])
    p.notes(MARGE + 5, y, "NOTES", notes, libre * 0.42 - 4)
    xt = MARGE + 5 + libre * 0.42
    lignes = [("0,5 à 6", "± 0,1"), ("> 6 à 30", "± 0,2"), ("> 30 à 120", "± 0,3"), ("> 120 à 400", "± 0,5"), ("> 400 à 1000", "± 0,8")]
    p.tableau(xt, y, "TOLÉRANCES ISO 2768-m (mm)", [("DIMENSION", 26, "c"), ("ÉCART", 18, "c")], lignes)
    p.csv = [["désignation", "quantité", "matière ou classe", "observation"],
             [titre, 1, d.get("matiere", ""), f"{fr(kg)} kg"]]
    if vis:
        classe = d.get("classe_vis", "8.8")
        b = [("Vis H", f"M{vis[0]} × {vis[1]}", n), ("Écrou H", f"M{vis[0]}", n), ("Rondelle plate", f"M{vis[0]}", 2 * n), ("Joint plat", f"ép. {g(d.get('joint', 3))}", 1)]
        p.tableau(xt + 50, y, "BOULONNERIE PAR ASSEMBLAGE", [("PIÈCE", 26, "g"), ("DIMENSION", 22, "c"), ("NB", 10, "c")], b,
                  pied=[f"Deux brides identiques, classe {classe}"])
        p.csv += [[f"{a} {c}", q, classe if a != "Joint plat" else "", "par assemblage"] for a, c, q in b]
    p.tableau(FL - MARGE - CART_L, y, "", [("MATIÈRE", 52, "c"), ("MASSE CALCULÉE", 34, "c"), ("MASSE VOLUMIQUE", 32, "c")],
              [(d.get("matiere", "-"), f"{fr(kg)} kg", f"{g(d.get('masse_volumique', 7.85))} g/cm³")], h=1.9, pas=5)
    M = d.get("cartouche", {}); ech = f"{g(1 / E)}:1" if E < 1 else f"1:{g(E)}"
    p.cartouche([("PIÈCE", titre), ("NORME", d.get("norme", "SUR MESURE")), ("PROJET", M.get("projet")), ("LOCALISATION", M.get("localisation"))],
                [("DESSINÉ", M.get("dessine_par")), ("VÉRIFIÉ", M.get("verifie")), ("DATE", M.get("date"))], M.get("ref", "M-01"), ech)
    p.resume = (f"{titre} | masse {fr(kg)} kg" + (f" | {n} vis M{vis[0]} × {vis[1]} par assemblage" if vis else "") + f" | échelle {ech} sur {fmt}")
    return p


if __name__ == "__main__":
    executer(dessiner, valider)
