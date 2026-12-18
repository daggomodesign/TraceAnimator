from pathlib import Path
import argparse
import re

ROOT = Path(__file__).resolve().parent
html = (ROOT / "index.html").read_text(encoding="utf-8")

styles = ("editor", "mouse-touch", "palco", "portrait", "objects", "compact-mobile", "mupi", "workspace", "amoled", "segment-info", "gravity", "gravity-panel", "ui-fixes")
scripts = ("editor-01", "editor-02", "pivot-loupe", "editor-03", "editor-04", "editor-05", "personagem", "editor-06", "sliders") + (
    "mouse-touch",
    "palco",
    "layout",
    "multitrack",
    "objects-model",
    "objects-ui",
    "gesture-recording",
    "mupi",
    "segment-info",
    "gravity-simulation",
    "gravity-ui",
    "gravity-panel",
)


def replace_once(document, tag, replacement, label):
    count = document.count(tag)
    if count != 1:
        raise ValueError(f"Esperava uma referência para {label}; encontrei {count}.")
    return document.replace(tag, replacement, 1)


for name in styles:
    tag = f'<link rel="stylesheet" href="styles/{name}.css">'
    css = (ROOT / "styles" / f"{name}.css").read_text(encoding="utf-8")
    html = replace_once(html, tag, "<style>\n" + css + "\n</style>", f"styles/{name}.css")

for name in scripts:
    tag = f'<script defer src="src/{name}.js"></script>'
    js = (ROOT / "src" / f"{name}.js").read_text(encoding="utf-8")
    if "</script" in js.lower():
        raise ValueError(f"Script contém fechamento HTML: {name}")
    html = replace_once(html, tag, "<script>\n" + js + "\n</script>", f"src/{name}.js")

if re.search(r"(?:src|href)=[\"'](?:src|styles)/", html):
    raise ValueError("O HTML gerado ainda referencia arquivos locais externos.")

parser = argparse.ArgumentParser(description="Monta o TraceAnimator em um único HTML offline.")
parser.add_argument("--output", default="dist/TraceAnimator.html", help="caminho do HTML gerado, relativo à raiz do projeto")
args = parser.parse_args()
out = (ROOT / args.output).resolve()
if not out.is_relative_to(ROOT):
    raise ValueError("O arquivo de saída precisa ficar dentro do projeto.")
out.parent.mkdir(exist_ok=True)
out.write_text(html, encoding="utf-8")
print(f"Criado: {out}")
