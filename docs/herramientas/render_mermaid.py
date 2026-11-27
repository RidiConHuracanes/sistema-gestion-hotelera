"""Extrae los bloques ```mermaid de docs/*.md y los renderiza a PNG con Edge headless."""
import html, json, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageChops
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
docs = Path(sys.argv[1]); out = Path(sys.argv[2]).resolve(); out.mkdir(parents=True, exist_ok=True)
PLANTILLA = """<!doctype html><html><head><meta charset="utf-8">
<style>body{margin:0;padding:24px;background:#fff;font-family:Calibri,Arial,sans-serif}</style>
<script src="https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js"></script></head>
<body><pre class="mermaid">%s</pre>
<script>mermaid.initialize({startOnLoad:true, theme:'base', securityLevel:'loose',
 themeVariables:{fontFamily:'Calibri, Arial', fontSize:'16px', primaryColor:'#fff6d6', primaryBorderColor:'#c99400',
 primaryTextColor:'#2b2300', lineColor:'#5c4300', secondaryColor:'#f3f3f3', tertiaryColor:'#ffffff',
 actorBkg:'#fff6d6', actorBorder:'#c99400', noteBkgColor:'#fffbe6', noteBorderColor:'#c99400'},
 er:{useMaxWidth:false, layoutDirection:'LR'}, flowchart:{useMaxWidth:false}, sequence:{useMaxWidth:false}, class:{useMaxWidth:false}, state:{useMaxWidth:false}});</script>
</body></html>"""
manifest = []
for md in sorted(docs.glob("*.md")):
    bloques = re.findall(r"```mermaid\n(.*?)```", md.read_text(encoding="utf-8"), re.S)
    for i, codigo in enumerate(bloques):
        nombre = f"{md.stem}_{i}"
        h = out / f"{nombre}.html"; png = out / f"{nombre}.png"
        h.write_text(PLANTILLA % html.escape(codigo), encoding="utf-8")
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                        "--window-size=3200,2800", "--virtual-time-budget=12000", f"--screenshot={png}", h.as_uri()],
                       check=True, capture_output=True, timeout=120)
        im = Image.open(png).convert("RGB")
        bb = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
        im = im.crop((max(0, bb[0]-20), max(0, bb[1]-20), min(im.width, bb[2]+20), min(im.height, bb[3]+20)))
        im.save(png, optimize=True)
        manifest.append({"md": md.name, "index": i, "png": str(png), "w": im.width, "h": im.height})
        print(nombre, im.size)
(out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
