"""Build the Vercel demo from the same web files served by app.py."""
import argparse
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "SandhiTrack-Vercel"
ASSETS = (
    "app-192.png", "app-512.png", "app.js", "app.webmanifest", "botanical.webp",
    "features.js", "language.js", "checkin.html", "checkin.js", "index.html", "install.js", "mark.svg", "signin.html", "signin.js",
    "styles.css", "sw.js", "touch-icon.png",
)


def build(release=False):
    sources = {f"public/{name}": ROOT / "web" / name for name in ASSETS}
    sources.update({
        "public/report.html": ROOT / "docs/technical-clinical-report.html",
        "public/report.css": ROOT / "docs/report.css",
        "public/sources.txt": ROOT / "data/SOURCES.md",
    })
    (PACKAGE / "public").mkdir(exist_ok=True)
    for name, source in sources.items():
        shutil.copyfile(source, PACKAGE / name)

    # Only these files belong in the public deployment, never local runtime state.
    files = [".gitignore", ".vercelignore", "vercel.json", "api/bridge.js", *sources]
    with zipfile.ZipFile(PACKAGE.with_suffix(".zip"), "w", zipfile.ZIP_DEFLATED) as archive:
        for name in files:
            archive.write(PACKAGE / name, name)

    if release:
        checkout = ROOT / "local/vercel-release"
        if not (checkout / ".git").is_dir():
            raise SystemExit("Clone SandhiTrack-Project into local/vercel-release first.")
        for name in files:
            target = checkout / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(PACKAGE / name, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", action="store_true", help="Also refresh local/vercel-release.")
    build(parser.parse_args().release)
