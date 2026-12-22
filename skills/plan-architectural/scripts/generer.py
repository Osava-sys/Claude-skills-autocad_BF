"""Plan architectural à l'échelle depuis un JSON de pièces, portes, fenêtres et mobilier : contrôles automatiques,
tableaux des surfaces et des menuiseries, avant-métré, orientation et assainissement.

Usage : python generer.py projet.json plan.dxf [--pdf plan.pdf] [--png apercu.png] [--csv metre.csv]
Coordonnées en mètres, aux axes des murs, origine au coin inférieur gauche. Format du JSON : voir SKILL.md.
"""
import math
from ezdxf import bbox
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from planche import CART_L, FORMATS, MARGE, TA, ErreurDonnees, Planche, echelle_auto, executer, exiger, fr, g

# ------------------------------------------------------------------ blocs
def R(b, x1, y1, x2, y2):
    b.add_lwpolyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], close=True)

def blocs(doc):
    nb = doc.blocks.new
    b = nb("PORTE"); b.add_line((0, 0), (0, 1)); b.add_arc((0, 0), 1, 0, 90)
    b = nb("FENETRE")
    for y in (-0.5, -0.06, 0.06, 0.5):
        b.add_line((0, y), (1, y))
    b.add_line((0, -0.5), (0, 0.5)); b.add_line((1, -0.5), (1, 0.5))
    # chambres
    b = nb("LIT"); R(b, 0, 0, 1.4, 1.9); R(b, 0.08, 1.48, 0.66, 1.84); R(b, 0.74, 1.48, 1.32, 1.84)
    b.add_line((0, 1.25), (1.4, 0.55)); b.add_line((0, 1.4), (1.4, 1.4))
    b = nb("LIT_1P"); R(b, 0, 0, 1.0, 1.9); R(b, 0.12, 1.48, 0.88, 1.84); b.add_line((0, 1.25), (1.0, 0.7))
    b = nb("CHEVET"); R(b, 0, 0, 0.45, 0.4); b.add_circle((0.225, 0.2), 0.1)
    b = nb("PLACARD"); R(b, 0, 0, 1.6, 0.6); b.add_line((0, 0.5), (1.6, 0.5))
    for x in (0.2, 0.5, 0.8, 1.1, 1.4):
        b.add_line((x, 0.5), (x - 0.12, 0.08))
    b = nb("BUREAU"); R(b, 0, 0, 1.2, 0.6); R(b, 0.4, 0.65, 0.8, 1.05)
    # séjour
    b = nb("CANAPE"); R(b, 0, 0, 2.2, 0.9); R(b, 0, 0, 2.2, 0.22); R(b, 0, 0, 0.2, 0.9); R(b, 2.0, 0, 2.2, 0.9)
    b.add_line((0.9, 0.22), (0.9, 0.9)); b.add_line((1.3, 0.22), (1.3, 0.9))
    b = nb("FAUTEUIL"); R(b, 0, 0, 0.8, 0.8); R(b, 0, 0, 0.8, 0.2); R(b, 0, 0, 0.15, 0.8); R(b, 0.65, 0, 0.8, 0.8)
    b = nb("TABLE_BASSE"); R(b, 0, 0, 1.2, 0.6); R(b, 0.05, 0.05, 1.15, 0.55)
    b = nb("MEUBLE_TV"); R(b, 0, 0, 1.8, 0.45); b.add_line((0.2, 0.4), (1.6, 0.4))
    b = nb("TABLE_6"); R(b, 0.45, 0, 1.35, 1.8)
    for y in (0.15, 0.7, 1.25):
        R(b, 0, y, 0.4, y + 0.4); R(b, 1.4, y, 1.8, y + 0.4)
    b = nb("TABLE_4"); R(b, 0, 0.4, 1.2, 1.2)
    for cx in (0.3, 0.9):
        R(b, cx - 0.2, 0, cx + 0.2, 0.35); R(b, cx - 0.2, 1.25, cx + 0.2, 1.6)
    # sanitaires
    b = nb("WC"); R(b, 0, 0, 0.42, 0.2); b.add_ellipse((0.21, 0.45), major_axis=(0, 0.25), ratio=0.72)
    b = nb("WC_TURC"); R(b, 0, 0, 0.6, 0.8); R(b, 0.08, 0.45, 0.24, 0.72); R(b, 0.36, 0.45, 0.52, 0.72)
    b.add_ellipse((0.3, 0.22), major_axis=(0, 0.13), ratio=0.6)
    b = nb("LAVABO"); R(b, 0, 0, 0.55, 0.45); b.add_ellipse((0.275, 0.22), major_axis=(0.18, 0), ratio=0.65)
    b = nb("DOUCHE"); R(b, 0, 0, 0.9, 0.9); b.add_line((0, 0), (0.9, 0.9)); b.add_line((0, 0.9), (0.9, 0)); b.add_circle((0.45, 0.45), 0.05)
    # cuisine et buanderie
    b = nb("CUISINE_EQUIPEE"); R(b, 0, 0, 3.0, 0.6); R(b, 1.25, 0.08, 1.95, 0.52)
    b.add_line((1.6, 0.08), (1.6, 0.52)); b.add_circle((1.42, 0.3), 0.06); b.add_circle((1.78, 0.3), 0.06)
    for cx in (0.3, 0.68):
        for cy in (0.17, 0.43):
            b.add_circle((cx, cy), 0.1)
    b = nb("KITCHENETTE"); R(b, 0, 0, 1.8, 0.6); R(b, 0.1, 0.08, 0.7, 0.52)
    for cx in (1.15, 1.5):
        for cy in (0.17, 0.43):
            b.add_circle((cx, cy), 0.09)
    b = nb("REFRIGERATEUR"); R(b, 0, 0, 0.75, 0.7); b.add_line((0, 0.6), (0.75, 0.6)); b.add_line((0.375, 0), (0.375, 0.6))
    b = nb("BAC_A_LAVER"); R(b, 0, 0, 0.7, 0.6); R(b, 0.08, 0.08, 0.62, 0.35); b.add_line((0.08, 0.42), (0.62, 0.42))
    b = nb("LAVE_LINGE"); R(b, 0, 0, 0.65, 0.65); b.add_circle((0.325, 0.3), 0.22)
    # extérieur
    b = nb("VOITURE")
    b.add_lwpolyline([(0.15, 0), (1.75, 0), (1.9, 0.35), (1.9, 4.25), (1.75, 4.6), (0.15, 4.6), (0, 4.25), (0, 0.35)], close=True)
    R(b, 0.2, 1.1, 1.7, 1.9); R(b, 0.25, 3.2, 1.65, 3.8); b.add_line((0.2, 1.9), (0.25, 3.2)); b.add_line((1.7, 1.9), (1.65, 3.2))
    b = nb("ARBRE"); b.add_circle((0, 0), 1.0); b.add_circle((0, 0), 0.08)
    for k in range(8):
        a = math.radians(k * 45)
        b.add_line((0.12 * math.cos(a), 0.12 * math.sin(a)), (0.8 * math.cos(a + 0.3), 0.8 * math.sin(a + 0.3)))
    b = nb("POT_FLEURS"); b.add_circle((0, 0), 0.3); b.add_circle((0, 0), 0.15)
    b = nb("PORTAIL"); b.add_line((0, 0), (0, 1.5)); b.add_line((3, 0), (3, 1.5)); b.add_arc((0, 0), 1.5, 0, 90); b.add_arc((3, 0), 1.5, 90, 180)
    # climat, énergie, eau et assainissement
    b = nb("VENTILATEUR"); b.add_circle((0, 0), 0.12); b.add_circle((0, 0), 0.7, dxfattribs={"linetype": "DASHED"})
    for k in range(3):
        a = math.radians(90 + k * 120); b.add_line((0.12 * math.cos(a), 0.12 * math.sin(a)), (0.7 * math.cos(a), 0.7 * math.sin(a)))
    b = nb("CLIM_SPLIT"); R(b, 0, 0, 0.9, 0.22); b.add_line((0.05, 0.06), (0.85, 0.06))
    b = nb("CLIM_EXTERIEUR"); R(b, 0, 0, 0.8, 0.3); b.add_circle((0.3, 0.15), 0.12)
    def libelle(b, s, p, h):
        b.add_text(s, height=h, dxfattribs={"style": "PLAN"}).set_placement(p, align=TA.MIDDLE_CENTER)
    b = nb("GROUPE_ELECTROGENE"); R(b, 0, 0, 1.6, 0.8); libelle(b, "GE", (0.8, 0.4), 0.3)
    b = nb("CHATEAU_EAU"); R(b, 0, 0, 1.6, 1.6); b.add_circle((0.8, 0.8), 0.65); libelle(b, "CE", (0.8, 0.8), 0.3)
    b = nb("FOSSE_SEPTIQUE"); R(b, 0, 0, 2.4, 1.4); b.add_line((1.6, 0), (1.6, 1.4)); libelle(b, "FS", (0.8, 0.7), 0.35)
    b = nb("PUISARD"); b.add_circle((0, 0), 0.75); b.add_circle((0, 0), 0.65); libelle(b, "PU", (0, 0), 0.35)
    b = nb("LATRINE"); R(b, 0, 0, 1.5, 2.0); libelle(b, "LAT", (0.75, 1.0), 0.3)
    for nom, s in (("FORAGE", "F"), ("PUITS", "P")):
        b = nb(nom); b.add_circle((0, 0), 0.4); libelle(b, s, (0, 0), 0.35)

SOLS = {  # motif, échelle, angle
    "carrelage": ("NET", 2.4, 0), "parquet": ("LINE", 1.2, 0), "terrasse_bois": ("LINE", 1.2, 90),
    "gazon": ("GRASS", 0.5, 0), "beton": ("AR-CONC", 0.03, 0), "paves": ("BRICK", 0.6, 0),
}

AU_PLAFOND = {"VENTILATEUR", "CLIM_SPLIT"}                 # peuvent surplomber un meuble
EAU, ASSAINISSEMENT = {"FORAGE", "PUITS"}, {"FOSSE_SEPTIQUE", "PUISARD", "LATRINE"}
SANITAIRES = {"WC", "WC_TURC", "LAVABO", "DOUCHE", "BAC_A_LAVER"}
RESEAUX = EAU | ASSAINISSEMENT | {"CHATEAU_EAU", "GROUPE_ELECTROGENE", "CLIM_SPLIT", "CLIM_EXTERIEUR", "VENTILATEUR"}
CARDINAUX = ["nord", "nord-est", "est", "sud-est", "sud", "sud-ouest", "ouest", "nord-ouest"]
AGGLOS_M2 = 12.5                                          # agglos de 40 × 20 cm, joints compris


def rectangle(o):
    return box(o["x"], o["y"], o["x"] + o["largeur"], o["y"] + o["longueur"])


def baie(o, demi):
    """Emprise d'une porte ou fenêtre dans l'épaisseur du mur."""
    w = o["largeur"] / 2
    return box(o["x"] - w, o["y"] - demi, o["x"] + w, o["y"] + demi) if o["mur"] == "h" else \
        box(o["x"] - demi, o["y"] - w, o["x"] + demi, o["y"] + w)


def valider(d):
    exiger(d, ("pieces",), "projet")
    for i, r in enumerate(d["pieces"], 1):
        exiger(r, ("nom", "x#", "y#", "largeur#", "longueur#"), f"pièce n° {i}")
        if min(r["largeur"], r["longueur"]) <= 0: raise ErreurDonnees(f"pièce « {r['nom']} » : dimensions nulles ou négatives.")
    if all(r.get("exterieur") for r in d["pieces"]): raise ErreurDonnees("aucune pièce intérieure.")
    for genre in ("portes", "fenetres"):
        for i, o in enumerate(d.get(genre, []), 1):
            exiger(o, ("x#", "y#", "mur", "largeur#"), f"{genre}, n° {i}")
            if o["mur"] not in ("h", "v"): raise ErreurDonnees(f"{genre}, n° {i} : « mur » vaut \"h\" ou \"v\".")
    for i, m in enumerate(d.get("mobilier", []), 1): exiger(m, ("type", "x#", "y#"), f"mobilier n° {i}")
    if d.get("parcelle"): exiger(d["parcelle"], ("x#", "y#", "largeur#", "longueur#"), "parcelle")


def dessiner(d, fmt):
    te, ti = d.get("mur_exterieur", 0.20), d.get("mur_interieur", 0.15)
    pieces = d["pieces"]; interieures = [r for r in pieces if not r.get("exterieur")]; T = d.get("parcelle")
    portes, fenetres = d.get("portes", []), d.get("fenetres", [])
    outer = unary_union([rectangle(r) for r in interieures]); oB = outer.bounds
    tout = unary_union([rectangle(r) for r in pieces] + ([rectangle(T)] if T else [])).bounds

    # habillage autour du dessin, en mm : axes et cotes à gauche (24) et en haut (24), cotes à droite, voie en bas
    FL, FH = FORMATS[fmt]; zone = (MARGE + 4, MARGE + 4, FL - 2 * MARGE - CART_L - 12, FH - 2 * MARGE - 16)
    gauche, haut, droite, bas = 24, 24, 12 if T else 4, 18 if T else 4
    E = echelle_auto(tout[2] - tout[0], tout[3] - tout[1], zone[2] - gauche - droite, zone[3] - haut - bas, 1000, d.get("echelle"),
                     [20, 25, 50, 75, 100, 125, 200, 250, 500])
    if not E: return None
    p = Planche("A", [("MURS", 7, "CONTINUOUS"), ("MURS-HACHURES", 8, "CONTINUOUS"), ("PORTES", 2, "CONTINUOUS"),
                      ("FENETRES", 4, "CONTINUOUS"), ("MOBILIER", 3, "CONTINUOUS"), ("SANITAIRES", 140, "CONTINUOUS"),
                      ("RESEAUX", 6, "CONTINUOUS"), ("SOLS", 251, "CONTINUOUS"), ("JARDIN", 94, "CONTINUOUS"), ("AXES", 8, "CENTER"),
                      ("COUPES", 6, "DASHDOT"), ("PARCELLE", 30, "PHANTOM"), ("MENUISERIES", 4, "CONTINUOUS")], fmt, E, 1000)
    u, msp, alerte = p.u, p.msp, p.alertes.append
    p.centrer((tout[0] - gauche * u, tout[1] - bas * u, tout[2] + droite * u, tout[3] + haut * u), zone)
    p.cadre(d.get("titre", "VUE EN PLAN"))
    blocs(p.doc)

    # ---- parcelle et sols
    if T: p.poly(list(rectangle(T).exterior.coords)[:-1], "PARCELLE", ep=35)
    for r in pieces:
        contour = list(rectangle(r).exterior.coords)[:-1]
        if r.get("sol"):
            if r["sol"] not in SOLS: raise ErreurDonnees(f"sol « {r['sol']} » inconnu ({', '.join(SOLS)}).")
            motif, ech, ang = SOLS[r["sol"]]; vert = r["sol"] == "gazon"
            p.hachure([contour], motif, "JARDIN" if vert else "SOLS", ech, 94 if vert else 251, ang)
        if r.get("exterieur"): p.poly(contour, "PARCELLE", color=8, linetype="DASHED")
    for i, a in enumerate(interieures):
        for b in interieures[i + 1:]:
            if rectangle(a).intersection(rectangle(b)).area > 0.01: alerte(f"les pièces « {a['nom']} » et « {b['nom']} » se superposent.")

    # ---- murs
    anneaux = [q.exterior for q in getattr(outer, "geoms", [outer])]
    axes_murs = unary_union([rectangle(r).exterior for r in interieures])
    pleins = unary_union([rectangle(r).exterior.buffer(ti / 2, cap_style=2, join_style=2) for r in interieures]
                         + [a.buffer(te / 2, cap_style=2, join_style=2) for a in anneaux])
    facade = lambda o: min(a.distance(Point(o["x"], o["y"])) for a in anneaux) < 0.02
    epais = lambda o: te if facade(o) else ti
    for nom, liste in (("porte", portes), ("fenêtre", fenetres)):
        for o in liste:
            w = o["largeur"] / 2; dx, dy = (w, 0) if o["mur"] == "h" else (0, w)
            if LineString([(o["x"] - dx, o["y"] - dy), (o["x"] + dx, o["y"] + dy)]).difference(axes_murs.buffer(0.02)).length > 0.01:
                alerte(f"la {nom} en ({g(o['x'])} ; {g(o['y'])}) n'est pas entièrement sur l'axe d'un mur.")
    murs = pleins.difference(unary_union([baie(o, epais(o) / 2 + 0.02) for o in portes + fenetres]))
    for q in getattr(murs, "geoms", [murs]):
        contours = [list(a.coords)[:-1] for a in (q.exterior, *q.interiors)]
        for c in contours: p.poly(c, "MURS", ep=50)
        p.hachure(contours, "ANSI31", "MURS-HACHURES", 0.2 * u, 8)

    # ---- menuiseries
    def repere(s, q, rond):
        if rond: p.cercle(q, 2, "MENUISERIES", 18)
        else: p.poly([(q[0] + a * 2.4 * u, q[1] + b * 1.3 * u) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "MENUISERIES", ep=18)
        p.texte(s, q, 1.2, calque="MENUISERIES")
    types_p, types_f, debattements = {}, {}, []
    for o in portes:
        if o.get("type") == "baie": continue
        w, t = o["largeur"], epais(o); s = 1 if o.get("ouvre", "+") == "+" else -1; fin = o.get("charniere", "debut") == "fin"
        cle = (w, o.get("hauteur", 2.10), o.get("description", "Porte isoplane bois"))
        rep = types_p.setdefault(cle, {"rep": f"P-{len(types_p) + 1}", "n": 0}); rep["n"] += 1
        cote = w / 2 if fin else -w / 2
        if o["mur"] == "h":
            ins, rot, xs, ys, q = (o["x"] + cote, o["y"] + s * t / 2), 0, -w if fin else w, s * w, (o["x"], o["y"] - s * (t / 2 + 2.6 * u))
        else:
            ins, rot, xs, ys, q = (o["x"] + s * t / 2, o["y"] + cote), 90, -w if fin else w, -s * w, (o["x"] - s * (t / 2 + 3.6 * u), o["y"])
        msp.add_blockref("PORTE", ins, dxfattribs={"layer": p.c("PORTES"), "xscale": xs, "yscale": ys, "rotation": rot})
        secteur = Polygon([(0, 0)] + [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 91, 10)])
        secteur = affinity.rotate(affinity.scale(secteur, xs, ys, origin=(0, 0)), rot, origin=(0, 0))
        debattements.append((rep["rep"], affinity.translate(secteur, *ins))); repere(rep["rep"], q, False)
    nord = math.radians(d.get("nord", 0)); ouest = []
    for o in fenetres:
        w, t = o["largeur"], epais(o)
        cle = (w, o.get("hauteur", 1.20), o.get("allege", 1.00), o.get("description", "Naco vitrée + grille"))
        rep = types_f.setdefault(cle, {"rep": f"F-{len(types_f) + 1}", "n": 0}); rep["n"] += 1
        h = o["mur"] == "h"
        msp.add_blockref("FENETRE", (o["x"] - w / 2, o["y"]) if h else (o["x"], o["y"] - w / 2),
                         dxfattribs={"layer": p.c("FENETRES"), "xscale": w, "yscale": t, "rotation": 0 if h else 90})
        dedans = outer.contains(Point(o["x"], o["y"] + 0.2) if h else Point(o["x"] + 0.2, o["y"])); s = -1 if dedans else 1
        repere(rep["rep"], (o["x"], o["y"] + s * 5 * u) if h else (o["x"] + s * 5 * u, o["y"]), True)
        if facade(o):
            azimut = (math.degrees(math.atan2(0 if h else s, s if h else 0)) - math.degrees(nord)) % 360
            sens = CARDINAUX[round(azimut / 45) % 8]
            piece = next((r["nom"] for r in interieures if rectangle(r).buffer(0.02).contains(Point(o["x"], o["y"]))), "?")
            if "ouest" in sens: ouest.append(f"{rep['rep']} {piece} ({sens})")

    # ---- mobilier et équipements, contrôlés contre les murs, les portes et entre eux
    emprises = []
    for m in d.get("mobilier", []):
        t = m["type"].upper()
        if t not in p.doc.blocks or t.startswith("*"):
            raise ErreurDonnees(f"mobilier « {m['type']} » inconnu. Types : " + ", ".join(sorted(
                b.name.lower() for b in p.doc.blocks if b.name.isupper() and not b.name.startswith(("*", "_")) and b.name not in ("PORTE", "FENETRE"))))
        calque = "SANITAIRES" if t in SANITAIRES else "RESEAUX" if t in RESEAUX else "JARDIN" if t in ("ARBRE", "POT_FLEURS") else "MOBILIER"
        msp.add_blockref(t, (m["x"], m["y"]), dxfattribs={"layer": p.c(calque), "rotation": m.get("rot", 0)})
        b = bbox.extents(p.doc.blocks.get(t), fast=True)
        e = affinity.translate(affinity.rotate(box(b.extmin.x, b.extmin.y, b.extmax.x, b.extmax.y), m.get("rot", 0), origin=(0, 0)), m["x"], m["y"])
        if t != "PORTAIL":
            if e.intersection(murs).area > 0.005: alerte(f"{t.lower()} en ({g(m['x'])} ; {g(m['y'])}) mord sur un mur.")
            if t not in AU_PLAFOND:
                for rep, s in debattements:
                    if e.intersection(s).area > 0.01: alerte(f"{t.lower()} en ({g(m['x'])} ; {g(m['y'])}) gêne l'ouverture d'une porte {rep}.")
                for t2, e2 in emprises:
                    if t2 not in AU_PLAFOND and e.intersection(e2).area > 0.01: alerte(f"{t.lower()} et {t2.lower()} se chevauchent en ({g(m['x'])} ; {g(m['y'])}).")
        emprises.append((t, e))
    mini = d.get("distance_eau_assainissement", 25)
    for t, e in emprises:
        for t2, e2 in emprises:
            if t in EAU and t2 in ASSAINISSEMENT and e.distance(e2) < mini:
                alerte(f"{t.lower()} à {fr(e.distance(e2), 1)} m de {t2.lower()} : la distance minimale retenue est de {g(mini)} m.")

    # ---- noms, surfaces et niveaux
    surfaces, aire_baies = [], lambda r: sum(o["largeur"] * o.get("hauteur", 1.20) for o in fenetres
                                             if rectangle(r).buffer(0.02).contains(Point(o["x"], o["y"])))
    for r in pieces:
        ext = bool(r.get("exterieur")); a = rectangle(r).area if ext else rectangle(r).difference(pleins).area
        surfaces.append((r["nom"], a, ext, 0 if ext else aire_baies(r) / a))
        x = r["x"] + r["largeur"] / 2 + r.get("decalage_x", 0); y = r["y"] + r["longueur"] / 2 + r.get("decalage_y", 0)
        p.texte(r["nom"].upper(), (x, y + 2.2 * u), 2.0, largeur=r["largeur"] / u - 3)
        p.texte(f"{fr(a)} m²", (x, y - 0.8 * u), 1.5)
        niv = r.get("niveau", 0.0 if ext else d.get("niveau_interieur", 0.15))
        p.texte(f"Niv. {'±' if niv == 0 else '+' if niv > 0 else ''}{fr(niv)}", (x, y - 3.2 * u), 1.2, couleur=8)

    # ---- axes et cotes
    xs = sorted({round(v, 3) for r in interieures for v in (r["x"], r["x"] + r["largeur"])})
    ys = sorted({round(v, 3) for r in interieures for v in (r["y"], r["y"] + r["longueur"])})
    H, G = tout[3], tout[0]
    for i, x in enumerate(xs):
        p.ligne((x, oB[1] - 3 * u), (x, H + 19 * u), "AXES", 13); p.cercle((x, H + 21.5 * u), 2.5); p.texte(i + 1, (x, H + 21.5 * u), 2.2)
    for i, y in enumerate(ys):
        p.ligne((G - 19 * u, y), (oB[2] + 3 * u, y), "AXES", 13); p.cercle((G - 21.5 * u, y), 2.5); p.texte(chr(65 + i), (G - 21.5 * u, y), 2.2)
    for a, b in zip(xs, xs[1:]): p.cote((a, ys[-1]), (b, ys[-1]), (0, H + 7 * u))
    p.cote((xs[0], ys[-1]), (xs[-1], ys[-1]), (0, H + 13 * u))
    for a, b in zip(ys, ys[1:]): p.cote((xs[0], a), (xs[0], b), (G - 7 * u, 0), 90)
    p.cote((xs[0], ys[0]), (xs[0], ys[-1]), (G - 13 * u, 0), 90)
    if T:
        x0, y0, x1, y1 = rectangle(T).bounds
        p.cote((x0, y0), (x1, y0), (0, y0 - 6 * u)); p.cote((x1, y0), (x1, y1), (x1 + 6 * u, 0), 90)
        p.texte("LIMITE DE PARCELLE", ((x0 + x1) / 2, y1 + 1.8 * u), 1.3, couleur=8)
        p.ligne((x0 - 8 * u, y0 - 9.5 * u), (x1 + 8 * u, y0 - 9.5 * u), "PARCELLE", color=8)
        p.texte(d.get("voie", "VOIE"), ((x0 + x1) / 2, y0 - 13.5 * u), 3)

    # ---- coupes
    for c in d.get("coupes", []):
        exiger(c, ("nom", "p1", "p2"), "coupe"); (x1, y1), (x2, y2) = c["p1"], c["p2"]
        p.ligne((x1, y1), (x2, y2), "COUPES")
        l = math.hypot(x2 - x1, y2 - y1); ux, uy = (x2 - x1) / l * u, (y2 - y1) / l * u
        nx, ny = (-uy, ux) if c.get("sens", "+") == "+" else (uy, -ux)
        for x, y, nom, k in ((x1, y1, c["nom"], 1), (x2, y2, c["nom"] + "'", -1)):
            bx, by = x + nx * 6, y + ny * 6; p.ligne((x, y), (bx, by), "COUPES", 50, linetype="CONTINUOUS")
            p.solide([(bx + nx * 2.5, by + ny * 2.5), (bx + ux * 1.2, by + uy * 1.2), (bx - ux * 1.2, by - uy * 1.2)], "COUPES")
            q = (x - ux * 3.5 * k, y - uy * 3.5 * k); p.cercle(q, 2.5, "COUPES", linetype="CONTINUOUS"); p.texte(nom, q, 1.8)

    # ---- avant-métré
    hm = d.get("hauteur_murs", 3.0); l_ext = sum(a.length for a in anneaux); l_int = axes_murs.length - l_ext
    vide = lambda en_facade: sum(o["largeur"] * o.get("hauteur", h0) for liste, h0 in ((portes, 2.10), (fenetres, 1.20))
                                 for o in liste if facade(o) == en_facade)
    m_ext, m_int = l_ext * hm - vide(True), l_int * hm - vide(False)
    utile = sum(a for _, a, e, _ in surfaces if not e); emprise = outer.buffer(te / 2, join_style=2).area
    metre = [("Murs extérieurs, vides déduits", "m²", fr(m_ext, 1)), ("Cloisons intérieures, vides déduits", "m²", fr(m_int, 1)),
             (f"Agglos 40 × 20, {g(AGGLOS_M2)} par m² + 5 %", "u", fr(math.ceil((m_ext + m_int) * AGGLOS_M2 * 1.05), 0)),
             ("Enduit extérieur", "m²", fr(m_ext, 1)), ("Enduit intérieur", "m²", fr(m_ext + 2 * m_int, 1)),
             ("Revêtement de sol intérieur", "m²", fr(utile, 1))]

    # ---- panneau droit
    X, Y = FL - MARGE - CART_L, FH - MARGE - 5; tl = CART_L - 4
    lignes = [(n, fr(a), "" if e else f"{fr(r * 100, 0)} %") for n, a, e, r in surfaces]
    pied = [f"Surface utile {fr(utile)} m²  ·  emprise au sol {fr(emprise)} m²"]
    ces = emprise / rectangle(T).area if T else None
    if T: pied.append(f"Parcelle {fr(rectangle(T).area)} m²  ·  espace libre {fr(rectangle(T).area - emprise)} m²  ·  CES {fr(ces * 100, 1)} %")
    p.nord(X + tl - 9, Y - 12, d.get("nord", 0))
    Y = p.tableau(X, Y, "SURFACES", [("LOCAL", 56, "g"), ("SURFACE (m²)", 22, "d"), ("FENÊTRES / SOL", 20, "c")], lignes, pied=pied)
    Y = min(Y, FH - MARGE - 34)
    if types_p:
        Y = p.tableau(X, Y, "PORTES", [("REP.", 12, "c"), ("LARG.", 14, "c"), ("HAUT.", 14, "c"), ("NB", 10, "c"), ("DESCRIPTION", tl - 50, "g")],
                      [(v["rep"], fr(k[0]), fr(k[1]), v["n"], k[2]) for k, v in types_p.items()])
    if types_f:
        Y = p.tableau(X, Y, "FENÊTRES", [("REP.", 12, "c"), ("LARG.", 14, "c"), ("HAUT.", 14, "c"), ("ALLÈGE", 14, "c"), ("NB", 10, "c"), ("DESCRIPTION", tl - 64, "g")],
                      [(v["rep"], fr(k[0]), fr(k[1]), fr(k[2]), v["n"], k[3]) for k, v in types_f.items()])
    Y = p.tableau(X, Y, f"AVANT-MÉTRÉ (murs de {fr(hm)} m)", [("DÉSIGNATION", tl - 40, "g"), ("UNITÉ", 14, "c"), ("QUANTITÉ", 26, "d")], metre)
    notes = d.get("notes", ["Cotes en mètres, aux axes des murs ; elles priment sur le dessin et sont à vérifier sur le chantier.",
                            f"Murs en agglos de ciment creux : extérieurs {fr(te * 100, 0)} cm, intérieurs {fr(ti * 100, 0)} cm, enduits compris."])
    if ouest: notes = notes + ["Baies au soleil de l'après-midi, à protéger (auvent, brise-soleil, arbre) : " + ", ".join(ouest) + "."]
    legende = {"FOSSE_SEPTIQUE": "FS fosse septique", "PUISARD": "PU puisard", "LATRINE": "LAT latrine", "FORAGE": "F forage", "PUITS": "P puits",
               "CHATEAU_EAU": "CE château d'eau", "GROUPE_ELECTROGENE": "GE groupe électrogène"}
    presents = [v for k, v in legende.items() if any(t == k for t, _ in emprises)]
    if presents: notes = notes + ["Équipements : " + ", ".join(presents) + "."]
    Y = p.notes(X, Y, "NOTES", notes, tl)
    p.limite(Y)
    M = d.get("cartouche", {})
    p.cartouche([("PROJET", M.get("projet", "MAISON D'HABITATION")), ("PLAN", M.get("plan", "VUE EN PLAN – REZ-DE-CHAUSSÉE")),
                 ("LOCALISATION", M.get("localisation")), ("PROPRIÉTAIRE", M.get("proprietaire"))],
                [("CONÇU PAR", M.get("concu_par")), ("VÉRIFIÉ", M.get("verifie")), ("DATE", M.get("date"))], M.get("ref", "A-01"))
    p.csv = [["rubrique", "désignation", "unité", "quantité"]]
    p.csv += [["surface", n, "m²", fr(a).replace(" ", "")] for n, a, _, _ in surfaces]
    p.csv += [["porte", f"{v['rep']} {fr(k[0])} × {fr(k[1])} {k[2]}", "u", v["n"]] for k, v in types_p.items()]
    p.csv += [["fenêtre", f"{v['rep']} {fr(k[0])} × {fr(k[1])} {k[3]}", "u", v["n"]] for k, v in types_f.items()]
    p.csv += [["avant-métré", n, un, q.replace(" ", "")] for n, un, q in metre]
    p.resume = (f"Surface utile {fr(utile)} m² | emprise {fr(emprise)} m²" + (f" | CES {fr(ces * 100, 1)} %" if T else "")
                + f" | {sum(v['n'] for v in types_p.values())} portes, {len(fenetres)} fenêtres | {metre[2][2]} agglos | échelle 1/{E} sur {fmt}")
    return p


if __name__ == "__main__":
    executer(dessiner, valider)
