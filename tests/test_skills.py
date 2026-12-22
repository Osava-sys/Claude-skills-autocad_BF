"""Contrôles des cinq skills. Lancer : python -m unittest discover -s tests"""
import importlib.util, json, math, os, re, subprocess, sys, tempfile, unittest, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import ezdxf

RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE / "commun"), str(RACINE / "outils")]
from assembler import SKILLS, fichiers
from planche import FORMATS, ErreurDonnees


def charger(nom):
    spec = importlib.util.spec_from_file_location(nom.replace("-", "_"), RACINE / "skills" / nom / "scripts" / "generer.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def exemple(skill, nom):
    return json.loads((RACINE / "skills" / skill / "exemples" / f"{nom}.json").read_text(encoding="utf-8"))


def lancer(skill, donnees, *options):
    return subprocess.run([sys.executable, RACINE / "skills" / skill / "scripts" / "generer.py", donnees, *options],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1"})


class Exemples(unittest.TestCase):
    """Chaque exemple passe par la vraie ligne de commande : DXF sain, échelle et papier exacts."""
    def test_exemples(self):
        cas = [(s.name, ex) for s in SKILLS for ex in sorted((s / "exemples").glob("*.json"))]
        with tempfile.TemporaryDirectory() as t, ThreadPoolExecutor(4) as pool:
            sorties = [{k: Path(t, f"{ex.stem}.{k}") for k in ("dxf", "pdf", "csv")} for _, ex in cas]
            resultats = pool.map(lambda c, f: lancer(*c, f["dxf"], "--pdf", f["pdf"], "--csv", f["csv"]), cas, sorties)
            for (_, ex), f, r in zip(cas, sorties, resultats):
                with self.subTest(ex.stem): self.controler(f, r)

    def controler(self, f, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        doc = ezdxf.readfile(f["dxf"]); audit = doc.audit(); self.assertFalse(audit.errors, audit.errors[:3])
        fmt = next(n for n in doc.layout_names() if n in FORMATS); L, H = FORMATS[fmt]
        boite = [float(v) for v in re.search(rb"/MediaBox \[([^\]]+)\]", f["pdf"].read_bytes()).group(1).split()]
        self.assertAlmostEqual(boite[2] * 25.4 / 72, L, delta=0.1); self.assertAlmostEqual(boite[3] * 25.4 / 72, H, delta=0.1)
        fen = next(v for v in doc.layout(fmt).query("VIEWPORT") if v.dxf.id != 1)
        m = re.search(r"échelle (?:H )?1([/:])(\d+)", r.stdout)
        if m:                                            # unités dessinées par mm de papier : 1/100 en mètres donne 0,1
            self.assertAlmostEqual(fen.dxf.view_height / fen.dxf.height, int(m[2]) / (1000 if m[1] == "/" else 1), places=6)
        self.assertGreater(len(f["csv"].read_text(encoding="utf-8-sig").splitlines()), 2)

    def test_messages_erreur(self):
        cas = [("plan-de-bornage", {"bornes": [{"id": "A", "x": 0, "y": 0}] * 2}, "3 bornes"),
               ("plan-de-bornage", {"bornes": [{"id": i, "x": x, "y": y} for i, x, y in (("A", 0, 0), ("B", 9, 9), ("C", 9, 0), ("D", 0, 9))]}, "se croise"),
               ("plan-architectural", {"pieces": [{"nom": "Séjour", "x": 0, "y": 0, "largeur": 4}]}, "longueur"),
               ("profil-en-long", {"terrain": [[0, 1], [0, 2]], "ligne_rouge": [[0, 1], [9, 1]]}, "croître"),
               ("bride-mecanique", {"DN": 100, "PN": 25}, "PN 25"),
               ("bride-mecanique", {"D_ext": 100, "D_percage": 95, "n_trous": 4, "d_trou": 14, "epaisseur": 10}, "débordent"),
               ("schema-unifilaire", {"circuits": [{"id": "C1", "designation": "Clim", "puissance": "?", "type": "specialise", "longueur": 9}]}, "puissance")]
        with tempfile.TemporaryDirectory() as t:
            for i, (skill, donnees, attendu) in enumerate(cas):
                with self.subTest(attendu):
                    j = Path(t, f"{i}.json"); j.write_text(json.dumps(donnees), encoding="utf-8")
                    r = lancer(skill, j, Path(t, f"{i}.dxf"))
                    self.assertEqual(r.returncode, 1); self.assertIn("Erreur :", r.stderr); self.assertIn(attendu, r.stderr)
                    self.assertNotIn("Traceback", r.stderr); self.assertFalse(Path(t, f"{i}.dxf").exists())


class Bornage(unittest.TestCase):
    m = charger("plan-de-bornage")

    def test_projections(self):
        """Valeurs de référence calculées avec pyproj (PROJ)."""
        for lon, lat, ref in ((-1.5197, 12.3714, {"UTM30N": (660936.511, 1368068.3608), "UTM31N": (8206.8943, 1371785.0533), "BFTM": (597858.4565, 1367622.9482)}),
                              (-4.2979, 11.1771, {"UTM30N": (358286.4452, 1235872.7519), "BFTM": (294417.4667, 1237008.7255)}),
                              (0.3582, 12.0616, {"UTM30N": (865679.7955, 1335606.5194), "UTM31N": (212387.8716, 1334751.541), "BFTM": (802268.4968, 1334050.8259)})):
            for s, (x, y) in ref.items():
                with self.subTest(s, lon=lon):
                    a, b = self.m.depuis_geo(lon, lat, s)
                    self.assertAlmostEqual(a, x, delta=0.001); self.assertAlmostEqual(b, y, delta=0.001)
                    c, e = self.m.vers_geo(x, y, s)
                    self.assertAlmostEqual(c, lon, delta=1e-8); self.assertAlmostEqual(e, lat, delta=1e-8)

    def test_cheminement(self):
        carre = [("B", 0, 100), ("C", 100, 100), ("D", 200, 100), ("A", 300, 100.04)]
        bornes, f = self.m.cheminement({"depart": {"id": "A", "x": 1000, "y": 2000}, "cotes": [dict(vers=v, gisement=a, distance=l) for v, a, l in carre]}, "gr")
        self.assertAlmostEqual(f["f"], 0.04, places=6); self.assertAlmostEqual(f["rel"], 400.04 / 0.04, places=3)
        self.assertEqual((bornes[0]["x"], bornes[0]["y"]), (1000, 2000)); self.assertAlmostEqual(bornes[2]["x"], 1100, delta=0.03)

    def test_angles(self):
        self.assertAlmostEqual(self.m.lire_angle("84°57'30\"", "dms"), 84 + 57.5 / 60); self.assertEqual(self.m.lire_angle(100, "gr"), 90)
        self.assertEqual(self.m.angle_txt(59.99999, "dms"), "60°00'00,0\""); self.assertEqual(self.m.ha_a_ca(9999.6), "1 ha 00 a 00 ca")


class Profil(unittest.TestCase):
    m = charger("profil-en-long")

    def test_cubatures(self):
        """Terrain et projet horizontaux, 2 m d'écart : prisme de section connue, largeur × h + talus × h²."""
        T = [(0, 101), (100, 101)]
        self.assertAlmostEqual(self.m.terrassements(T, lambda x: 99, [0, 100], 7, 1, 1.5)[-1][2], (7 * 2 + 1 * 4) * 100)
        self.assertAlmostEqual(self.m.terrassements(T, lambda x: 103, [0, 100], 7, 1, 1.5)[-1][3], (7 * 2 + 1.5 * 4) * 100)

    def test_raccordement(self):
        r = self.m.LigneRouge([(0, 0), (100, 2, 1000), (200, 0)]); c = r.racc[0]
        self.assertAlmostEqual(c["L"], 40); self.assertAlmostEqual(r.z(80), 1.6); self.assertAlmostEqual(r.z(120), 1.6)
        self.assertAlmostEqual(r.z(100), 2 - 40**2 / (8 * 1000))      # flèche L² / 8R

    def test_points_bas(self):
        self.assertEqual(self.m.points_bas([(0, 5), (10, 3), (20, 5), (30, 4.9), (40, 6)]), [(10, 3)])


class Bride(unittest.TestCase):
    m = charger("bride-mecanique")

    def test_table(self):
        """Toutes les brides de la table ont une géométrie possible, une vis au bon diamètre et une masse croissante."""
        for pn, table in self.m.NORME.items():
            for typ in self.m.TYPES:
                avant = prec = 0
                for dn in table:
                    with self.subTest(pn=pn, typ=typ, dn=dn):
                        d = {"DN": dn, "PN": pn, "type": typ}; self.m.valider(d); kg = self.m.masse(d)
                        self.assertEqual(self.m.TROU_VIS[d["d_trou"]], d["vis"]); self.assertEqual(d["n_trous"] % 4, 0)
                        self.assertLess(d["D_portee"], d["D_percage"] - d["d_trou"] + 1); self.assertGreater(kg, avant); avant = kg
                        self.assertGreater(d["D_percage"], prec); prec = d["D_percage"]
                        self.assertGreaterEqual((d["D_ext"] - d["D_percage"]) / 2, 0.9 * d["d_trou"])      # pince des trous

    def test_masse(self):
        d = {"D_ext": 200, "D_percage": 150, "n_trous": 4, "d_trou": 20, "epaisseur": 20, "D_alesage": 100}; self.m.valider(d)
        self.assertAlmostEqual(self.m.masse(d), math.pi / 4 * (200**2 - 100**2 - 4 * 20**2) * 20 * 7.85e-6)

    def test_cote_imposee(self):
        d = {"DN": 200, "PN": 10, "type": "11", "D_alesage": 203}; self.m.valider(d)
        self.assertEqual((d["D_alesage"], d["D_percage"]), (203, 295))


class Electricite(unittest.TestCase):
    m = charger("schema-unifilaire")

    def calcul(self, **k):
        c = dict(id="C1", designation="x", puissance=2070, type="prises", longueur=20) | k.pop("circuit", {})
        d = {"circuits": [c], **k}; self.m.valider(d); return self.m.calculer(d)

    def test_circuit(self):
        c = self.calcul()["C"][0]
        self.assertAlmostEqual(c["Ib"], 10); self.assertEqual((c["In"], c["S"], c["icta"]), (16, 2.5, 20))
        self.assertAlmostEqual(c["Lmax"], 0.8 * 230 * 2.5 / (2 * 0.0225 * 160)); self.assertAlmostEqual(self.m.chute(20, 10, 2.5, 0.9, False), 1.4087, places=3)

    def test_section_augmentee(self):
        self.assertEqual(self.calcul(circuit={"longueur": 80})["C"][0]["S"], 4)                    # Lmax en 2,5 mm² : 64 m
        self.assertEqual(self.calcul(circuit={"courbe": "D", "longueur": 40})["C"][0]["S"], 4)     # Lmax divisée par deux

    def test_toutes_limites_tenues(self):
        b = self.m.calculer(exemple("schema-unifilaire", "villa_f4"))
        self.assertEqual(b["alertes"], []); self.assertLess(b["deseq"], 5); self.assertEqual(b["abo"], "type C, 20 à 30 A")
        for c in b["C"]:
            self.assertLessEqual(c["Ib"], c["In"]); self.assertLessEqual(c["In"], self.m.IZ[3 if c["tri"] else 2][self.m.SECTIONS.index(c["S"])] * b["kt"])
            self.assertLessEqual(c["longueur"], c["Lmax"]); self.assertLessEqual(c["dU"], 3 if c["type"] == "eclairage" else 5)
        self.assertEqual(sum(b["charge"].values()), b["total"])
        for typ in self.m.IN_MIN:                        # une coupure différentielle ne prive jamais de tout un usage
            self.assertTrue(all(any(c["type"] == typ for c in grp) for grp in b["G"]), typ)

    def test_differentiels(self):
        for n in range(1, 30):
            G = self.m.repartir([dict(type="prises", id=i) for i in range(n)])
            self.assertEqual(sum(map(len, G)), n); self.assertLessEqual(max(map(len, G)), 8); self.assertGreaterEqual(len(G), min(n, 2))

    def test_alertes(self):
        self.assertTrue(any("terre" in a for a in self.calcul(resistance_terre=150)["alertes"]))
        self.assertTrue(any("SONABEL" in a for a in self.calcul(circuit={"puissance": 9000})["alertes"]))
        with self.assertRaises(ErreurDonnees): self.calcul(branchement="mono", circuit={"phases": 3})

    def test_groupe(self):
        self.assertEqual(self.calcul(groupe_electrogene=True)["kva"], 3)                            # 2 070 × 0,7 / 0,8 × 1,25 = 2,26 kVA


class Architecture(unittest.TestCase):
    m = charger("plan-architectural")

    def alertes(self, **k):
        d = exemple("plan-architectural", "villa_f3")
        for cle, v in k.items(): d[cle] = d.get(cle, []) + v
        self.m.valider(d); return self.m.dessiner(d, "A3").alertes

    def test_controles(self):
        self.assertEqual(self.alertes(), [])
        self.assertTrue(any("forage" in a.lower() for a in self.alertes(mobilier=[{"type": "forage", "x": 9.5, "y": 10}])))
        self.assertTrue(self.alertes(fenetres=[{"x": 2, "y": 2, "mur": "h", "largeur": 1}]))
        self.assertTrue(self.alertes(mobilier=[{"type": "table_4", "x": 1.1, "y": 0.2}]))          # dans le débattement de l'entrée


class Depot(unittest.TestCase):
    def test_copies_et_zips(self):
        source = (RACINE / "commun" / "planche.py").read_bytes()
        for s in SKILLS:
            with self.subTest(s.name):
                self.assertEqual((s / "scripts" / "planche.py").read_bytes(), source, "lancer : python outils/assembler.py")
                with zipfile.ZipFile(RACINE / "zips" / f"{s.name}.zip") as z:
                    self.assertEqual({n: z.read(n) for n in z.namelist()}, {f.relative_to(s.parent).as_posix(): f.read_bytes() for f in fichiers(s)},
                                     "lancer : python outils/assembler.py")

    def test_descriptions(self):
        """Limites de l'application Claude : nom identique au dossier, description de 1 024 caractères au plus."""
        for s in SKILLS:
            entete = (s / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
            self.assertIn(f"name: {s.name}\n", entete); self.assertLessEqual(len(re.search(r"description: (.+)", entete)[1]), 1024)


if __name__ == "__main__":
    unittest.main()
