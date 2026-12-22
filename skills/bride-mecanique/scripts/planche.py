"""Feuille de plan commune aux 5 skills : format A4 à A0, échelle normalisée réelle, cadre, cartouche, tableaux,
notes, puis export DXF (espace objet + présentation à l'échelle), PDF aux dimensions exactes du papier, PNG et CSV.

Original : commun/planche.py. Les copies de skills/*/scripts viennent de outils/assembler.py, ne pas les modifier.
"""
import argparse, csv, json, sys
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA
from ezdxf.fonts import fonts

FORMATS = {"A4": (297, 210), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}   # paysage, mm
MARGE = 10                                               # cadre à 10 mm du bord du papier
CART_L, CART_H = 122, 28                                 # cartouche, mm
ECHELLES = [20, 25, 50, 75, 100, 125, 200, 250, 500, 1000, 1250, 2000, 2500, 5000, 10000, 20000, 25000, 50000]
POLICE = fonts.make_font("arial.ttf", 1.0)


class ErreurDonnees(Exception):
    """Donnée d'entrée absente ou incohérente : message destiné à l'utilisateur."""


def exiger(objet, cles, ou):
    """Vérifie la présence des clés et que les valeurs annoncées numériques (« cle# ») le sont."""
    for c in cles:
        nom = c.rstrip("#")
        if nom not in objet:
            raise ErreurDonnees(f"{ou} : « {nom} » est obligatoire.")
        if c.endswith("#") and (isinstance(objet[nom], bool) or not isinstance(objet[nom], (int, float))):
            raise ErreurDonnees(f"{ou} : « {nom} » doit être un nombre (reçu : {objet[nom]!r}).")


def fr(v, n=2):
    """Nombre au format français : 1 680,01"""
    return f"{v:,.{n}f}".replace(",", " ").replace(".", ",")


def g(v):
    """Nombre court : 18 ou 19,1"""
    return f"{v:g}".replace(".", ",")


def lire_csv(chemin, colonnes):
    """Lit un CSV « ; » ou « , » avec virgule ou point décimal ; la première ligne non numérique est un en-tête."""
    try:
        texte = open(chemin, encoding="utf-8-sig").read()
    except OSError as e:
        raise ErreurDonnees(f"fichier illisible : {chemin} ({e.strerror})")
    sep = ";" if ";" in texte else "\t" if "\t" in texte else ","
    lignes = []
    for i, l in enumerate(csv.reader(texte.splitlines(), delimiter=sep)):
        if not any(c.strip() for c in l): continue
        if len(l) < len(colonnes):
            raise ErreurDonnees(f"{chemin}, ligne {i + 1} : {len(colonnes)} colonnes attendues ({', '.join(colonnes)}).")
        try:
            lignes.append([c.strip() if nom == "id" else float(c.replace("\u00a0", "").replace(" ", "").replace(",", "."))
                           for nom, c in zip(colonnes, l)])
        except ValueError:
            if lignes: raise ErreurDonnees(f"{chemin}, ligne {i + 1} : nombre illisible.")
    return lignes


def echelle_auto(larg, haut, zone_l, zone_h, mm, imposee=None, choix=ECHELLES):
    """Plus grande échelle normalisée 1/E où larg × haut (unités de dessin) tient dans la zone (mm) ; None sinon."""
    tient = lambda e: larg * mm / e <= zone_l and haut * mm / e <= zone_h
    if imposee: return imposee if tient(imposee) else None
    return next((e for e in choix if tient(e)), None)


class Planche:
    """Dessin en vraie grandeur dans l'espace objet ; tout l'habillage est coté en millimètres de papier.

    mm : millimètres par unité de dessin (1000 si le dessin est en mètres). u : unités de dessin par mm de papier."""

    def __init__(self, prefixe, calques, fmt="A3", echelle=1, mm=1):
        self.fmt, (self.L, self.H) = fmt, FORMATS[fmt]
        self.E, self.u, self.pre = echelle, echelle / mm, prefixe
        self.x0 = self.y0 = 0.0
        self.alertes, self.csv, self.resume, self.extras, self.deborde = [], [], "", {}, False
        self.doc = ezdxf.new("R2018", setup=True)
        self.doc.units = ezdxf.units.M if mm == 1000 else ezdxf.units.MM
        self.msp = self.doc.modelspace()
        for nom, couleur, trait in [*calques, ("CADRE", 7, "CONTINUOUS"), ("TEXTES", 7, "CONTINUOUS"),
                                    ("TABLEAU", 4, "CONTINUOUS"), ("COTES", 1, "CONTINUOUS")]:
            self.doc.layers.add(self.c(nom), color=couleur, linetype=trait)
        self.doc.header["$LTSCALE"] = 0.35 * self.u
        self.doc.styles.add("PLAN", font="arial.ttf")
        cotes = self.doc.dimstyles.new("PLAN")
        for k, v in dict(dimtxt=2.0, dimasz=2.0, dimexe=1.0, dimexo=1.2, dimgap=0.6).items():
            cotes.dxf.set(k, v * self.u)
        for k, v in dict(dimdec=2, dimzin=0, dimdsep=44, dimtad=1, dimclrd=1, dimclre=1, dimclrt=1, dimtxsty="PLAN").items():
            cotes.dxf.set(k, v)

    def c(self, nom):
        return f"{self.pre}-{nom}"

    # ---- repérage : pt() convertit des mm de papier en coordonnées de dessin
    def pt(self, x, y):
        return self.x0 + x * self.u, self.y0 + y * self.u

    def centrer(self, boite, zone):
        """Place la feuille pour que le centre de boite (unités de dessin) tombe au centre de zone (x, y, l, h en mm)."""
        x, y, l, h = zone
        self.x0 = (boite[0] + boite[2]) / 2 - (x + l / 2) * self.u
        self.y0 = (boite[1] + boite[3]) / 2 - (y + h / 2) * self.u

    # ---- tracés en coordonnées de dessin, hauteurs de texte en mm de papier
    def ligne(self, a, b, calque="CADRE", ep=25, **k):
        return self.msp.add_line(a, b, dxfattribs={"layer": self.c(calque), "lineweight": ep, **k})

    def poly(self, pts, calque="CADRE", ferme=True, ep=25, **k):
        return self.msp.add_lwpolyline(pts, close=ferme, dxfattribs={"layer": self.c(calque), "lineweight": ep, **k})

    def cercle(self, p, r, calque="CADRE", ep=25, **k):
        """r en mm de papier."""
        return self.msp.add_circle(p, r * self.u, dxfattribs={"layer": self.c(calque), "lineweight": ep, **k})

    def solide(self, pts, calque="CADRE", **k):
        return self.msp.add_solid(pts, dxfattribs={"layer": self.c(calque), **k})

    def hachure(self, contours, motif, calque, echelle, couleur=256, angle=0):
        h = self.msp.add_hatch(dxfattribs={"layer": self.c(calque)})
        h.set_pattern_fill(motif, color=couleur, scale=echelle, angle=angle)
        for i, pts in enumerate(contours):
            h.paths.add_polyline_path(pts, is_closed=True, flags=1 if i == 0 else 16)

    def texte(self, s, p, h=2.0, al=TA.MIDDLE_CENTER, calque="TEXTES", couleur=256, rot=0, largeur=None):
        """largeur (mm) : le texte est réduit s'il la dépasse."""
        s = str(s)
        if largeur and s: h = min(h, largeur / POLICE.text_width(s))
        self.msp.add_text(s, height=h * self.u, rotation=rot, dxfattribs={
            "layer": self.c(calque), "style": "PLAN", "color": couleur}).set_placement(p, align=al)

    def cote(self, p1, p2, base, angle=0, texte="<>", **dim):
        self.msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, text=texte, dimstyle="PLAN", override=dim,
                                dxfattribs={"layer": self.c("COTES")}).render()

    # ---- habillage en mm de papier, origine au coin inférieur gauche de la feuille
    def cadre(self, titre, sous_titre=""):
        self.poly([self.pt(*p) for p in ((MARGE, MARGE), (self.L - MARGE, MARGE), (self.L - MARGE, self.H - MARGE),
                                         (MARGE, self.H - MARGE))], ep=70)
        self.texte(titre, self.pt(MARGE + 5, self.H - MARGE - 5), 3.5, TA.MIDDLE_LEFT)
        if sous_titre: self.texte(sous_titre, self.pt(MARGE + 5, self.H - MARGE - 10.5), 2.0, TA.MIDDLE_LEFT)

    def nord(self, x, y, angle=0):
        """Flèche du Nord ; angle en degrés, sens horaire depuis le haut de la feuille."""
        import math
        a = math.radians(angle); s, c = math.sin(a), math.cos(a)
        r = lambda dx, dy: self.pt(x + dx * c + dy * s, y - dx * s + dy * c)
        self.cercle(self.pt(x, y), 4)
        self.solide([r(0, 4), r(-1.4, -2.4), r(1.4, -2.4)])
        self.texte("N", r(0, 6.2), 2.8)

    def tableau(self, x, y, titre, colonnes, lignes, h=1.7, pas=4.2, pied=()):
        """colonnes : (nom, largeur mm, "g" | "c" | "d"). Retourne l'ordonnée libre sous le tableau."""
        larg = sum(c[1] for c in colonnes)
        if titre: self.texte(titre, self.pt(x, y), 2.2, TA.TOP_LEFT); y -= 3.6
        n = len(lignes) + 1
        for k in range(n + 1 + len(pied)):
            self.ligne(self.pt(x, y - k * pas), self.pt(x + larg, y - k * pas), "TABLEAU", 18)
        bas = y - (n + len(pied)) * pas
        for xx in (x, x + larg): self.ligne(self.pt(xx, y), self.pt(xx, bas), "TABLEAU", 18)
        xx = x
        for i, (nom, l, al) in enumerate(colonnes):
            if i: self.ligne(self.pt(xx, y), self.pt(xx, y - n * pas), "TABLEAU", 18)
            self.texte(nom, self.pt(xx + l / 2, y - pas / 2), h * 0.9, couleur=4, largeur=l - 1)
            for k, ligne in enumerate(lignes):
                dx, a = {"g": (1, TA.MIDDLE_LEFT), "c": (l / 2, TA.MIDDLE_CENTER), "d": (l - 1, TA.MIDDLE_RIGHT)}[al]
                self.texte(ligne[i], self.pt(xx + dx, y - (k + 1.5) * pas), h, a, largeur=l - 1.6)
            xx += l
        for k, s in enumerate(pied):
            self.texte(s, self.pt(x + 1, y - (n + k + 0.5) * pas), h, TA.MIDDLE_LEFT, largeur=larg - 2)
        return bas - 5

    def notes(self, x, y, titre, lignes, largeur, h=1.7):
        self.texte(titre, self.pt(x, y), 2.2, TA.TOP_LEFT); y -= 5
        for s in lignes:
            # coupe la ligne sur les espaces au lieu de réduire le texte
            mots, courant = s.split(" "), ""
            for m in mots + [None]:
                essai = f"{courant} {m}".strip() if m is not None else None
                if essai and POLICE.text_width(essai) * h <= largeur: courant = essai; continue
                self.texte(courant, self.pt(x, y), h, TA.MIDDLE_LEFT); y -= h * 1.75
                courant = m
        return y - 3

    def limite(self, y, plancher=MARGE + CART_H + 2):
        """Signale que le contenu descend trop bas : la planche est refaite sur le format supérieur."""
        if y < plancher: self.deborde = True

    def cartouche(self, gauche, milieu, ref, echelle=None):
        """gauche : 4 couples (libellé, valeur) ; milieu : 3 couples."""
        x, y, w, h = self.L - MARGE - CART_L, MARGE, CART_L, CART_H
        c1, c2 = x + 0.58 * w, x + 0.8 * w
        L = lambda a, b, ep=18, **k: self.ligne(self.pt(*a), self.pt(*b), ep=ep, **k)
        L((x, y), (x, y + h), 50); L((x, y + h), (x + w, y + h), 50)
        L((c1, y), (c1, y + h)); L((c2, y), (c2, y + h)); L((c2, y + h / 2), (x + w, y + h / 2))
        for champs, xa, xb, ht in ((gauche, x, c1, 2.2), (milieu, c1, c2, 1.8)):
            pas = h / len(champs)
            for i, (k, v) in enumerate(champs):
                haut = y + h - i * pas
                if i: L((xa, haut), (xb, haut), color=8)
                self.texte(k, self.pt(xa + 1.2, haut - 1.5), 1.2, TA.MIDDLE_LEFT, couleur=8)
                self.texte(v or "-", self.pt(xa + 1.2, haut - pas * 0.65), ht, TA.MIDDLE_LEFT, largeur=xb - xa - 2.4)
        self.texte("ÉCHELLE", self.pt(c2 + 1.2, y + h - 1.5), 1.2, TA.MIDDLE_LEFT, couleur=8)
        self.texte(echelle or f"1/{g(self.E)}", self.pt(c2 + 1.2, y + h - 6), 2.8, TA.MIDDLE_LEFT, largeur=x + w - c2 - 2.4)
        self.texte(f"FORMAT {self.fmt}", self.pt(c2 + 1.2, y + h - 11), 1.6, TA.MIDDLE_LEFT)
        self.texte("RÉF.", self.pt(c2 + 1.2, y + h / 2 - 1.5), 1.2, TA.MIDDLE_LEFT, couleur=8)
        self.texte(ref, self.pt(c2 + 1.2, y + 5), 4.5, TA.MIDDLE_LEFT, couleur=4, largeur=x + w - c2 - 2.4)

    # ---- exports
    def enregistrer(self, dxf, pdf=None, png=None):
        self.doc.layers.add("VIEWPORTS").dxf.plot = 0
        pres = self.doc.layout("Layout1")
        pres.page_setup(size=(self.L, self.H), margins=(0, 0, 0, 0), units="mm")
        centre = self.pt(self.L / 2, self.H / 2)
        pres.add_viewport(center=(self.L / 2, self.H / 2), size=(self.L, self.H), view_center_point=centre,
                          view_height=self.H * self.u)
        self.doc.layouts.rename("Layout1", self.fmt)
        self.doc.set_modelspace_vport(height=self.H * self.u * 1.03, center=centre)
        self.doc.saveas(dxf)
        for f in (pdf, png):
            if f: self._image(f)

    def _image(self, chemin):
        """PDF : noir et gris sur blanc, aux dimensions exactes du papier. PNG : couleurs sur fond sombre."""
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import PathPatch
        from ezdxf.npshapes import to_matplotlib_path
        from ezdxf.addons.drawing import RenderContext, Frontend
        from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
        from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy
        papier = not str(chemin).lower().endswith(".png")
        # ezdxf passe les épaisseurs en mm à matplotlib, qui attend des points : facteur 72 / 25,4
        cfg = Configuration(background_policy=BackgroundPolicy.WHITE if papier else BackgroundPolicy.DEFAULT,
                            lineweight_scaling=72 / 25.4 if papier else 2, min_lineweight=0.35)

        class Rendu(MatplotlibBackend):
            """Garde le sens des contours de la police : la détection des trous d'ezdxf remplit à moitié le « Ø »."""
            def draw_filled_paths(self, paths, properties):
                self.ax.add_patch(PathPatch(to_matplotlib_path(paths), color=properties.color, linewidth=0, zorder=self._get_z()))
        fig = plt.figure(figsize=(self.L / 25.4, self.H / 25.4)); ax = fig.add_axes([0, 0, 1, 1])
        rendu = Frontend(RenderContext(self.doc), Rendu(ax, adjust_figure=False), config=cfg)
        def imprimer(_, prop):
            r, v, b = prop.color[1:3], prop.color[3:5], prop.color[5:7]
            prop.color = "#9a9a9a" if r == v == b and r.lower() not in ("00", "ff") else "#000000"
        if papier: rendu.push_property_override_function(imprimer)
        rendu.draw_layout(self.msp)
        ax.set_aspect("auto")
        ax.set_xlim(self.x0, self.x0 + self.L * self.u); ax.set_ylim(self.y0, self.y0 + self.H * self.u)
        fig.savefig(chemin, dpi=110, facecolor="white" if papier else "#212830"); plt.close(fig)


def executer(dessiner, valider, extras=()):
    """Ligne de commande commune. dessiner(d, format) rend une Planche, ou None si l'échelle ne tient pas."""
    for flux in (sys.stdout, sys.stderr): flux.reconfigure(errors="replace")   # console Windows non UTF-8
    ap = argparse.ArgumentParser(); ap.add_argument("donnees"); ap.add_argument("sortie")
    for o in ("pdf", "png", "csv", *extras): ap.add_argument(f"--{o}")
    a = vars(ap.parse_args())
    try:
        try:
            d = json.load(open(a["donnees"], encoding="utf-8"))
        except OSError as e:
            raise ErreurDonnees(f"fichier illisible : {a['donnees']} ({e.strerror})")
        except json.JSONDecodeError as e:
            raise ErreurDonnees(f"JSON invalide, ligne {e.lineno}, colonne {e.colno} : {e.msg}")
        valider(d)
        noms = list(FORMATS); voulu = d.get("format", "A3")
        if voulu not in FORMATS: raise ErreurDonnees(f"format « {voulu} » inconnu ({', '.join(noms)}).")
        for f in noms[noms.index(voulu):]:
            p = dessiner(d, f)
            if p and not p.deborde: break
        else:
            raise ErreurDonnees("le dessin ne tient pas sur un A0 : retirer « echelle » ou découper le projet.")
    except ErreurDonnees as e:
        sys.exit(f"Erreur : {e}")
    if p.fmt != voulu: p.alertes.insert(0, f"le format {voulu} est trop petit : plan établi en {p.fmt}.")
    p.enregistrer(a["sortie"], a["pdf"], a["png"])
    if a["csv"]:
        with open(a["csv"], "w", encoding="utf-8-sig", newline="") as f:   # BOM et « ; » : s'ouvre tel quel dans Excel
            csv.writer(f, delimiter=";").writerows(p.csv)
    for o in extras:
        if a[o]:
            if o not in p.extras: sys.exit(f"Erreur : export {o.upper()} impossible avec ces données.")
            open(a[o], "w", encoding="utf-8").write(p.extras[o])
    print(p.resume)
    for s in p.alertes: print("À VÉRIFIER :", s)
    print("Fichiers :", ", ".join(v for k, v in a.items() if v and k != "donnees"))
