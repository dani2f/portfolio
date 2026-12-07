#!/usr/bin/env python3
"""Genera las dos imágenes de un proyecto (escritorio y móvil) a partir de 3 capturas.

    python tools/mockup.py NOMBRE cap1.png cap2.png cap3.png --fondo "#141414" "#141414" --resplandor "#2fd07a"

Crea public/img/proyects/previews/NOMBRE_preview.webp y NOMBRE_preview_mv.webp.
Las capturas van mejor en proporción 4:3 (p. ej. 1180x885). Necesita Playwright.
"""
import argparse, base64, mimetypes
from pathlib import Path
from playwright.sync_api import sync_playwright

W, H = 1920, 1039
SALIDA = Path(__file__).resolve().parent.parent / "public/img/proyects/previews"

# (centro x, centro y, ancho, alto, giro) de cada tablet, calcado de las imágenes originales
DISENOS = {
    "": {"tablets": [(982, 220, 312, 238, 13), (1010, 483, 316, 240, 28), (960, 740, 316, 240, -32)],
         "sombra": (962, 915, 380, 170)},
    "_mv": {"tablets": [(525, 485, 360, 278, -12), (945, 492, 424, 316, 12), (1375, 527, 372, 280, -9)],
            "sombra": (955, 695, 1180, 150)},
}
ORDEN_Z = {"": [1, 2, 0], "_mv": [1, 3, 2]}  # qué tablet queda por encima


def data_uri(ruta):
    tipo = mimetypes.guess_type(ruta)[0] or "image/png"
    return f"data:{tipo};base64," + base64.b64encode(Path(ruta).read_bytes()).decode()


def html(diseno, sufijo, capturas, fondo, resplandor):
    sx, sy, sw, sh = diseno["sombra"]
    luz = [f'<b style="background:radial-gradient(closest-side,{resplandor}55,transparent)"></b>'] if resplandor else []
    piezas = luz + [f'<i style="left:{sx - sw / 2}px;top:{sy - sh / 2}px;width:{sw}px;height:{sh}px"></i>']
    for (x, y, w, h, giro), z, img in zip(diseno["tablets"], ORDEN_Z[sufijo], capturas):
        piezas.append(f'<div style="left:{x - w / 2}px;top:{y - h / 2}px;width:{w}px;height:{h}px;'
                      f'transform:rotate({giro}deg);z-index:{z + 1}"><img src="{img}"></div>')
    return f"""<style>
body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;position:relative;
  background:linear-gradient({fondo[0]} 45%,{fondo[1]})}}
div{{position:absolute;box-sizing:border-box;padding:10px;background:#0a0a0a;border-radius:20px;
  box-shadow:0 0 0 1px #555,0 18px 40px #0005}}
img{{width:100%;height:100%;object-fit:cover;object-position:top;border-radius:10px;display:block}}
b{{position:absolute;left:260px;top:0;width:1400px;height:{H}px}}
i{{position:absolute;border-radius:50%;background:#0006;filter:blur(35px)}}
</style>{''.join(piezas)}"""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("nombre")
    p.add_argument("capturas", nargs=3)
    p.add_argument("--fondo", nargs=2, default=["#e8dfd3", "#c5bcb2"], metavar=("ARRIBA", "ABAJO"))
    p.add_argument("--resplandor", metavar="COLOR", help="luz suave detrás, en formato #rrggbb")
    a = p.parse_args()
    capturas = [data_uri(c) for c in a.capturas]
    SALIDA.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        navegador = pw.chromium.launch()
        pagina = navegador.new_page(viewport={"width": W, "height": H})
        for sufijo, diseno in DISENOS.items():
            pagina.set_content(html(diseno, sufijo, capturas, a.fondo, a.resplandor), wait_until="load")
            png = base64.b64encode(pagina.screenshot()).decode()
            # Chromium convierte a webp, así no hace falta ninguna otra librería
            webp = pagina.evaluate("""async png => {
                const img = new Image(); img.src = 'data:image/png;base64,' + png; await img.decode();
                const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
                c.getContext('2d').drawImage(img, 0, 0);
                return c.toDataURL('image/webp', 0.9).split(',')[1];
            }""", png)
            destino = SALIDA / f"{a.nombre}_preview{sufijo}.webp"
            destino.write_bytes(base64.b64decode(webp))
            print(destino)
        navegador.close()


if __name__ == "__main__":
    main()
