"""Bilan de puissance et schéma unifilaire BT (réseau SONABEL 230/400 V, 50 Hz, schéma TT) : protections, sections,
chutes de tension, longueurs protégées, court-circuit, différentiels, parafoudre, groupe électrogène, nomenclature.

Usage : python generer.py donnees.json unifilaire.dxf [--pdf unifilaire.pdf] [--png apercu.png] [--csv nomenclature.csv]
Calculs inspirés de la NF C 15-100, indicatifs, à faire valider par un électricien qualifié. JSON : voir SKILL.md.
"""
import itertools, math
from collections import Counter
from planche import CART_L, FORMATS, MARGE, TA, ErreurDonnees, Planche, executer, exiger, fr, g

CALIBRES = [2, 6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125]
SECTIONS = [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50]
IZ = {2: [17.5, 24, 32, 41, 57, 76, 101, 125, 151],      # A, cuivre PVC, méthode B, 30 °C, 2 ou 3 conducteurs chargés
      3: [15.5, 21, 28, 36, 50, 68, 89, 110, 134]}
KT = {30: 1.0, 35: 0.94, 40: 0.87, 45: 0.79, 50: 0.71}   # correction de température ambiante, isolant PVC
D_EXT = {1.5: 3.0, 2.5: 3.6, 4: 4.4, 6: 5.0, 10: 6.6, 16: 7.8, 25: 9.8, 35: 11.0, 50: 13.0}   # Ø extérieur H07V, mm
ICTA = [(16, 10.7), (20, 14.1), (25, 18.3), (32, 24.3), (40, 31.2), (50, 39.6), (63, 50.6)]    # Ø nominal, intérieur, mm
IN_MIN = {"eclairage": 10, "prises": 16, "specialise": 16}
RHO = 0.0225                                             # Ω·mm²/m, cuivre en service
MAGN = {"B": 5, "C": 10, "D": 20}                        # seuil magnétique haut, en multiple de In
PDC = [3, 4.5, 6, 10, 15, 25]                            # pouvoirs de coupure usuels, kA
KVA = [2, 3, 5, 6.5, 8, 10, 12.5, 15, 20, 25, 30, 40, 50, 60, 80, 100]
# Tranches de la grille tarifaire SONABEL du 1er octobre 2023 (basse tension)
SONABEL = {"mono": [(3, "type A, 1 à 3 A"), (15, "type B, 5 à 15 A"), (30, "type B, 20 à 30 A")],
           "tri": [(15, "type C, 10 à 15 A"), (30, "type C, 20 à 30 A")]}


def section_iz(In, charges, kt):
    s = next((s for s, iz in zip(SECTIONS, IZ[charges]) if iz * kt >= In), None)
    if not s: raise ErreurDonnees(f"courant de {g(In)} A : section supérieure à 50 mm², étude particulière nécessaire.")
    return s


def chute(L, I, S, cos, tri):
    """ΔU en % de 230 V : b = 2 en monophasé, 1 en triphasé (réactance négligée, S ≤ 50 mm²)."""
    return (1 if tri else 2) * RHO * L * I * cos / S / 230 * 100


def longueur_max(S, In, courbe):
    """Longueur protégée contre un court-circuit phase-neutre en bout de ligne : 0,8·U0·S / (2·ρ·Im)."""
    return 0.8 * 230 * S / (2 * RHO * MAGN[courbe] * In)


def conduit(sections):
    """Plus petit ICTA dont le tiers de la section intérieure contient les conducteurs."""
    a = sum(math.pi / 4 * D_EXT[s] ** 2 for s in sections)
    return next((n for n, di in ICTA if math.pi / 4 * di**2 / 3 >= a), "> 63")


def repartir(C):
    """Groupes de différentiels : 2 au moins, 8 circuits au plus, chaque type d'usage partagé entre les groupes."""
    n = max(2 if len(C) > 1 else 1, math.ceil(len(C) / 8)); G = [[] for _ in range(n)]
    for typ in IN_MIN:
        for c in (c for c in C if c["type"] == typ):
            min((q for q in G if len(q) < 8), key=lambda q: (sum(x["type"] == typ for x in q), len(q))).append(c)
    return G


def equilibrer(C, phases):
    """Affecte les circuits monophasés : recherche exhaustive jusqu'à 12 circuits, sinon le plus puissant d'abord."""
    charge = dict.fromkeys(phases, 0.0)
    for c in C:
        if c["tri"]:
            c["phase"] = "L1-L2-L3"
            for p in phases: charge[p] += c["puissance"] / 3
    mono = sorted((c for c in C if not c["tri"]), key=lambda c: -c["puissance"])
    if len(phases) == 3 and 0 < len(mono) <= 12:
        def ecart(a):
            ch = list(charge.values())
            for c, i in zip(mono, a): ch[i] += c["puissance"]
            return max(ch) - min(ch)
        choix = min(((0, *a) for a in itertools.product(range(3), repeat=len(mono) - 1)), key=ecart)
        for c, i in zip(mono, choix): c["phase"] = phases[i]; charge[phases[i]] += c["puissance"]
    else:
        for c in mono: c["phase"] = min(phases, key=charge.get); charge[c["phase"]] += c["puissance"]
    return charge


def valider(d):
    exiger(d, ("circuits",), "installation")
    if not d["circuits"]: raise ErreurDonnees("aucun circuit.")
    for i, c in enumerate(d["circuits"], 1):
        exiger(c, ("id", "designation", "puissance#", "type", "longueur#"), f"circuit n° {i}")
        if c["type"] not in IN_MIN: raise ErreurDonnees(f"circuit {c['id']} : « type » vaut {', '.join(IN_MIN)}.")
        if c["puissance"] <= 0 or c["longueur"] <= 0: raise ErreurDonnees(f"circuit {c['id']} : puissance et longueur doivent être positives.")
        if c.get("phases", 1) not in (1, 3): raise ErreurDonnees(f"circuit {c['id']} : « phases » vaut 1 ou 3.")
        if c.get("courbe", "C") not in MAGN: raise ErreurDonnees(f"circuit {c['id']} : « courbe » vaut B, C ou D.")
    if len({c["id"] for c in d["circuits"]}) < len(d["circuits"]): raise ErreurDonnees("deux circuits portent le même « id ».")
    if d.get("branchement") not in (None, "mono", "tri"): raise ErreurDonnees("« branchement » vaut \"mono\" ou \"tri\".")
    if d.get("branchement") == "mono" and any(c.get("phases", 1) == 3 for c in d["circuits"]):
        raise ErreurDonnees("circuit triphasé impossible sur un branchement monophasé.")
    if not 0 < d.get("cos_phi", 0.9) <= 1 or not 0 < d.get("coef_simultaneite", 0.7) <= 1:
        raise ErreurDonnees("« cos_phi » et « coef_simultaneite » sont compris entre 0 et 1.")
    if d.get("temperature_ambiante", 40) > 50: raise ErreurDonnees("température ambiante limitée à 50 °C.")


def calculer(d):
    """Bilan complet, sans dessin : dictionnaire repris par le schéma, le tableau et la nomenclature."""
    cos, ks, T = d.get("cos_phi", 0.9), d.get("coef_simultaneite", 0.7), d.get("temperature_ambiante", 40)
    kt = KT[min(t for t in KT if t >= T)]; C = [dict(c) for c in d["circuits"]]; alertes = []
    for c in C:
        c["tri"] = c.get("phases", 1) == 3; c["courbe"] = c.get("courbe", "C")
        c["Ib"] = c["puissance"] / ((math.sqrt(3) * 400 if c["tri"] else 230) * cos)
    total = sum(c["puissance"] for c in C)
    tri = (d.get("branchement") or ("tri" if any(c["tri"] for c in C) or total * ks / (230 * cos) > 30 else "mono")) == "tri"
    phases = ["L1", "L2", "L3"] if tri else ["L"]; charge = equilibrer(C, phases); maxi = max(charge.values())
    deseq = (maxi - min(charge.values())) / maxi * 100
    Id = max(maxi * ks / (230 * cos), max(c["Ib"] for c in C))    # un seul gros appareil peut dépasser le foisonnement
    abo = next((s for lim, s in SONABEL["tri" if tri else "mono"] if Id <= lim), None)
    reglage = max(10 if tri else 5, math.ceil(Id / 5 - 1e-9) * 5)
    La = d.get("longueur_alimentation", 10); Sa = max(10, section_iz(reglage, 3 if tri else 2, kt))
    while chute(La, Id, Sa, cos, tri) > 1 and Sa != SECTIONS[-1]: Sa = SECTIONS[SECTIONS.index(Sa) + 1]
    ea = chute(La, Id, Sa, cos, tri)
    for c in C:
        c["In"] = next((i for i in CALIBRES if i >= max(c["Ib"], IN_MIN[c["type"]])), None)
        if not c["In"]: raise ErreurDonnees(f"circuit {c['id']} : courant de {fr(c['Ib'], 0)} A hors du domaine de l'outil (125 A).")
        S, L = section_iz(c["In"], 3 if c["tri"] else 2, kt), c["longueur"]; lim = 3 if c["type"] == "eclairage" else 5
        while (ea + chute(L, c["Ib"], S, cos, c["tri"]) > lim or L > longueur_max(S, c["In"], c["courbe"])) and S != SECTIONS[-1]:
            S = SECTIONS[SECTIONS.index(S) + 1]
        c.update(S=S, dU=ea + chute(L, c["Ib"], S, cos, c["tri"]), Lmax=longueur_max(S, c["In"], c["courbe"]), PE=S if S <= 16 else 16 if S <= 35 else 25)
        c["icta"] = conduit([S] * (4 if c["tri"] else 2) + [c["PE"]])
        if c["dU"] > lim or L > c["Lmax"]: alertes.append(f"circuit {c['id']} : limites non tenues même en 50 mm², rapprocher un tableau divisionnaire.")
    if deseq > 5 and tri: alertes.append(f"déséquilibre entre phases de {fr(deseq, 1)} % (objectif 5 %) : scinder les gros circuits.")
    if not abo: alertes.append(f"courant appelé de {fr(Id, 1)} A au-delà des tranches BT ordinaires de la SONABEL (30 A) : la consulter.")
    icc0 = d.get("icc_origine", 3); z = 230 / (icc0 * 1000) + (1 if tri else 2) * RHO * La / Sa; icc = 230 / z / 1000
    pdc = next((k for k in PDC if k >= icc), PDC[-1])
    ra = d.get("resistance_terre")
    if ra and ra > 100: alertes.append(f"prise de terre de {g(ra)} Ω : elle doit rester ≤ 100 Ω avec un différentiel de 500 mA (50 V).")
    ge = d.get("groupe_electrogene"); kva = None
    if ge:
        secourus = [c for c in C if c.get("secouru")] or C
        # marge de 25 % pour les appels de courant, puis démarrage du plus gros moteur laissé au choix du fournisseur
        besoin = sum(c["puissance"] for c in secourus) * ks / 0.8 / 1000 * 1.25
        kva = ge if not isinstance(ge, bool) else next((k for k in KVA if k >= besoin), None)
        if not kva: raise ErreurDonnees(f"groupe de {fr(besoin, 0)} kVA nécessaire : hors du domaine de l'outil.")
        if kva < besoin: alertes.append(f"groupe de {g(kva)} kVA inférieur au besoin estimé de {fr(besoin, 1)} kVA.")
    return dict(C=C, G=repartir(C), tri=tri, phases=phases, charge=charge, deseq=deseq, total=total, Id=Id, abo=abo, reglage=reglage,
                La=La, Sa=Sa, ea=ea, kt=kt, T=T, ks=ks, icc=icc, icc0=icc0, pdc=pdc, ra=ra, kva=kva, alertes=alertes,
                id_cal=next((x for x in (40, 63, 80, 100) if x >= reglage), 125), parafoudre=d.get("parafoudre", True))


def nomenclature(b):
    pol = "4P" if b["tri"] else "2P"; n = Counter(); fil = Counter(); gaine = Counter()
    for c in b["C"]:
        n[f"Disjoncteur {'3P+N' if c['tri'] else '1P+N'} {g(c['In'])} A courbe {c['courbe']}, PdC ≥ {g(b['pdc'])} kA"] += 1
        fil[c["S"]] += c["longueur"] * (4 if c["tri"] else 2); fil[c["PE"]] += c["longueur"]; gaine[c["icta"]] += c["longueur"]
    m = lambda x: math.ceil(x * 1.1)
    L = [(f"Disjoncteur de branchement {pol} 500 mA type S, réglé à {b['reglage']} A", 1, "u"),
         (f"Interrupteur différentiel {pol} {b['id_cal']} A 30 mA type A", len(b["G"]), "u")]
    if b["kva"]: L += [(f"Inverseur de source manuel {pol} {b['id_cal']} A, 3 positions", 1, "u"), (f"Groupe électrogène {g(b['kva'])} kVA", 1, "u")]
    if b["parafoudre"]: L.append((f"Parafoudre {'3P+N' if b['tri'] else '1P+N'} type 2 et sa protection", 1, "u"))
    L += [(k, v, "u") for k, v in sorted(n.items())]
    L.append((f"Câble U1000 R2V {'4' if b['tri'] else '2'} × {g(b['Sa'])} mm²", m(b["La"]), "m"))
    L += [(f"Conducteur H07V-U/R {g(s)} mm² (toutes couleurs)", m(v), "m") for s, v in sorted(fil.items())]
    L += [(f"Conduit ICTA Ø {s}", m(v), "m") for s, v in sorted(gaine.items(), key=lambda q: str(q[0]))]
    return L


def dessiner(d, fmt):
    b = calculer(d); C, tri, phases = b["C"], b["tri"], b["phases"]; FL, FH = FORMATS[fmt]; pol = "4P" if tri else "2P"
    p = Planche("E", [("BARRES", 1, "CONTINUOUS"), ("CIRCUITS", 4, "CONTINUOUS"), ("SYMBOLES", 2, "CONTINUOUS"), ("TERRE", 3, "CONTINUOUS")], fmt)
    p.alertes += b["alertes"]; p.cadre(d.get("titre", "INSTALLATION ÉLECTRIQUE"))
    L = lambda a, q, c="CIRCUITS", ep=25, **k: p.ligne(a, q, c, ep, **k)
    T = lambda s, q, h=1.7, al=TA.MIDDLE_LEFT, **k: p.texte(s, q, h, al, **k)
    def disjoncteur(x, y, s):
        L((x, y), (x + 4, y)); p.cercle((x + 4.6, y), 0.6, "SYMBOLES"); p.cercle((x + 9.4, y), 0.6, "SYMBOLES"); L((x + 10, y), (x + 14, y))
        p.msp.add_arc((x + 7, y), 2.4, 20, 160, dxfattribs={"layer": p.c("SYMBOLES")}); T(s, (x + 7, y + 3.6), 1.5, TA.MIDDLE_CENTER)
    def terre(x, y):
        for k, w in enumerate((3, 2, 1)): L((x - w, y - k * 0.9), (x + w, y - k * 0.9), "TERRE", 35)

    # ---- arrivée : réseau, compteur, disjoncteur de branchement, inverseur
    bx = 62; y = FH - MARGE - 12
    T(f"RÉSEAU SONABEL BT · {'triphasé 4 fils 230/400 V' if tri else 'monophasé 2 fils 230 V'} · 50 Hz", (bx + 6, y), 2.0)
    L((bx, y + 1), (bx, y - 4), "BARRES", 50); p.cercle((bx, y - 8), 4, "SYMBOLES"); T("kWh", (bx, y - 8), 1.9, TA.MIDDLE_CENTER)
    T("Compteur SONABEL", (bx + 6, y - 8)); L((bx, y - 12), (bx, y - 15), "BARRES", 50)
    p.msp.add_arc((bx, y - 18), 3, 110, 250, dxfattribs={"layer": p.c("SYMBOLES")}); L((bx, y - 21), (bx, y - 25), "BARRES", 50)
    T(f"Disjoncteur de branchement {pol} 500 mA type S, réglé à {b['reglage']} A", (bx + 6, y - 16.5))
    T(f"Liaison U1000 R2V {'4' if tri else '2'} × {g(b['Sa'])} mm², {g(b['La'])} m, ΔU {fr(b['ea'])} %", (bx + 6, y - 20))
    y -= 25
    if b["kva"]:
        p.poly([(bx - 9, y), (bx + 9, y), (bx + 9, y - 9), (bx - 9, y - 9)], "SYMBOLES"); T("I – 0 – II", (bx, y - 4.5), 2, TA.MIDDLE_CENTER)
        T(f"Inverseur manuel {pol} {b['id_cal']} A", (bx + 6, y + 1.8), 1.5)
        L((bx + 9, y - 4.5), (bx + 24, y - 4.5), "BARRES", 50); p.cercle((bx + 28, y - 4.5), 4, "SYMBOLES"); T("G", (bx + 28, y - 4.5), 2.6, TA.MIDDLE_CENTER)
        T(f"Groupe électrogène {g(b['kva'])} kVA, neutre relié à la terre", (bx + 34, y - 4.5))
        L((bx, y - 9), (bx, y - 13), "BARRES", 50); y -= 13

    # ---- tableau : jeux de barres, parafoudre, différentiels et départs
    pas = 8.6; lignes = len(C) + bool(b["parafoudre"]); xb = {q: bx - 4 * (len(phases) - i) for i, q in enumerate(phases)}
    xPE, bg = min(xb.values()) - 5, y; y0 = y - 7; yb = y0 - lignes * pas
    p.poly([(xPE - 4, bg), (bx + 118, bg), (bx + 118, yb - 5), (xPE - 4, yb - 5)], "CADRE", linetype="DASHED")
    L((min(xb.values()), bg), (bx, bg), "BARRES", 50)
    for s, x in [*xb.items(), ("N", bx)]: L((x, bg), (x, yb + 2), "BARRES", 70); T(s, (x, yb), 1.6, TA.MIDDLE_CENTER)
    L((xPE, bg - 3), (xPE, yb + 2), "TERRE", 50); T("PE", (xPE, yb), 1.6, TA.MIDDLE_CENTER)
    xt = MARGE + 14; L((xPE, bg - 3), (xt, bg - 3), "TERRE"); L((xt, bg - 3), (xt, bg - 9), "TERRE"); terre(xt, bg - 9)
    ra = f"RA mesurée : {g(b['ra'])} Ω" if b["ra"] else "RA ≤ 100 Ω, à mesurer"
    for k, s in enumerate(("Prise de terre", "schéma TT", ra, "Cu nu 25 mm²", "ou isolé 16 mm²")): T(s, (xt, bg - 14 - k * 2.8), 1.4, TA.MIDDLE_CENTER)
    T(f"TABLEAU DE RÉPARTITION · {len(C)} circuits · pouvoir de coupure ≥ {g(b['pdc'])} kA", (xPE - 4, yb - 7.5), 1.8)
    yl = y0
    if b["parafoudre"]:
        for x in xb.values(): p.cercle((x, yl), 0.6, "BARRES")
        L((min(xb.values()), yl), (bx + 9, yl)); disjoncteur(bx + 9, yl, "déconnexion")
        p.poly([(bx + 23, yl + 1.8), (bx + 31, yl + 1.8), (bx + 31, yl - 1.8), (bx + 23, yl - 1.8)], "SYMBOLES")
        L((bx + 24.5, yl), (bx + 29, yl), "SYMBOLES"); p.solide([(bx + 29.5, yl), (bx + 27.5, yl + 0.9), (bx + 27.5, yl - 0.9)], "SYMBOLES")
        L((bx + 31, yl), (bx + 35, yl), "TERRE"); L((bx + 35, yl), (bx + 35, yl - 1), "TERRE"); terre(bx + 35, yl - 1)
        T("Parafoudre type 2, In ≥ 5 kA, Up ≤ 1,5 kV", (bx + 40, yl + 1.2)); T("câblage total ≤ 50 cm", (bx + 40, yl - 1.6), 1.4); yl -= pas
    for i, grp in enumerate(b["G"]):
        ya, yz = yl + 3.5, yl - (len(grp) - 1) * pas - 3.5
        p.poly([(bx + 3, ya), (bx + 7, ya), (bx + 7, yz), (bx + 3, yz)], "SYMBOLES")
        T(f"ID{i + 1} {pol} {b['id_cal']} A 30 mA A", (bx + 5, (ya + yz) / 2), 1.6, TA.MIDDLE_CENTER, rot=90, largeur=ya - yz - 1)
        for c in grp:
            ps = phases if c["tri"] else [c["phase"]]
            for q in ps: p.cercle((xb[q], yl), 0.6, "BARRES")
            L((min(xb[q] for q in ps), yl), (bx + 3, yl)); L((bx + 7, yl), (bx + 9, yl))
            disjoncteur(bx + 9, yl, f"{'3P+N' if c['tri'] else '1P+N'} {c['courbe']}{g(c['In'])}")
            T(f"{c['id']}  {c['designation']}", (bx + 25, yl + 1.4), 1.9, largeur=90)
            T(f"{'3Ph+N' if c['tri'] else 'Ph+N'}+PE {g(c['S'])} mm² · ICTA {c['icta']} · {g(c['longueur'])} m · {c['phase']} · ΔU {fr(c['dU'])} %"
              + (" · secouru" if b["kva"] and c.get("secouru") else ""), (bx + 25, yl - 1.6), 1.5, largeur=90)
            yl -= pas
    p.limite(yb - 9, MARGE + 2)

    # ---- bilan de puissance
    X = bx + 126; Y = FH - MARGE - 5; dispo = FL - MARGE - 4 - X
    fixes = [("CIRC.", 9, "c"), ("P (W)", 12, "d")] + [(q, 11, "d") for q in (phases if tri else [])] + \
            [("Ib (A)", 10, "c"), ("PROT.", 17, "c"), ("L (m)", 9, "c"), ("S (mm²)", 11, "c"), ("Lmax (m)", 12, "c"), ("ΔU (%)", 11, "c"), ("ICTA", 9, "c")]
    cols = [fixes[0], ("DÉSIGNATION", min(80, dispo - sum(c[1] for c in fixes)), "g"), *fixes[1:]]
    rang = []
    for c in C:
        par = [fr(c["puissance"] / 3, 0) if c["tri"] else fr(c["puissance"], 0) if c["phase"] == q else "" for q in phases] if tri else []
        rang.append([c["id"], c["designation"], fr(c["puissance"], 0), *par, fr(c["Ib"], 1), f"{'3P+N' if c['tri'] else '1P+N'} {c['courbe']}{g(c['In'])}",
                     g(c["longueur"]), g(c["S"]), fr(c["Lmax"], 0), fr(c["dU"]), c["icta"]])
    rang.append(["", "TOTAL ET LIAISON", fr(b["total"], 0), *([fr(v, 0) for v in b["charge"].values()] if tri else []), fr(b["Id"], 1), f"{pol} {b['reglage']} A",
                 g(b["La"]), g(b["Sa"]), "", fr(b["ea"]), ""])
    Y = p.tableau(X, Y, "BILAN DE PUISSANCE", cols, rang)
    ecl = max((c["dU"] for c in C if c["type"] == "eclairage"), default=0); aut = max((c["dU"] for c in C if c["type"] != "eclairage"), default=0)
    appel = max(b["charge"].values()) * b["ks"] * (3 if tri else 1)
    res = [f"Puissance installée {fr(b['total'], 0)} W, appelée {fr(appel, 0)} W (simultanéité {g(b['ks'])}). Courant retenu : {fr(b['Id'], 1)} A par phase.",
           f"Branchement {'triphasé' if tri else 'monophasé'}, abonnement SONABEL conseillé : {b['abo'] or 'au-delà de 30 A, à étudier avec la SONABEL'}.",
           f"Chute de tension maximale : éclairage {fr(ecl)} % (limite 3 %), autres usages {fr(aut)} % (limite 5 %).",
           f"Court-circuit au tableau : {fr(b['icc'], 1)} kA pour {g(b['icc0'])} kA au point de livraison, valeur à confirmer par la SONABEL."]
    if tri: res.insert(2, f"Déséquilibre entre phases : {fr(b['deseq'], 1)} % (objectif 5 %).")
    Y = p.notes(X, Y, "RÉSUMÉ", res, dispo)

    # ---- nomenclature à gauche, notes et cartouche à droite
    N = nomenclature(b); larg = FL - MARGE - CART_L - 4 - X
    yn = p.tableau(X, Y, "NOMENCLATURE (longueurs + 10 %)", [("DÉSIGNATION", larg - 21, "g"), ("QTÉ", 12, "d"), ("U.", 9, "c")], N, pas=4)
    p.limite(yn, MARGE + 2)
    notes = ["Calculs inspirés de la NF C 15-100, référence usuelle au Burkina Faso.",
             "Schéma TT : éclairage, prises et circuits spécialisés répartis entre les différentiels 30 mA.",
             f"Conducteurs cuivre H07V sous ICTA encastré, courants admissibles corrigés pour {g(b['T'])} °C (k = {g(b['kt'])}).",
             "Lmax : longueur protégée contre un court-circuit en bout de ligne."]
    if b["parafoudre"]: notes.append("Parafoudre conseillé : réseau aérien et orages fréquents en saison des pluies.")
    if b["kva"]: notes.append("Sur groupe, ne garder que les circuits secourus. L'inverseur interdit tout couplage avec le réseau.")
    notes.append("Étude indicative, à faire valider par un électricien qualifié avant mise en service.")
    ynotes = p.notes(FL - MARGE - CART_L, Y, "NOTES", d.get("notes", notes), CART_L - 4)
    p.limite(ynotes)
    M = d.get("cartouche", {})
    p.cartouche([("PROJET", M.get("projet")), ("PLAN", M.get("plan", "SCHÉMA UNIFILAIRE ET BILAN DE PUISSANCE")), ("LOCALISATION", M.get("localisation")),
                 ("PROPRIÉTAIRE", M.get("proprietaire"))],
                [("CONÇU PAR", M.get("concu_par")), ("VÉRIFIÉ", M.get("verifie")), ("DATE", M.get("date"))], M.get("ref", "IE-01"), "S.E.")
    p.csv = [["désignation", "quantité", "unité"], *N]
    p.resume = (f"{'Triphasé' if tri else 'Monophasé'} | installé {fr(b['total'], 0)} W, appelé {fr(appel, 0)} W | {fr(b['Id'], 1)} A par phase, réglage {b['reglage']} A | "
                f"SONABEL {b['abo'] or 'à consulter'}" + (f" | déséquilibre {fr(b['deseq'], 1)} %" if tri else "") + f" | ΔU max {fr(max(c['dU'] for c in C))} %"
                + (f" | groupe {g(b['kva'])} kVA" if b["kva"] else ""))
    return p


if __name__ == "__main__":
    executer(dessiner, valider)
