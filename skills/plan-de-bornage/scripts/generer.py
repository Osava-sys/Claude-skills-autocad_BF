"""Plan de bornage à l'échelle : polygone, tableau de bornage, angles, quadrillage, riverains, coordonnées
géographiques, fermeture du cheminement, exports CSV et KML (Google Earth).

Usage : python generer.py donnees.json plan.dxf [--pdf plan.pdf] [--png apercu.png] [--csv bornes.csv] [--kml parcelle.kml]
Format du JSON : voir SKILL.md.
"""
import math, os, re, sys
from html import escape
from shapely.geometry import Polygon
from planche import CART_L, FORMATS, MARGE, TA, ErreurDonnees, Planche, echelle_auto, executer, exiger, fr, lire_csv

# a, 1/f, méridien central, E0, k0. BFTM : décret n° 2012-443 du 24 mai 2012, art. 7 (ITRF 2008, ellipsoïde GRS80).
SYSTEMES = {"UTM30N": (6378137, 298.257223563, -3, 500000, 0.9996, "UTM zone 30N – WGS 84"),
            "UTM31N": (6378137, 298.257223563, 3, 500000, 0.9996, "UTM zone 31N – WGS 84"),
            "BFTM": (6378137, 298.257222101, -1.5, 600000, 0.9996, "BFTM – ITRF 2008")}
BURKINA = (-5.6, 9.3, 2.5, 15.2)                          # lon min, lat min, lon max, lat max


def series(systeme):
    a, fi = SYSTEMES[systeme][:2]; f = 1 / fi; n = f / (2 - f)
    return (a / (1 + n) * (1 + n**2 / 4 + n**4 / 64), 2 * math.sqrt(n) / (1 + n),
            (n / 2 - 2 / 3 * n**2 + 5 / 16 * n**3, 13 / 48 * n**2 - 3 / 5 * n**3, 61 / 240 * n**3),
            (n / 2 - 2 / 3 * n**2 + 37 / 96 * n**3, n**2 / 48 + n**3 / 15, 17 / 480 * n**3),
            (2 * n - 2 / 3 * n**2 - 2 * n**3, 7 / 3 * n**2 - 8 / 5 * n**3, 56 / 15 * n**3))


def vers_geo(x, y, systeme):
    """Mercator transverse → longitude, latitude en degrés (séries de Krüger, précision inférieure au mm)."""
    _, _, l0, e0, k0, _ = SYSTEMES[systeme]; A, _, _, beta, delta = series(systeme)
    xi, eta = y / (k0 * A), (x - e0) / (k0 * A)
    xp = xi - sum(b * math.sin(2 * j * xi) * math.cosh(2 * j * eta) for j, b in enumerate(beta, 1))
    ep = eta - sum(b * math.cos(2 * j * xi) * math.sinh(2 * j * eta) for j, b in enumerate(beta, 1))
    chi = math.asin(math.sin(xp) / math.cosh(ep))
    lat = chi + sum(dl * math.sin(2 * j * chi) for j, dl in enumerate(delta, 1))
    return l0 + math.degrees(math.atan2(math.sinh(ep), math.cos(xp))), math.degrees(lat)


def depuis_geo(lon, lat, systeme):
    _, _, l0, e0, k0, _ = SYSTEMES[systeme]; A, c, alpha, _, _ = series(systeme)
    s, dl = math.sin(math.radians(lat)), math.radians(lon - l0)
    t = math.sinh(math.atanh(s) - c * math.atanh(c * s))
    xp, ep = math.atan2(t, math.cos(dl)), math.atanh(math.sin(dl) / math.hypot(1, t))
    return (e0 + k0 * A * (ep + sum(a * math.cos(2 * j * xp) * math.sinh(2 * j * ep) for j, a in enumerate(alpha, 1))),
            k0 * A * (xp + sum(a * math.sin(2 * j * xp) * math.cosh(2 * j * ep) for j, a in enumerate(alpha, 1))))


def dms(deg, nd):
    """(degrés, minutes, secondes) sans « 60 secondes » après l'arrondi."""
    t = round(abs(deg) * 3600, nd); return int(t // 3600), int(t % 3600 // 60), t % 60


def angle_txt(deg, unite, nd=4):
    if unite == "dms":
        a, m, s = dms(deg, 1); return f"{a}°{m:02d}'{s:04.1f}\"".replace(".", ",")
    return f"{fr(deg / 0.9, nd)} gr"


def geo_txt(v, pos, neg):
    a, m, s = dms(v, 3); return f"{a}° {m:02d}' {s:06.3f}\" {pos if v >= 0 else neg}".replace(".", ",")


def lire_angle(v, unite):
    """Gisement en degrés décimaux ; texte « 84°57'30" » ou « 84 57 30 » accepté en dms."""
    if isinstance(v, str):
        n = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", v)]
        if not n: raise ErreurDonnees(f"gisement illisible : {v!r}.")
        v = sum(x / 60**i for i, x in enumerate(n[:3]))
    return v if unite == "dms" else v * 0.9


def ha_a_ca(m2):
    ha, r = divmod(round(m2), 10000); return f"{ha} ha {r // 100:02d} a {r % 100:02d} ca"


def cheminement(ch, unite):
    """Coordonnées depuis un point connu, fermeture puis compensation proportionnelle aux distances (Bowditch)."""
    dep = ch["depart"]; x, y, cumul = dep["x"], dep["y"], 0; brut = [(dep["id"], x, y, 0)]
    for c in ch["cotes"]:
        a = math.radians(lire_angle(c["gisement"], unite)); cumul += c["distance"]
        x += c["distance"] * math.sin(a); y += c["distance"] * math.cos(a); brut.append((c["vers"], x, y, cumul))
    fx, fy = x - dep["x"], y - dep["y"]; f = math.hypot(fx, fy)
    bornes = [{"id": i, "x": bx - fx * s / cumul, "y": by - fy * s / cumul} for i, bx, by, s in brut[:-1]]
    return bornes, dict(fx=fx, fy=fy, f=f, perim=cumul, rel=cumul / f if f > 1e-6 else math.inf)


def valider(d):
    sources = [k for k in ("bornes", "fichier_bornes", "cheminement") if d.get(k)]
    if len(sources) != 1:
        raise ErreurDonnees("donner une seule source : « bornes », « fichier_bornes » ou « cheminement ».")
    if d.get("angles", "gr") not in ("gr", "dms"): raise ErreurDonnees("« angles » vaut \"gr\" ou \"dms\".")
    if "fichier_bornes" in d:
        chemin = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), d["fichier_bornes"])
        d["bornes"] = [dict(id=i, x=x, y=y) for i, x, y in lire_csv(chemin, ("id", "x", "y"))]
    if "cheminement" in d:
        ch = d["cheminement"]; exiger(ch, ("depart", "cotes"), "cheminement"); exiger(ch["depart"], ("id", "x#", "y#"), "départ")
        for i, c in enumerate(ch["cotes"], 1): exiger(c, ("vers", "gisement", "distance#"), f"cheminement, côté {i}")
        if ch["cotes"][-1]["vers"] != ch["depart"]["id"]:
            raise ErreurDonnees("le cheminement doit revenir au point de départ pour contrôler la fermeture.")
        d["bornes"], d["fermeture"] = cheminement(ch, d.get("angles", "gr"))
    for i, b in enumerate(d["bornes"], 1): exiger(b, ("id", "x#", "y#"), f"borne n° {i}")
    if len(d["bornes"]) < 3: raise ErreurDonnees("il faut au moins 3 bornes.")
    poly = Polygon([(b["x"], b["y"]) for b in d["bornes"]])
    if not poly.is_valid or poly.area < 1e-3:
        raise ErreurDonnees("le contour se croise ou sa surface est nulle : vérifier l'ordre de parcours des bornes.")
    if d.get("riverains") and len(d["riverains"]) != len(d["bornes"]):
        raise ErreurDonnees(f"{len(d['riverains'])} riverains pour {len(d['bornes'])} côtés : en donner un par côté.")
    vers = d.get("convertir_vers")
    if vers:
        if vers not in SYSTEMES or d.get("systeme", "UTM30N") not in SYSTEMES:
            raise ErreurDonnees(f"conversion possible seulement entre {', '.join(SYSTEMES)}.")
        for b in d["bornes"]:
            b["x"], b["y"] = depuis_geo(*vers_geo(b["x"], b["y"], d.get("systeme", "UTM30N")), vers)
        d["origine"], d["systeme"] = SYSTEMES[d.get("systeme", "UTM30N")][5], vers


def dessiner(d, fmt):
    V, unite, riv = d["bornes"], d.get("angles", "gr"), d.get("riverains")
    code = d.get("systeme", "UTM30N"); connu = code in SYSTEMES
    pts = [(b["x"], b["y"]) for b in V]; n = len(pts); poly = Polygon(pts)
    boite = poly.bounds; aire = poly.area; perim = poly.length; direct = poly.exterior.is_ccw
    FL, FH = FORMATS[fmt]; panneau = CART_L + 6
    zone = (MARGE + 20, MARGE + 18, FL - 2 * MARGE - panneau - 24, FH - 2 * MARGE - 32)
    E = echelle_auto(boite[2] - boite[0], boite[3] - boite[1], zone[2] - 30, zone[3] - 26, 1000, d.get("echelle"),
                     [e for e in (100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000, 20000, 25000, 50000)])
    if not E: return None
    p = Planche("T", [("POLYGONE", 1, "CONTINUOUS"), ("BORNES", 3, "CONTINUOUS"), ("DISTANCES", 2, "CONTINUOUS"),
                      ("ANGLES", 6, "CONTINUOUS"), ("QUADRILLAGE", 8, "CONTINUOUS"), ("RIVERAINS", 30, "CONTINUOUS")],
                fmt, E, 1000)
    p.centrer(boite, zone); u = p.u
    p.cadre(d.get("titre", "PLAN DE BORNAGE"))

    # quadrillage : croix tous les 40 mm de papier au moins
    pas = next(s * 10**k for k in range(5) for s in (1, 2, 5) if s * 10**k >= 40 * u)
    (zx0, zy0), (zx1, zy1) = p.pt(zone[0], zone[1]), p.pt(zone[0] + zone[2], zone[1] + zone[3])
    p.poly([(zx0, zy0), (zx1, zy0), (zx1, zy1), (zx0, zy1)], "QUADRILLAGE")
    gxs = [k * pas for k in range(math.ceil(zx0 / pas), math.floor(zx1 / pas) + 1)]
    gys = [k * pas for k in range(math.ceil(zy0 / pas), math.floor(zy1 / pas) + 1)]
    for x in gxs:
        p.texte(f"X {fr(x, 0)}", (x, zy0 - 2.5 * u), 1.5, calque="QUADRILLAGE")
        for y in gys:
            p.ligne((x - 1.5 * u, y), (x + 1.5 * u, y), "QUADRILLAGE", 13); p.ligne((x, y - 1.5 * u), (x, y + 1.5 * u), "QUADRILLAGE", 13)
    for y in gys: p.texte(f"Y {fr(y, 0)}", (zx0 - 1 * u, y), 1.5, TA.MIDDLE_RIGHT, "QUADRILLAGE")

    # contour : la normale extérieure de chaque côté vient du sens de parcours, donc juste même si le contour est concave
    p.poly(pts, "POLYGONE", ep=50)
    lignes = []
    for i, b in enumerate(V):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[(i + 1) % n]
        ent, sor = math.atan2(y0 - y1, x0 - x1), math.atan2(y2 - y1, x2 - x1)
        a0, ouvert = (sor, (ent - sor) % math.tau) if direct else (ent, (sor - ent) % math.tau)
        bis = a0 + ouvert / 2
        p.cercle((x1, y1), 0.9, "BORNES", 35)
        p.texte(b["id"], (x1 - math.cos(bis) * 5 * u, y1 - math.sin(bis) * 5 * u), 2.8, calque="BORNES")
        p.msp.add_arc((x1, y1), 6 * u, math.degrees(a0), math.degrees(a0 + ouvert), dxfattribs={"layer": p.c("ANGLES")})
        p.texte(angle_txt(math.degrees(ouvert), unite, 2), (x1 + math.cos(bis) * 11 * u, y1 + math.sin(bis) * 11 * u), 1.5, calque="ANGLES")
        dx, dy = x2 - x1, y2 - y1; dist = math.hypot(dx, dy)
        nx, ny = (dy / dist, -dx / dist) if direct else (-dy / dist, dx / dist)
        rot = math.degrees(math.atan2(dy, dx)); rot -= 180 if rot > 90 else -180 if rot < -90 else 0
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        p.texte(f"{fr(dist)} m", (mx - nx * 2.6 * u, my - ny * 2.6 * u), 2.0, calque="DISTANCES", rot=rot, largeur=dist / u)
        if riv: p.texte(riv[i].upper(), (mx + nx * 4 * u, my + ny * 4 * u), 1.9, calque="RIVERAINS", rot=rot, largeur=dist / u)
        lignes.append((b["id"], V[(i + 1) % n], math.degrees(math.atan2(dx, dy)) % 360, dist))
    c = poly.representative_point() if not poly.contains(poly.centroid) else poly.centroid
    p.texte("SUPERFICIE", (c.x, c.y + 3 * u), 2.4); p.texte(f"{fr(aire)} m²", (c.x, c.y - 1.5 * u), 3.2)

    # échelle graphique et Nord
    sb = next(s * 10**k for k in range(5) for s in (1, 2, 5) if s * 10**k >= 15 * u); sx, sy = p.pt(zone[0], MARGE + 6)
    for k in range(4):
        x = sx + k * sb; r = [(x, sy), (x + sb, sy), (x + sb, sy + 1.4 * u), (x, sy + 1.4 * u)]
        p.poly(r)
        if k % 2 == 0: p.solide([r[0], r[1], r[3], r[2]])
        p.texte(fr(k * sb, 0), (x, sy - 1.6 * u), 1.5)
    p.texte(f"{fr(4 * sb, 0)} m", (sx + 4 * sb, sy - 1.6 * u), 1.5)
    p.nord(zone[0] + zone[2] - 8, zone[1] + zone[3] - 12)

    # panneau droit
    X, Y = FL - MARGE - CART_L, FH - MARGE - 5
    ferm = d.get("fermeture")
    pied = [f"SUPERFICIE = {fr(aire)} m²  soit {ha_a_ca(aire)}", f"PÉRIMÈTRE = {fr(perim, 3)} m"]
    if ferm:
        rel = "parfaite" if ferm["rel"] == math.inf else f"1/{fr(ferm['rel'], 0)}"
        pied.append(f"FERMETURE = {fr(ferm['f'], 3)} m (fx {fr(ferm['fx'], 3)} · fy {fr(ferm['fy'], 3)}), soit {rel} ; compensée")
        tol = d["cheminement"].get("tolerance", 2000)
        if ferm["rel"] < tol: p.alertes.append(f"fermeture {rel} hors tolérance (1/{tol}) : reprendre les mesures avant de livrer.")
    Y = p.tableau(X, Y, "TABLEAU DE BORNAGE",
                  [("STATION", 13, "c"), ("VISÉE", 13, "c"), ("GISEMENT", 21, "c"), ("DISTANCE (m)", 17, "c"), ("BORNE", 13, "c"),
                   ("X (m)", 21, "c"), ("Y (m)", 22, "c")],
                  [(a, b["id"], angle_txt(gi, unite), fr(di, 3), b["id"], fr(b["x"], 3), fr(b["y"], 3)) for a, b, gi, di in lignes], pied=pied)
    p.csv = [["borne", "X", "Y", "longitude", "latitude", "vers", "gisement", "distance"]]
    geo = [vers_geo(*q, code) for q in pts] if connu else [("", "")] * n
    for b, (lo, la), (_, v, gi, di) in zip(V, geo, lignes):
        p.csv.append([b["id"], fr(b["x"], 3).replace(" ", ""), fr(b["y"], 3).replace(" ", ""),
                      *([fr(lo, 8), fr(la, 8)] if connu else ["", ""]), v["id"], angle_txt(gi, unite), fr(di, 3).replace(" ", "")])
    if connu:
        Y = p.tableau(X, Y, "COORDONNÉES GÉOGRAPHIQUES (WGS 84)", [("BORNE", 18, "c"), ("LATITUDE", 51, "c"), ("LONGITUDE", 51, "c")],
                      [(b["id"], geo_txt(la, "N", "S"), geo_txt(lo, "E", "O")) for b, (lo, la) in zip(V, geo)])
        if any(not (BURKINA[0] <= lo <= BURKINA[2] and BURKINA[1] <= la <= BURKINA[3]) for lo, la in geo):
            p.alertes.append("des bornes tombent hors du Burkina Faso : contrôler la zone UTM et l'ordre X (Est), Y (Nord).")
        anneau = " ".join(f"{lo:.9f},{la:.9f},0" for lo, la in geo + geo[:1])
        reperes = "".join(f"<Placemark><name>{escape(str(b['id']))}</name><Point><coordinates>{lo:.9f},{la:.9f},0</coordinates></Point></Placemark>"
                          for b, (lo, la) in zip(V, geo))
        p.extras["kml"] = (f'<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
                           f"<name>{escape(d.get('titre', 'Parcelle'))}</name><Placemark><name>{fr(aire)} m²</name><Style><LineStyle>"
                           f"<color>ff0000ff</color><width>3</width></LineStyle><PolyStyle><color>400000ff</color></PolyStyle></Style>"
                           f"<Polygon><outerBoundaryIs><LinearRing><coordinates>{anneau}</coordinates></LinearRing></outerBoundaryIs>"
                           f"</Polygon></Placemark>{reperes}</Document></kml>\n")
    if riv:
        Y = p.notes(X, Y, "RIVERAINS", [f"Côté {a}-{b['id']} ({fr(di)} m) : {r}" for (a, b, _, di), r in zip(lignes, riv)], CART_L)
    notes = [f"Coordonnées planes en {SYSTEMES[code][5] if connu else code}, distances en mètres.",
             f"Gisements comptés depuis le Nord du quadrillage, sens horaire, en {'degrés sexagésimaux' if unite == 'dms' else 'grades'}."]
    if d.get("origine"): notes.append(f"Coordonnées converties par calcul depuis {d['origine']}, sans changement de datum.")
    if connu:
        _, _, _, e0, k0, _ = SYSTEMES[code]
        k = k0 * (1 + ((sum(q[0] for q in pts) / n - e0) / k0) ** 2 / (2 * 6367000**2))
        notes.append(f"Facteur d'échelle de la projection : {fr(k, 6)}. Superficie plane {fr(aire)} m², soit {fr(aire / k**2)} m² sur l'ellipsoïde.")
    if code != "BFTM": notes.append("Le décret n° 2012-443 impose le rattachement au référentiel national (BFTM, ITRF 2008).")
    Y = p.notes(X, Y, "NOTES", d.get("notes", notes), CART_L)
    p.limite(Y)
    M = d.get("cartouche", {})
    p.cartouche([("PROJET", M.get("projet", "LEVÉ TOPOGRAPHIQUE")), ("PLAN", M.get("plan", "PLAN DE BORNAGE")),
                 ("LOCALISATION", M.get("localisation")), ("PROPRIÉTAIRE", M.get("proprietaire"))],
                [("LEVÉ / DESSINÉ", M.get("leve_par")), ("VÉRIFIÉ", M.get("verifie")), ("DATE", M.get("date"))], M.get("ref", "T-01"))
    p.resume = (f"Superficie {fr(aire)} m² ({ha_a_ca(aire)}) | périmètre {fr(perim, 3)} m | {n} bornes | échelle 1/{E} sur {fmt}"
                + (f" | fermeture {fr(ferm['f'], 3)} m" if ferm else ""))
    return p


if __name__ == "__main__":
    executer(dessiner, valider, extras=("kml",))
