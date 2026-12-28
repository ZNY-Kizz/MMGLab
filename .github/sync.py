"""Copy published site files into MMGLab without importing upstream automation."""
from pathlib import Path
import re
import shutil
import subprocess
import sys

source = Path(sys.argv[1]).resolve()
revision = subprocess.check_output(["git", "-C", source, "rev-parse", "HEAD"], text=True).strip()
folders = ("assets", "cv", "projects", "publications")
pages = {"index.html", "404.html", "lives.html", "member.html", "research.html", "recruit.html"}
base = "/MMGLab/"


def localize(text):
    text = text.replace("https://peiguangjing.github.io/", "https://zny-kizz.github.io/MMGLab/")
    # Root URLs in the legacy redirects and 404 page belong under the project path.
    return re.sub(r"""((?:href|src|poster|url)=["']?)/(?!/|MMGLab/)""",
                  lambda m: m[1] + base, text, flags=re.I)


paths = subprocess.check_output(["git", "-C", source, "ls-files", "-z"]).decode().split("\0")
incoming = set()
for name in filter(None, paths):
    rel = Path(name)
    if name not in pages and rel.parts[0] not in folders:
        continue
    if any(part.startswith(".") for part in rel.parts) or rel.is_absolute():
        raise ValueError(f"Unexpected path: {rel}")
    item = source / rel
    if item.resolve() != item or not item.is_file() or rel.resolve() != Path.cwd() / rel:
        raise ValueError(f"Expected an ordinary file: {rel}")
    incoming.add(rel)

if not (source / "index.html").is_file() or not (source / "assets").is_dir():
    raise ValueError("Missing homepage or assets")
if "</html>" not in (source / "index.html").read_text(encoding="utf-8").lower():
    raise ValueError("Incomplete homepage")

for rel in sorted(incoming):
    rel.parent.mkdir(parents=True, exist_ok=True)
    if rel.suffix == ".html":
        html = (source / rel).read_text(encoding="utf-8")
        rel.write_text(localize(html), encoding="utf-8", newline="\n")
    else:
        shutil.copyfile(source / rel, rel)

# Only the mirrored directories are pruned. Keep old/, verification files and .github/.
for folder in folders:
    for path in Path(folder).rglob("*"):
        if path.is_file() and path not in incoming:
            path.unlink()

Path("site-version.txt").write_text(revision + "\n", encoding="ascii")
print(f"Prepared {len(incoming)} files from {revision}")
