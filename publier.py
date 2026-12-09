"""Publier une nouvelle version de la caisse pour les boulangeries (développeur seulement).

    python publier.py                        -> demande les nouveautés, version suivante (1.0.3 -> 1.0.4)
    python publier.py --version 1.1.0        -> numéro choisi
    python publier.py --note "…" --note "…"  -> nouveautés sans questions
    python publier.py --sans-envoi           -> prépare les fichiers sans les mettre en ligne

Fabrique le programme (zip des fichiers suivis par git, sans data/, tests/ ni outils/),
calcule son empreinte, écrit version.json et copie le tout dans le site
(bpo-manager/static/caisse : le coin « caisse », séparé du jeu), puis met le site en ligne (git push).
Les caisses installées le voient au plus tard 6 h après (ou au démarrage) : bandeau « nouvelle version »
pour l'admin, puis Paramètres → Mises à jour.
"""
import argparse
import base64
import hashlib
import json
import os
import subprocess
import zipfile
from datetime import datetime
from pathlib import Path

DEV = Path(__file__).resolve().parent
SITE = Path(r"C:\dev\bpo-manager")
# CAISSE_DEST : dossier d'essai (rien n'est envoyé au site).
DEST = Path(os.environ["CAISSE_DEST"]) if os.environ.get("CAISSE_DEST") else SITE / "static" / "caisse"
GARDER = 3   # dernières versions gardées sur le site
# Clé secrète qui signe chaque version : JAMAIS dans le projet ni sur le site. À garder aussi sur une
# clé USB : sans elle, plus aucune mise à jour ne peut être publiée (il faudrait réinstaller à la main).
CLE_SECRETE = Path.home() / ".caisse-boulangerie" / "cle_signature_privee.pem"


def signer(contenu):
    from cryptography.hazmat.primitives import serialization
    cle = serialization.load_pem_private_key(CLE_SECRETE.read_bytes(), password=None)
    return base64.b64encode(cle.sign(contenu)).decode("ascii")

# Ce qui ne part jamais chez les boulangeries
EXCLUS = ("data/", "tests/", "outils/", "maj/", ".claude/", "publier.py", ".gitignore", ".gitattributes")


def git(dossier, *args):
    return subprocess.run(["git", *args], cwd=dossier, capture_output=True, text=True, encoding="utf-8")


def fichiers_programme():
    """Fichiers suivis par git (donc jamais la base ni les sauvegardes), moins les outils du développeur."""
    suivis = git(DEV, "ls-files").stdout.splitlines()
    return [f for f in suivis if not f.startswith(EXCLUS) and (DEV / f).is_file()]


def version_suivante():
    try:
        actuelle = json.loads((DEST / "version.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        actuelle = (DEV / "VERSION").read_text(encoding="utf-8").strip()
        return actuelle or "1.0.0"
    morceaux = [int(x) for x in actuelle.split(".")]
    morceaux[-1] += 1
    return ".".join(map(str, morceaux))


def main():
    parser = argparse.ArgumentParser(description="Publier une version de la caisse")
    parser.add_argument("--version")
    parser.add_argument("--note", action="append", default=[])
    parser.add_argument("--sans-envoi", action="store_true")
    args = parser.parse_args()

    if not CLE_SECRETE.exists():
        print(f"Clé de signature introuvable ({CLE_SECRETE}) : publication annulée.")
        return
    if git(DEV, "status", "--porcelain").stdout.strip():
        print("Des changements ne sont pas enregistrés (git commit) : publication annulée.")
        return
    version = args.version or version_suivante()
    notes = args.note
    if not notes:
        print(f"Nouveautés de la version {version} (une par ligne, ligne vide pour finir) :")
        while True:
            ligne = input("  • ").strip()
            if not ligne:
                break
            notes.append(ligne)

    (DEV / "VERSION").write_text(version + "\n", encoding="utf-8")
    git(DEV, "add", "VERSION")
    git(DEV, "commit", "-q", "-m", f"Version {version} publiée")

    DEST.mkdir(parents=True, exist_ok=True)
    nom = f"caisse-{version}.zip"
    archive = DEST / nom
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for f in fichiers_programme():
            z.write(DEV / f, f)
    contenu = archive.read_bytes()
    info = {"version": version, "date": datetime.now().strftime("%Y-%m-%d %H:%M"), "notes": notes,
            "fichier": nom, "sha256": hashlib.sha256(contenu).hexdigest(), "taille": len(contenu),
            "signature": signer(contenu)}
    (DEST / "version.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    for vieux in sorted(DEST.glob("caisse-*.zip"), key=lambda p: p.stat().st_mtime)[:-GARDER]:
        vieux.unlink()
    print(f"\nVersion {version} prête : {archive.name} ({len(contenu) // 1024} Ko)")

    if args.sans_envoi:
        print("Pas mise en ligne (--sans-envoi).")
        return
    git(SITE, "pull", "-q", "--rebase", "--autostash", "origin", "main")
    git(SITE, "add", "-A", "static/caisse")
    r = git(SITE, "commit", "-q", "-m", f"Caisse boulangerie {version}\n\n" + "\n".join(f"- {n}" for n in notes))
    if r.returncode != 0:
        print("Rien de nouveau à envoyer au site :", r.stdout or r.stderr)
        return
    r = git(SITE, "push", "-q", "origin", "main")
    print("Mise en ligne sur patpa.space :", "OK" if r.returncode == 0 else f"ÉCHEC\n{r.stderr}")


if __name__ == "__main__":
    main()
