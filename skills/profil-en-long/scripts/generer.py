"""Profil en long à l'échelle : terrain naturel, ligne rouge avec raccordements paraboliques, fond de forme, tableau
des PK, cubatures, épure des terres, points bas et contrôle des normes routières du Burkina Faso.

Usage : python generer.py donnees.json profil.dxf [--pdf profil.pdf] [--png apercu.png] [--csv cubatures.csv]
Format du JSON : voir SKILL.md.
"""
import math, os, sys
from shapely.geometry import Polygon
from planche import CART_L, FORMATS, MARGE, TA, ErreurDonnees, Planche, executer, exiger, fr, g, lire_csv

# Vitesse de référence (km/h) : déclivité max (%), rayons saillants absolu et normal, rayons rentrants absolu et normal (m).
# Source : ministère des Infrastructures et du Désenclavement du Burkina Faso, communication PIARC, mars 2006.
NORMES = {40: (8, 500, 1600, 700, 1500), 60: (7, 1600, 4500, 1500, 2200), 80: (6, 4500, 10000, 2200, 3000),
          100: (5, 10000, 17000, 3000, 4200), 120: (4, 17000, 25000, 4200, 6000)}


def lin(pts, x):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if x1 <= x <= x2: return y1 + (y2 - y1) * (x - x1) / (x2 - x1)
    return pts[0][1] if x < pts[0][0] else pts[-1][1]


def pk(x):
    x = round(x, 2); return f"{int(x // 1000)}+{x % 1000:06.2f}".replace(".", ",")


class LigneRouge:
    """Alignements droits entre sommets et paraboles symétriques de rayon R (longueur L = R·|p2 − p1|)."""
    def __init__(self, sommets):
        self.p = [(a[0], a[1]) for a in sommets]; self.racc = []
        self.pentes = [(z2 - z1) / (x2 - x1) for (x1, z1), (x2, z2) in zip(self.p, self.p[1:])]
        for i in range(1, len(sommets) - 1):
            R = sommets[i][2] if len(sommets[i]) > 2 else 0
            if R:
                x, z = self.p[i]; g1, g2 = self.pentes[i - 1], self.pentes[i]; L = R * abs(g2 - g1)
                self.racc.append(dict(x=x, z=z, R=R, L=L, g1=g1, g2=g2, debut=x - L / 2, fin=x + L / 2, zdeb=z - g1 * L / 2))

    def z(self, x):
        for c in self.racc:
            if c["debut"] <= x <= c["fin"] and c["L"] > 0:
                s = x - c["debut"]; return c["zdeb"] + c["g1"] * s + (c["g2"] - c["g1"]) / (2 * c["L"]) * s * s
        return lin(self.p, x)


def terrassements(T, z_forme, pks, largeur, md, mr):
    """Surfaces et volumes cumulés aux pks. Intégration par la moyenne des aires sur des tranches de 2 m au plus,
    coupées aux points levés : un passage déblai / remblai entre deux PK du tableau n'est donc pas perdu."""
    coupes = sorted({*pks, *(x for x, _ in T)})
    fins = [coupes[0]]
    for a, b in zip(coupes, coupes[1:]):
        n = math.ceil((b - a) / 2); fins += [a + (b - a) * k / n for k in range(1, n)] + [b]
    def aires(x):
        h = lin(T, x) - z_forme(x)
        return (largeur * h + md * h * h, 0) if h > 0 else (0, -largeur * h + mr * h * h)
    vd = vr = 0; sortie = {}; prec = None
    for x in fins:
        s = aires(x)
        if prec: vd += (s[0] + prec[1][0]) / 2 * (x - prec[0]); vr += (s[1] + prec[1][1]) / 2 * (x - prec[0])
        prec = (x, s); sortie[x] = (*s, vd, vr)
    return [sortie[x] for x in pks]


def points_bas(T, creux=0.5):
    """Minimums locaux du terrain, plus bas d'au moins « creux » m que le relief de chaque côté."""
    sortie = []
    for i in range(1, len(T) - 1):
        z = T[i][1]
        if T[i - 1][1] <= z or T[i + 1][1] < z: continue
        cotes = []
        for suite in (T[i - 1::-1], T[i + 1:]):
            haut = z
            for _, zz in suite:
                if zz < z: break
                haut = max(haut, zz)
            cotes.append(haut - z)
        if min(cotes) >= creux: sortie.append(T[i])
    return sortie


def valider(d):
    if "fichier_terrain" in d:
        d["terrain"] = lire_csv(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), d["fichier_terrain"]), ("pk", "cote"))
    exiger(d, ("terrain", "ligne_rouge"), "profil")
    for nom in ("terrain", "ligne_rouge"):
        pts = d[nom]
        if len(pts) < 2: raise ErreurDonnees(f"« {nom} » : au moins 2 points.")
        for a, b in zip(pts, pts[1:]):
            if b[0] <= a[0]: raise ErreurDonnees(f"« {nom} » : les PK doivent croître (PK {g(a[0])} suivi de {g(b[0])}).")
    T, R = d["terrain"], d["ligne_rouge"]
    if R[0][0] > T[0][0] or R[-1][0] < T[-1][0]:
        raise ErreurDonnees("la ligne rouge doit couvrir tout le terrain, du premier au dernier PK.")
    fin = R[0][0]
    for c in LigneRouge(R).racc:
        if c["debut"] < fin - 1e-6: raise ErreurDonnees(f"le raccordement du sommet PK {pk(c['x'])} déborde sur le précédent : réduire R.")
        fin = c["fin"]
    if fin > R[-1][0] + 1e-6: raise ErreurDonnees("le dernier raccordement dépasse la fin du projet : réduire R.")
    if d.get("profil_type"): exiger(d["profil_type"], ("largeur_plateforme#",), "profil_type")
    if d.get("vitesse_reference") not in (None, *NORMES):
        raise ErreurDonnees(f"« vitesse_reference » : {', '.join(map(str, NORMES))} km/h.")
    if not d.get("intervalle_tableau", 20) > 0: raise ErreurDonnees("« intervalle_tableau » doit être positif.")


def controler(d, R, alerte):
    pmin = d.get("pente_min", 0.5)
    for (x1, _), (x2, _), q in zip(R.p, R.p[1:], R.pentes):
        if abs(q) * 100 < pmin: alerte(f"PK {pk(x1)} à {pk(x2)} : pente de {fr(abs(q) * 100)} %, écoulement en long faible (repère {g(pmin)} %).")
    V = d.get("vitesse_reference")
    if not V: return
    dm, *rayons = NORMES[V]
    for (x1, _), (x2, _), q in zip(R.p, R.p[1:], R.pentes):
        if abs(q) * 100 > dm + 1e-6: alerte(f"PK {pk(x1)} à {pk(x2)} : déclivité de {fr(abs(q) * 100)} % supérieure à {dm} % ({V} km/h).")
    for i, (x, _) in enumerate(R.p[1:-1]):
        g1, g2 = R.pentes[i], R.pentes[i + 1]
        if abs(g2 - g1) < 1e-9: continue
        saillant = g2 < g1; absolu, normal = rayons[:2] if saillant else rayons[2:]; nom = "saillant" if saillant else "rentrant"
        r = next((c["R"] for c in R.racc if c["x"] == x), 0)
        if r < absolu: alerte(f"sommet PK {pk(x)} : rayon {nom} de {fr(r, 0)} m inférieur au minimum absolu de {fr(absolu, 0)} m ({V} km/h).")
        elif r < normal: alerte(f"sommet PK {pk(x)} : rayon {nom} de {fr(r, 0)} m entre le minimum absolu et le minimum normal ({fr(normal, 0)} m).")


def dessiner(d, fmt):
    T = [tuple(q[:2]) for q in d["terrain"]]; R = LigneRouge(d["ligne_rouge"]); esp = d.get("epaisseur_chaussee") or 0
    pt = d.get("profil_type"); x0, x1 = T[0][0], T[-1][0]; long_ = x1 - x0
    fin = [x0 + i * long_ / 600 for i in range(601)]; zr = [R.z(x) for x in fin]
    zb = math.floor(min(min(z for _, z in T), min(zr) - esp)) - 1; zh = math.ceil(max(max(z for _, z in T), max(zr))) + 1

    # répartition verticale de la feuille, en mm
    FL, FH = FORMATS[fmt]; col = 34; gauche = MARGE + 5 + col; droite = FL - MARGE - 8
    lignes = ["COTE TERRAIN NATUREL", "COTE PROJET"] + (["COTE FOND DE FORME"] if esp else []) + ["DÉBLAI (m)", "REMBLAI (m)"]
    if pt: lignes += ["SURF. DÉBLAI (m²)", "SURF. REMBLAI (m²)", "CUMUL DÉBLAI (m³)", "CUMUL REMBLAI (m³)"]
    rh, hpk = 4.6, 13; bas_epure = MARGE + 36; bas_tab = bas_epure + (30 if pt else 0)
    bas = bas_tab + hpk + rh * len(lignes) + 3; haut = FH - MARGE - 14 - 40
    ech = d.get("echelle_h"); evs = [d["exageration_verticale"]] if d.get("exageration_verticale") else [10, 5, 4, 2, 1]
    E = ev = None; bas_t = points_bas(T, d.get("creux_min", 0.5))
    creux = lambda e, v: max([0] + [6.5 - (z - zb) * v * 1000 / e for _, z in bas_t])   # mm à réserver sous la grille pour « OH ? »
    for e in ([ech] if ech else [100, 200, 250, 500, 1000, 1250, 2000, 2500, 5000, 10000, 20000]):
        if long_ * 1000 / e > droite - gauche: continue
        ev = next((v for v in evs if (zh - zb) * v * 1000 / e + creux(e, v) <= haut - bas), None)
        if ev: E = e; break
    if not E: return None
    haut_tab = bas - 3; bas += creux(E, ev)
    p = Planche("V", [("TERRAIN", 30, "CONTINUOUS"), ("LIGNE-ROUGE", 1, "CONTINUOUS"), ("FOND-FORME", 6, "DASHED"),
                      ("RACCORDEMENTS", 2, "CONTINUOUS"), ("DEBLAI", 1, "CONTINUOUS"), ("REMBLAI", 3, "CONTINUOUS"),
                      ("GRILLE", 8, "CONTINUOUS"), ("OUVRAGES", 140, "CONTINUOUS")], fmt, E, 1000)
    u = p.u; Y = lambda z: (z - zb) * ev
    p.x0, p.y0 = x0 - gauche * u, -bas * u               # le bas de la grille est à l'ordonnée 0 du dessin
    p.cadre(d.get("titre", "PROFIL EN LONG"), f"Échelle H 1/{g(E)}  ·  V 1/{g(E / ev)}  (exagération × {g(ev)})")
    ym = lambda mm: (mm - bas) * u
    controler(d, R, p.alertes.append)
    if E > 5000: p.alertes.append(f"échelle 1/{g(E)} peu lisible : découper le profil en tronçons, un fichier par tronçon.")

    # ---- PK du tableau : le dernier point est toujours présent, les colonnes gardent au moins 8 mm
    pas = d.get("intervalle_tableau", 20); mult = next(m for m in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000) if pas * m / u >= 8)
    if mult > 1: p.alertes.append(f"un PK tous les {g(pas)} m serait illisible à cette échelle : tableau établi tous les {g(pas * mult)} m.")
    pas *= mult; pks = [x0 + i * pas for i in range(int(long_ / pas + 1e-9) + 1)]
    if x1 - pks[-1] > 1e-6:
        if (x1 - pks[-1]) / u < 8: pks.pop()
        pks.append(x1)

    # ---- grille, terrain, projet, déblais et remblais mesurés au fond de forme
    pz = next(s for s in (1, 2, 5, 10, 20) if s * ev / u >= 4)
    for z in range(math.ceil(zb / pz) * pz, zh + 1, pz):
        p.ligne((x0, Y(z)), (x1, Y(z)), "GRILLE", 13); p.texte(z, (x0 - 1.5 * u, Y(z)), 1.7, TA.MIDDLE_RIGHT)
    for x in pks: p.ligne((x, 0), (x, Y(zh)), "GRILLE", 13)
    forme = lambda x: R.z(x) - esp
    tl, fl = [(x, Y(z)) for x, z in T], [(x, Y(z - esp)) for x, z in zip(fin, zr)]
    fond = [(x1, -1e5), (x0, -1e5)]; a, b = Polygon(tl + fond).buffer(0), Polygon(fl + fond).buffer(0)
    for geom, calque, motif in ((a.difference(b), "DEBLAI", "ANSI31"), (b.difference(a), "REMBLAI", "ANSI37")):
        for q in getattr(geom, "geoms", [geom]):
            if q.area > u * u: p.hachure([list(q.exterior.coords)[:-1]], motif, calque, 0.7 * u)
    p.poly(tl, "TERRAIN", False, 25); p.poly([(x, Y(z)) for x, z in zip(fin, zr)], "LIGNE-ROUGE", False, 80)
    if esp: p.poly(fl, "FOND-FORME", False)

    # ---- pentes, sommets et raccordements dans la bande au-dessus de la grille
    P, bande = R.p, Y(zh)
    for (xa, za), (xb, zc), q in zip(P, P[1:], R.pentes):
        p.ligne((xa, Y(za)), (xb, Y(zc)), "RACCORDEMENTS", 13, linetype="DASHED")
        p.texte(f"{'+' if q >= 0 else '−'}{fr(abs(q) * 100)} %  /  {fr(xb - xa)} m", ((xa + xb) / 2, bande + 37 * u), 2.0,
                calque="LIGNE-ROUGE", largeur=(xb - xa) / u - 6)
    for x, z in P: p.cercle((x, Y(z)), 0.9, "RACCORDEMENTS")
    for c in R.racc:
        nom = "SAILLANT" if c["g2"] < c["g1"] else "RENTRANT"
        reperes = [(c["x"], "SOMMET", c["z"])]
        if c["L"] / 2 / u >= 6: reperes += [(c[k], s, R.z(c[k])) for k, s in (("debut", "DÉBUT"), ("fin", "FIN"))]
        else: p.alertes.append(f"sommet PK {pk(c['x'])} : début et fin de raccordement trop serrés pour être cotés à cette échelle.")
        for x, s, z in reperes:
            p.ligne((x, Y(z)), (x, bande + 30 * u), "RACCORDEMENTS", 13)
            p.texte(f"{s} PK {pk(x)}", (x - 1.5 * u, bande + 1.5 * u), 1.4, TA.MIDDLE_LEFT, "RACCORDEMENTS", rot=90)
            p.texte(f"Z {fr(z)}", (x + 1.5 * u, bande + 1.5 * u), 1.4, TA.MIDDLE_LEFT, "RACCORDEMENTS", rot=90)
        p.texte(f"{nom} R {fr(c['R'], 0)} m · L {fr(c['L'], 1)} m", (c["x"], bande + 32 * u), 1.6, calque="RACCORDEMENTS")
    for x, z in bas_t:
        p.solide([(x, Y(z) - 0.8 * u), (x - 1.4 * u, Y(z) - 3.2 * u), (x + 1.4 * u, Y(z) - 3.2 * u)], "OUVRAGES")
        p.texte("OH ?", (x, Y(z) - 5 * u), 1.8, calque="OUVRAGES")

    # ---- tableau
    vol = terrassements(T, forme, pks, pt["largeur_plateforme"], pt.get("talus_deblai", 1.0), pt.get("talus_remblai", 1.5)) if pt else []
    ys = [ym(haut_tab - rh * k) for k in range(len(lignes) + 1)] + [ym(bas_tab)]; xg = x0 - col * u
    xd = x1 + 6 * u
    for y in ys: p.ligne((xg, y), (xd, y), "TABLEAU", 18)
    p.ligne((xg, ys[0]), (xg, ys[-1]), "TABLEAU", 18); p.ligne((xd, ys[0]), (xd, ys[-1]), "TABLEAU", 18)
    for s, ya, yb in zip([*lignes, "PK"], ys, ys[1:]): p.texte(s, (xg + 1 * u, (ya + yb) / 2), 1.7, TA.MIDDLE_LEFT, largeur=col - 9)
    p.csv = [["PK", *lignes]]
    for i, x in enumerate(pks):
        h = lin(T, x) - forme(x)
        vals = [fr(lin(T, x)), fr(R.z(x))] + ([fr(forme(x))] if esp else []) + [fr(h) if h > 0.005 else "", fr(-h) if h < -0.005 else ""]
        if pt: vals += [fr(v, 1) if v else "" for v in vol[i][:2]] + [fr(v, 0) for v in vol[i][2:]]
        for v, ya, yb in zip(vals, ys, ys[1:]): p.texte(v, (x, (ya + yb) / 2), 1.6, largeur=pas / u - 1)
        p.texte(pk(x), (x, (ys[-2] + ys[-1]) / 2), 1.6, rot=90)
        p.csv.append([pk(x), *(v.replace(" ", "") for v in vals)])

    # ---- épure des terres : cumul des déblais réemployables moins les remblais
    bilan = []
    if pt:
        cf = d.get("coef_remblai", 1.0); vd, vr = vol[-1][2:]
        xs = [x0 + i * long_ / 200 for i in range(201)]
        cum = [v[2] - cf * v[3] for v in terrassements(T, forme, xs, pt["largeur_plateforme"], pt.get("talus_deblai", 1.0), pt.get("talus_remblai", 1.5))]
        amp = max(max(cum), 0) - min(min(cum), 0) or 1; k = 20 * u / amp; zero = ym(bas_epure + 3) - min(min(cum), 0) * k
        p.texte("ÉPURE DES TERRES", (xg + 1 * u, zero + 1.5 * u), 1.7, TA.MIDDLE_LEFT, largeur=col - 6)
        p.texte("cumul déblai − remblai", (xg + 1 * u, zero - 1.5 * u), 1.4, TA.MIDDLE_LEFT, largeur=col - 6)
        p.ligne((x0, zero), (x1, zero), "GRILLE"); p.poly([(x, zero + c * k) for x, c in zip(xs, cum)], "REMBLAI", False, 40)
        for f in {max(cum), min(cum), cum[-1]}:
            i = len(cum) - 1 if f == cum[-1] else cum.index(f)
            p.texte(f"{'+' if f > 0 else '−' if f < 0 else ''}{fr(abs(f), 0)} m³", (xs[i] - (1 * u if i > 100 else -1 * u), zero + f * k + (1.6 if f >= 0 else -1.6) * u), 1.5,
                    TA.MIDDLE_RIGHT if i > 100 else TA.MIDDLE_LEFT)
        solde = cum[-1]
        bilan = [f"Déblai : {fr(vd, 0)} m³  ·  Remblai : {fr(vr, 0)} m³",
                 (f"Excédent à évacuer : {fr(solde, 0)} m³" if solde >= 0 else f"Emprunt à prévoir : {fr(-solde, 0)} m³")
                 + (f" (coefficient de remblai {g(cf)})" if cf != 1 else "")]
        if esp: bilan.append(f"Couche de chaussée : {fr(pt['largeur_plateforme'] * esp * long_, 0)} m³ ({fr(pt['largeur_plateforme'])} × {fr(esp)} × {fr(long_, 0)} m)")
        bilan.append(f"Plateforme {fr(pt['largeur_plateforme'])} m, talus déblai {g(pt.get('talus_deblai', 1.0))} H/1 V, remblai {g(pt.get('talus_remblai', 1.5))} H/1 V")
        p.resume = f"Déblai {fr(vd, 0)} m³ | remblai {fr(vr, 0)} m³ | {'excédent' if solde >= 0 else 'emprunt'} {fr(abs(solde), 0)} m³ | "

    # ---- légende, notes, cartouche
    leg = [("Terrain naturel", "TERRAIN", 25, {}), ("Ligne rouge (projet)", "LIGNE-ROUGE", 80, {}),
           ("Alignements et sommets", "RACCORDEMENTS", 13, {"linetype": "DASHED"})]
    if esp: leg.append((f"Fond de forme (− {fr(esp)} m)", "FOND-FORME", 25, {}))
    xl = FL - MARGE - 42 * len(leg)
    for i, (s, c, ep, kw) in enumerate(leg):
        p.ligne(p.pt(xl + 42 * i, FH - MARGE - 5), p.pt(xl + 42 * i + 8, FH - MARGE - 5), c, ep, **kw)
        p.texte(s, p.pt(xl + 42 * i + 10, FH - MARGE - 5), 1.7, TA.MIDDLE_LEFT, largeur=30)
    libre = FL - 2 * MARGE - CART_L - 10; xn = MARGE + 5
    notes = [f"PK et cotes en mètres, altitudes rattachées au {d.get('altimetrie', 'NGB (Nivellement Général du Burkina)')}.",
             f"Déblais et remblais mesurés {'au fond de forme' if esp else 'à la ligne rouge'}, terrain supposé horizontal en travers."]
    if d.get("vitesse_reference"): notes.append(f"Déclivités et rayons contrôlés pour {d['vitesse_reference']} km/h (ministère des Infrastructures, 2006).")
    if bas_t: notes.append("OH ? : points bas à étudier (dalot, buse ou radier) : PK " + ", ".join(pk(x) for x, _ in bas_t) + ".")
    p.notes(xn, bas_epure - 3, "NOTES", d.get("notes", notes), libre * 0.55 - 4)
    if bilan: p.notes(xn + libre * 0.55, bas_epure - 3, "CUBATURES", bilan, libre * 0.45)
    M = d.get("cartouche", {})
    p.cartouche([("PROJET", M.get("projet")), ("PLAN", M.get("plan", "PROFIL EN LONG")), ("LOCALISATION", M.get("localisation")),
                 ("MAÎTRE D'OUVRAGE", M.get("maitre_ouvrage"))],
                [("CONÇU PAR", M.get("concu_par")), ("VÉRIFIÉ", M.get("verifie")), ("DATE", M.get("date"))], M.get("ref", "PL-01"),
                f"H 1/{g(E)} V 1/{g(E / ev)}")
    p.resume += f"{fr(long_, 0)} m | {len(R.racc)} raccordement(s) | échelle H 1/{g(E)}, V 1/{g(E / ev)} sur {fmt}"
    return p


if __name__ == "__main__":
    executer(dessiner, valider)
