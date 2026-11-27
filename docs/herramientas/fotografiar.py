import subprocess, sys
from pathlib import Path
from PIL import Image, ImageChops
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
src = Path(sys.argv[1]); dst = Path(sys.argv[2]); dst.mkdir(parents=True, exist_ok=True)
for h in sorted(src.glob("*.html")):
    png = dst / (h.stem + ".png")
    alto = 900 if h.stem.startswith("01") else 1400
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1.5",
                    f"--window-size=1280,{alto}", "--virtual-time-budget=6000",
                    f"--screenshot={png}", h.resolve().as_uri()], check=True, capture_output=True, timeout=90)
    im = Image.open(png).convert("RGB")
    if not h.stem.startswith("01"):
        # recorta el espacio vacío inferior (mismo color que la última fila)
        fondo = Image.new("RGB", im.size, im.getpixel((im.width - 5, im.height - 5)))
        caja = ImageChops.difference(im.crop((260, 0, im.width, im.height)), fondo.crop((260, 0, im.width, im.height))).getbbox()
        if caja: im = im.crop((0, 0, im.width, min(im.height, caja[3] + 40)))
    im.save(png, optimize=True)
    print(png.name, im.size)
