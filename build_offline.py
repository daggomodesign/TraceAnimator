from pathlib import Path

ROOT = Path(__file__).resolve().parent
html = (ROOT / "index.html").read_text(encoding="utf-8")
for name in ("editor", "mouse-touch", "palco"):
    tag = f'<link rel="stylesheet" href="styles/{name}.css">'
    if html.count(tag) != 1:
        raise ValueError(f"Estilo não encontrado: {name}")
    css = (ROOT / "styles" / f"{name}.css").read_text(encoding="utf-8")
    html = html.replace(tag, "<style>\n" + css + "</style>", 1)
for name in [*(f"editor-{i:02}" for i in range(1, 7)), "mouse-touch", "palco"]:
    tag = f'<script defer src="src/{name}.js"></script>'
    if html.count(tag) != 1:
        raise ValueError(f"Script não encontrado: {name}")
    js = (ROOT / "src" / f"{name}.js").read_text(encoding="utf-8")
    if "</script" in js.lower():
        raise ValueError(f"Script contém fechamento HTML: {name}")
    html = html.replace(tag, "<script>\n" + js + "</script>", 1)
out = ROOT / "dist" / "TraceAnimator.html"
out.parent.mkdir(exist_ok=True)
out.write_text(html, encoding="utf-8")
print(f"Criado: {out}")
