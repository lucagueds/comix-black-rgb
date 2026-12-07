"""Gera o tema 'Comix Black RGB' a partir das formas vetoriais (comix_shapes.py).

- Multi-resolucao: cada quadro tem 32, 48, 64, 96, 128 e 256 px (nitido em qualquer escala/DPI).
- Contorno e detalhes mudam de cor (ciclo arco-iris); a sombra fica neutra (preta), sem halo colorido.
- Folga de 1+ px nas bordas (a sombra nao e cortada), exceto onde a ponta encosta de proposito.
- Hotspots vem da geometria vetorial: todas as variantes com seta usam a mesma ponta.
Gera windows/ (.ani + instaladores) e preview.gif/png.

Uso: python3 tools/build_rgb.py   (requer: pip install resvg_py pillow)
"""
import os, sys, colorsys, io
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comix_shapes as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "windows")
T = "Comix Black RGB"
C.SIZES = [32, 48, 64, 96, 128, 256]
STATIC_N, STATIC_J = 36, 5          # 36 quadros x 5 jiffies = 3 s por volta de cor

DARK_FILL = ("#46464b", "#26262a", "#0e0e10")

def hexc(h, v=1.0, s=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))

def theme(h):
    c = hexc(h)
    return dict(fill=DARK_FILL, ink=c, mark=c, line=c, halo="#101012", shadow=("#000000", 0.5), hue=h)

def colorize(svg, h):
    c, hi, lo = hexc(h), hexc(h, 1.0, 0.55), hexc(h, 0.8)
    f0, f1, f2 = DARK_FILL
    rep = [
        # gradiente "y" (badge de ajuda, ponta do lapis) -> cor atual
        ('stop-color="#fbf37e"', f'stop-color="{hi}"'), ('stop-color="#ebe042"', f'stop-color="{c}"'),
        ('stop-color="#c9bd1c"', f'stop-color="{lo}"'),
        # gradiente "w" (badges pin/pessoa) e "r" (proibido) -> preenchimento escuro
        ('<stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#e2e2e8"/>',
         f'<stop offset="0" stop-color="{f0}"/><stop offset="1" stop-color="{f2}"/>'),
        ('stop-color="#ff6e6e"', f'stop-color="{f0}"'), ('stop-color="#f04040"', f'stop-color="{f1}"'),
        ('stop-color="#cf1f1f"', f'stop-color="{f2}"'),
        # glifos dentro dos badges -> cor atual
        ('r="1.2" fill="#ffffff"', 'r="1.2" fill="#0e0e10"'), ('#4a4a52', c),
        # X do "proibido"
        ('stroke="#ffffff" stroke-width="2.4"', f'stroke="{c}" stroke-width="2.4"'),
        ('stroke="#5e2a2e"', 'stroke="#0e0e10"'),
    ]
    for a, b in rep:
        svg = svg.replace(a, b)
    return svg

SCALE = 0.9   # reduz o desenho em volta do hotspot: deixa folga para a sombra nao ser cortada

def shrink(svg, hot):
    hx, hy = hot
    svg = svg.replace('<g filter="url(#s)">',
                      f'<g transform="translate({hx:.3f},{hy:.3f}) scale({SCALE}) translate({-hx:.3f},{-hy:.3f})"><g filter="url(#s)">', 1)
    return svg.replace("</svg>", "</g></svg>")

def frames_for(fn):
    svgs, hot, j = _frames_for(fn)
    return [shrink(x, hot) for x in svgs], hot, j

def _frames_for(fn):
    """-> (lista de svg, hotspot, jiffies)"""
    res0, hot = fn(theme(0))
    if not isinstance(res0, list):                       # estatico: so a cor anima
        return [colorize(fn(theme(i / STATIC_N))[0], i / STATIC_N) for i in range(STATIC_N)], hot, STATIC_J
    k, j = len(res0), 3                                  # animado (24 quadros x 3 jiffies)
    n = k * 2                                            # 2 voltas da animacao = 1 volta de cor (2,4 s)
    out = []
    for i in range(n):
        h = i / n
        out.append(colorize(fn(theme(h))[0][i % k], h))
    return out, hot, j

ROLES = [("Arrow", "Arrow.ani", C.c_arrow), ("Help", "Help2.ani", C.c_help),
         ("AppStarting", "AppStarting.ani", C.c_working), ("Wait", "Wait.ani", C.c_busy),
         ("Crosshair", "Crosshair.ani", C.c_cross), ("IBeam", "IBeam.ani", C.c_text),
         ("NWPen", "NwPen.ani", C.c_pen), ("No", "No.ani", C.c_no),
         ("SizeNS", "SizeNS.ani", C.c_resize(90)), ("SizeWE", "SizeWE.ani", C.c_resize(0)),
         ("SizeNWSE", "SizeNWSE.ani", C.c_diag(False)), ("SizeNESW", "SizeNESW.ani", C.c_diag(True)),
         ("SizeAll", "SizeAll.ani", C.c_move), ("UpArrow", "UpArrow.ani", C.c_up),
         ("Hand", "Hand.ani", C.c_hand), ("Pin", "Pin.ani", C.c_pin), ("Person", "Person.ani", C.c_person)]

def main():
    os.makedirs(OUT, exist_ok=True)
    prev = {}
    for role, name, fn in ROLES:
        svgs, hot, j = frames_for(fn)
        open(os.path.join(OUT, name), "wb").write(C.ani_bytes(svgs, hot, j))
        prev[role] = ([C.render(s, 96) for s in svgs], j, hot)
        print(f"{role:12} {name:16} {len(svgs)} quadros x {j} jiffies, hot={hot}")
    # preview animado (fundo claro e escuro)
    N, cell = 36, 104
    gif = []
    for k in range(N):
        fr = Image.new("RGBA", (len(ROLES) * cell, 2 * cell), (255, 255, 255, 255))
        fr.paste(Image.new("RGBA", (len(ROLES) * cell, cell), (36, 36, 40, 255)), (0, cell))
        for i, (role, *_r) in enumerate(ROLES):
            ims, j, _ = prev[role]
            im = ims[int(k * 5 / j) % len(ims)]
            for row in (0, 1):
                fr.alpha_composite(im, (i * cell + 4, row * cell + 4))
        gif.append(fr.convert("RGB"))
    gif[0].save(os.path.join(ROOT, "preview.gif"), save_all=True, append_images=gif[1:], duration=83, loop=0)
    gif[0].save(os.path.join(ROOT, "preview.png"))

if __name__ == "__main__":
    main()
