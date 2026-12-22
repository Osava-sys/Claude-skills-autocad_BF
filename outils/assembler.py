"""Recopie commun/planche.py dans chaque skill et fabrique zips/*.zip pour l'application Claude.
À relancer après toute modification. Avec --apercus, redessine aussi les images du README.
"""
import shutil, subprocess, sys, zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SKILLS = sorted(p for p in (RACINE / "skills").iterdir() if p.is_dir())


def fichiers(skill):
    return sorted(f for f in skill.rglob("*") if f.is_file() and "__pycache__" not in f.parts)


def main():
    (RACINE / "zips").mkdir(exist_ok=True); (RACINE / "apercus").mkdir(exist_ok=True)
    for skill in SKILLS:
        shutil.copyfile(RACINE / "commun" / "planche.py", skill / "scripts" / "planche.py")
        with zipfile.ZipFile(RACINE / "zips" / f"{skill.name}.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for f in fichiers(skill):                    # date fixe : un zip inchangé ne crée pas de différence dans git
                z.writestr(zipfile.ZipInfo(f.relative_to(skill.parent).as_posix(), (2026, 1, 1, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)
        if "--apercus" in sys.argv:
            for ex in sorted((skill / "exemples").glob("*.json")):
                dxf = RACINE / "apercus" / f"{ex.stem}.dxf"
                subprocess.run([sys.executable, skill / "scripts" / "generer.py", ex, dxf, "--png", dxf.with_suffix(".png")], check=True)
                dxf.unlink()
        print("OK", skill.name)


if __name__ == "__main__":
    main()
