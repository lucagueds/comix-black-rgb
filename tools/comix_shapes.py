"""Gera o tema de cursores estilo Comix (Light e Dark) para Windows 10/11.

As formas foram medidas pixel a pixel na imagem de referencia (Comix White Large
Slim). As coordenadas estao numa grade de 40 unidades = 32 px no tamanho normal.
Cada cursor e exportado como .cur/.ani multi-resolucao (32..256 px).

Uso:  python -I build.py
"""
import io, os, struct, math
from PIL import Image
import resvg_py

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZES = [32, 48, 64, 96, 128, 256]
VB = 40          # 40 unidades = tamanho do canvas
OW = 1.15        # espessura do contorno (unidades) ~0.9 px em 32 px

THEMES = {
    "Light": dict(fill=("#ffffff", "#f1f1f4", "#dcdce3"), ink="#56565f", mark="#6e6e78",
                  line="#7b7b85", halo=None, shadow=("#3c3c5a", 0.36)),
    "Dark":  dict(fill=("#626266", "#424246", "#262628"), ink="#0e0e10", mark="#dadade",
                  line="#1a1a1c", halo="#d8d8dc", shadow=("#000000", 0.45)),
}


# ---------------------------------------------------------------- helpers SVG
def defs(t):
    f0, f1, f2 = t["fill"]
    sc, so = t["shadow"]
    return f"""<defs>
<linearGradient id="f" x1="0" y1="0" x2="0.25" y2="1">
 <stop offset="0" stop-color="{f0}"/><stop offset=".45" stop-color="{f1}"/><stop offset="1" stop-color="{f2}"/></linearGradient>
<linearGradient id="y" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#fbf37e"/><stop offset=".5" stop-color="#ebe042"/><stop offset="1" stop-color="#c9bd1c"/></linearGradient>
<linearGradient id="r" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#ff6e6e"/><stop offset=".5" stop-color="#f04040"/><stop offset="1" stop-color="#cf1f1f"/></linearGradient>
<linearGradient id="w" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#e2e2e8"/></linearGradient>
<filter id="s" x="-30%" y="-30%" width="160%" height="170%" color-interpolation-filters="sRGB">
 <feGaussianBlur in="SourceAlpha" stdDeviation="1.35"/>
 <feOffset dx="0.5" dy="2.6" result="b"/>
 <feFlood flood-color="{sc}" flood-opacity="{so}"/>
 <feComposite in2="b" operator="in"/>
 <feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>"""


def outlined(t, shapes, fill="url(#f)", ink=None):
    """Uniao das formas com um unico contorno fino, cantos levemente arredondados."""
    ink = ink or t["ink"]
    return (f'<g fill="{ink}" stroke="{ink}" stroke-width="{OW * 2}" stroke-linejoin="round" '
            f'stroke-linecap="round">{shapes}</g><g fill="{fill}">{shapes}</g>')


def ln(pts, color, w=1.1):
    d = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts)
    return f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'


def thin(t, pts):
    """Linha fina (texto / mira); no Dark ganha um halo claro para aparecer no escuro."""
    s = ln(pts, t["halo"], 2.9) if t["halo"] else ""
    return s + ln(pts, t["line"], 1.15)


def svg(t, body, dx=0, dy=0):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VB} {VB}" width="{VB}" height="{VB}">'
            f'{defs(t)}<g filter="url(#s)"><g transform="translate({dx},{dy})">{body}</g></g></svg>')


# ----------------------------------------------------------------- formas base
# Seta Comix (medida na ref.): ponta em (4.8, 9.8), "cauda" arredondada embaixo a direita
ARROW = ('<path d="M5,9.8 C10,12 15.5,15 19.6,18.4 C20.6,19.3 20.6,20.4 20.1,21.6 L19.5,24.4 '
         'C21.1,26 22.3,28 22.6,30 C22.9,32.2 20.3,33.4 18.6,32 L15.4,28.6 C14.4,27.9 12,27.4 9.2,27.6 '
         'C7.8,27.7 7.2,26.8 7,25.6 L5.2,12 C5.1,10.9 5,10.3 5,9.8 Z"/>')
TIP = (5, 9.8)
A_DX, A_DY = 2.4 - TIP[0], 2.3 - TIP[1]      # leva a ponta da seta ao canto
A_HOT = (2.4 - 0.6, 2.3 - 0.6)               # hotspot na borda externa da ponta
BADGE = (TIP[0] + 19.4, TIP[1] + 12.9)       # centro do circulo dos emblemas
BR = 8.4


def arrow(t):
    return outlined(t, ARROW)


def badge(t, fill="url(#w)"):
    return outlined(t, f'<circle cx="{BADGE[0]}" cy="{BADGE[1]}" r="{BR}"/>', fill=fill)


def tick(cx, cy, r, ang, color, w=1.15):
    a = math.radians(ang - 90)
    p0 = (cx + math.cos(a) * r, cy + math.sin(a) * r)
    p1 = (cx + math.cos(a) * r * 0.36, cy + math.sin(a) * r * 0.36)
    return ln([p0, p1], color, w)


def poly(pts):
    return '<path d="M' + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + ' Z"/>'


def dbl_arrow(cx, cy, angle, L=14.6):
    """Seta dupla Comix: pontas em ogiva, haste estreita."""
    w, hw, st, back = 7.8, 6.2, 2.8, 10.4
    R = [(L, 0), (L - 3.2, -2.9), (L - 6.4, -5.6), (L - w, -hw), (L - back, -st),
         (-(L - back), -st), (-(L - w), -hw), (-(L - 6.4), -5.6), (-(L - 3.2), -2.9), (-L, 0),
         (-(L - 3.2), 2.9), (-(L - 6.4), 5.6), (-(L - w), hw), (-(L - back), st),
         ((L - back), st), ((L - w), hw), ((L - 6.4), 5.6), ((L - 3.2), 2.9)]
    a = math.radians(angle); c, s = math.cos(a), math.sin(a)
    P = [(cx + x * c - y * s, cy + x * s + y * c) for x, y in R]
    # pontas em curva suave (ogiva): usa curvas quadraticas pelos pontos intermediarios
    def seg(i):
        return f"{P[i][0]:.2f},{P[i][1]:.2f}"
    d = (f"M{seg(0)} Q{seg(1)} {seg(2)} L{seg(3)} L{seg(4)} L{seg(5)} L{seg(6)} L{seg(7)} "
         f"Q{seg(8)} {seg(9)} Q{seg(10)} {seg(11)} L{seg(12)} L{seg(13)} L{seg(14)} L{seg(15)} "
         f"L{seg(16)} Q{seg(17)} {seg(0)} Z")
    return f'<path d="{d}"/>'


# ------------------------------------------------------------------- cursores
def c_arrow(t):
    return svg(t, arrow(t), A_DX, A_DY), A_HOT


def c_help(t):
    bx, by = BADGE
    q = (f'<path d="M{bx-2.4},{by-2.1} C{bx-2.4},{by-4.6} {bx+2.6},{by-4.9} {bx+2.6},{by-2} '
         f'C{bx+2.6},{by-0.2} {bx},{by+0.1} {bx},{by+1.8}" stroke="#3a3a2a" stroke-width="1.5" '
         f'fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
         f'<circle cx="{bx}" cy="{by+4}" r="0.95" fill="#3a3a2a"/>')
    return svg(t, arrow(t) + badge(t, "url(#y)") + q, A_DX, A_DY), A_HOT


def c_working(t, frames=24):
    out = []
    for i in range(frames):
        b = arrow(t) + badge(t, "url(#f)") + tick(*BADGE, BR, i * 360 / frames, t["mark"])
        out.append(svg(t, b, A_DX, A_DY))
    return out, A_HOT


def c_busy(t, frames=24):
    cx, cy, r = 20, 19, 10.4
    out = [svg(t, outlined(t, f'<circle cx="{cx}" cy="{cy}" r="{r}"/>') +
               tick(cx, cy, r, i * 360 / frames, t["mark"])) for i in range(frames)]
    return out, (cx, cy)


def c_cross(t):
    cx, cy, d, r = 20, 19, 10.5, 2.75
    s = thin(t, [(cx, cy - d), (cx, cy + d)]) + thin(t, [(cx - d, cy), (cx + d, cy)])
    for x, y in ((cx, cy - d), (cx, cy + d), (cx - d, cy), (cx + d, cy)):
        s += outlined(t, f'<circle cx="{x}" cy="{y}" r="{r}"/>')
    return svg(t, s), (cx, cy)


def c_text(t):
    cx, cy, d, r = 20, 19, 11, 2.5
    s = thin(t, [(cx, cy - d), (cx, cy + d)])
    s += outlined(t, f'<circle cx="{cx}" cy="{cy-d}" r="{r}"/>')
    s += outlined(t, f'<circle cx="{cx}" cy="{cy+d}" r="{r}"/>')
    return svg(t, s), (cx, cy)


def c_pen(t):
    # medido: ponta em cunha (amarela) embaixo-esq., ponta de tras arredondada
    ox, oy, ang, R = 13.0, 27.5, -46, 4.6
    body = (f'<path d="M5.2,-{R} L19.4,-{R} A{R},{R} 0 0 1 19.4,{R} L5.2,{R} Z"/>')
    tipw = f'<path d="M-{R},0 L0,-{R} L5.2,-{R} L5.2,{R} L0,{R} Z"/>'
    g = f'<g transform="translate({ox},{oy}) rotate({ang})">'
    s = g + outlined(t, body + tipw, fill="url(#f)") + "</g>"
    s += g + f'<path d="M-{R},0 L0,-{R} L1.6,-{R} Q3.6,0 1.6,{R} L0,{R} Z" fill="url(#y)"/>' \
             + f'<path d="M1.6,-{R} Q3.6,0 1.6,{R}" stroke="{t["ink"]}" stroke-width="{OW}" fill="none"/>' + "</g>"
    hot = (ox - R * math.cos(math.radians(ang)) - 0.6, oy - R * math.sin(math.radians(ang)) + 0.6)
    dx, dy = 2.5 - hot[0] + 2.2, 0          # deixa a ponta perto da borda esquerda
    return svg(t, s, dx, dy), (hot[0] + dx, hot[1] + dy)


def c_no(t):
    cx, cy, r = 20, 19, 10.4
    s = outlined(t, f'<circle cx="{cx}" cy="{cy}" r="{r}"/>', fill="url(#r)", ink="#5e3236" if t["halo"] is None else t["ink"])
    k = 3.9
    x = (f'<path d="M{cx-k},{cy-k} L{cx+k},{cy+k} M{cx+k},{cy-k} L{cx-k},{cy+k}" '
         f'stroke-linecap="round"/>')
    s += f'<g fill="none" stroke="#5e2a2e" stroke-width="4.6" stroke-linecap="round">{x}</g>'
    s += f'<g fill="none" stroke="#ffffff" stroke-width="2.4" stroke-linecap="round">{x}</g>'
    return svg(t, s), (cx, cy)


def c_resize(angle):
    def f(t):
        return svg(t, outlined(t, dbl_arrow(20, 19, angle))), (20, 19)
    return f


def c_diag(flip):
    def f(t):
        # medido: pontas em "canto" (90 graus) ligadas por haste diagonal
        sx = -1 if flip else 1
        def p(x, y):
            return f"{20 + sx * x:.2f},{19 + y:.2f}"
        d = (f'<path d="M{p(-10.4,-10.4)} L{p(-2.4,-10.4)} L{p(-3.6,-8.6)} L{p(8.6,3.6)} '
             f'L{p(10.4,2.4)} L{p(10.4,10.4)} L{p(2.4,10.4)} L{p(3.6,8.6)} L{p(-8.6,-3.6)} '
             f'L{p(-10.4,-2.4)} Z"/>')
        return svg(t, outlined(t, d)), (20, 19)
    return f


def c_move(t):
    s = dbl_arrow(20, 19, 0) + dbl_arrow(20, 19, 90)
    return svg(t, outlined(t, s)), (20, 19)


def c_up(t):
    s = ('<path d="M22,7 C25,11 29.6,17 29.6,21.5 C29.6,24 27.6,25.5 25.4,26 L25.4,32.6 '
         'C25.4,35.6 18.6,35.6 18.6,32.6 L18.6,26 C16.4,25.5 14.4,24 14.4,21.5 C14.4,17 19,11 22,7 Z"/>')
    return svg(t, outlined(t, s), -2, -4.4), (20, 2.0)


def c_hand(t):
    s = ('<rect x="11" y="5" width="4.7" height="17" rx="2.35"/>'
         '<rect x="15.6" y="12" width="5.5" height="10" rx="2.75"/>'
         '<rect x="21" y="14.3" width="5.4" height="9" rx="2.7"/>'
         '<rect x="26.3" y="17.8" width="5.3" height="8" rx="2.65"/>'
         '<path d="M9.6,21 L31.6,21 C32.3,26 31,30.6 27.5,32.6 C25,34 18.5,33.8 15.6,32 '
         'C12.4,30 10,27 9.2,23.5 Z"/>'
         '<ellipse cx="10.6" cy="21.4" rx="1.8" ry="2.6"/>')
    m = t["ink"] if t["halo"] is None else t["mark"]
    d = (ln([(15.6, 13.8), (15.5, 18.6)], t["ink"], 1) + ln([(21, 15.8), (21, 18.8)], t["ink"], 1)
         + ln([(26.3, 19.2), (26.3, 21.8)], t["ink"], 1) + ln([(11.6, 20), (13.6, 22.6)], t["ink"], 1)
         + ln([(19.4, 24.0), (19.4, 27.2)], m, 1) + ln([(22.6, 24.2), (22.5, 27.6)], m, 1)
         + ln([(26.6, 26.2), (25.8, 29.0)], m, 1))
    return svg(t, outlined(t, s) + d, 0, -2.6), (13.3, 1.7)


def c_pin(t):
    bx, by = BADGE
    g = (f'<path d="M{bx},{by+5} C{bx-1.6},{by+2.4} {bx-3.2},{by+0.6} {bx-3.2},{by-1.4} '
         f'A3.2,3.2 0 1 1 {bx+3.2},{by-1.4} C{bx+3.2},{by+0.6} {bx+1.6},{by+2.4} {bx},{by+5} Z" '
         f'fill="#4a4a52"/><circle cx="{bx}" cy="{by-1.5}" r="1.2" fill="#ffffff"/>')
    return svg(t, arrow(t) + badge(t) + g, A_DX, A_DY), A_HOT


def c_person(t):
    bx, by = BADGE
    g = (f'<circle cx="{bx}" cy="{by-2.3}" r="2.3" fill="#4a4a52"/>'
         f'<path d="M{bx-4.3},{by+4.6} C{bx-4.3},{by+1.4} {bx-2.4},{by+0.6} {bx},{by+0.6} '
         f'C{bx+2.4},{by+0.6} {bx+4.3},{by+1.4} {bx+4.3},{by+4.6} Z" fill="#4a4a52"/>')
    return svg(t, arrow(t) + badge(t) + g, A_DX, A_DY), A_HOT


# Ordem oficial dos esquemas do Windows (17 papeis)
CURSORS = [
    ("Arrow", "pointer", c_arrow),
    ("Help", "help", c_help),
    ("AppStarting", "working", c_working),
    ("Wait", "busy", c_busy),
    ("Crosshair", "precision", c_cross),
    ("IBeam", "text", c_text),
    ("NWPen", "handwriting", c_pen),
    ("No", "unavailable", c_no),
    ("SizeNS", "vert", c_resize(90)),
    ("SizeWE", "horz", c_resize(0)),
    ("SizeNWSE", "dgn1", c_diag(False)),
    ("SizeNESW", "dgn2", c_diag(True)),
    ("SizeAll", "move", c_move),
    ("UpArrow", "alternate", c_up),
    ("Hand", "link", c_hand),
    ("Pin", "pin", c_pin),
    ("Person", "person", c_person),
]


# --------------------------------------------------------------- CUR / ANI
def render(svg_text, size):
    png = resvg_py.svg_to_bytes(svg_string=svg_text, width=size, height=size)
    return Image.open(io.BytesIO(png)).convert("RGBA")


def dib(img):
    w, h = img.size
    px = img.tobytes("raw", "BGRA")
    rows = [px[y * w * 4:(y + 1) * w * 4] for y in range(h)][::-1]
    alpha = img.getchannel("A").tobytes()
    mrow = ((w + 31) // 32) * 4
    mask = bytearray()
    for y in reversed(range(h)):
        row = bytearray(mrow)
        for x in range(w):
            if alpha[y * w + x] == 0:
                row[x >> 3] |= 0x80 >> (x & 7)
        mask += row
    hdr = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, len(px) + len(mask), 0, 0, 0, 0)
    return hdr + b"".join(rows) + bytes(mask)


def cur_bytes(svg_text, hot):
    entries = []
    for s in SIZES:
        img = render(svg_text, s)
        if s <= 64:
            data = dib(img)
        else:
            b = io.BytesIO(); img.save(b, "PNG", optimize=True); data = b.getvalue()
        hx = max(0, min(s - 1, round(hot[0] * s / VB)))
        hy = max(0, min(s - 1, round(hot[1] * s / VB)))
        entries.append((s, hx, hy, data))
    out = struct.pack("<HHH", 0, 2, len(entries))
    off = 6 + 16 * len(entries)
    for s, hx, hy, data in entries:
        out += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, hx, hy, len(data), off)
        off += len(data)
    return out + b"".join(e[3] for e in entries)


def chunk(cid, data):
    return cid + struct.pack("<I", len(data)) + data + (b"\0" if len(data) % 2 else b"")


def ani_bytes(frames, hot, jiffies=3):
    icons = b"".join(chunk(b"icon", cur_bytes(f, hot)) for f in frames)
    anih = struct.pack("<9I", 36, len(frames), len(frames), 0, 0, 0, 0, jiffies, 1)
    body = b"ACON" + chunk(b"anih", anih) + chunk(b"LIST", b"fram" + icons)
    return b"RIFF" + struct.pack("<I", len(body)) + body


# ------------------------------------------------------------------ instalador
INF = r"""; Comix {theme} - clique com o botao direito > Instalar
[Version]
signature="$CHICAGO$"

[DefaultInstall]
CopyFiles = Scheme.Cur
AddReg    = Scheme.Reg

[DestinationDirs]
Scheme.Cur = 10,"%CUR_DIR%"

[Scheme.Reg]
HKCU,"Control Panel\Cursors\Schemes","%SCHEME_NAME%",0x00020000,"{paths}"

[Scheme.Cur]
{files}

[Strings]
CUR_DIR     = "Cursors\Comix {theme}"
SCHEME_NAME = "Comix {theme}"
{strings}
"""

PS1 = r"""# Instala e APLICA o tema "Comix {theme}" so para o usuario atual (sem admin).
$ErrorActionPreference = 'Stop'
$src  = Split-Path -Parent $MyInvocation.MyCommand.Path
$dest = Join-Path $env:LOCALAPPDATA 'Cursors\Comix {theme}'
New-Item -ItemType Directory -Force $dest | Out-Null
Copy-Item (Join-Path $src '*.cur'), (Join-Path $src '*.ani') $dest -Force
$roles = [ordered]@{{
{roles}
}}
$key = 'HKCU:\Control Panel\Cursors'
$paths = @()
foreach ($r in $roles.GetEnumerator()) {{
    $p = '%LOCALAPPDATA%\Cursors\Comix {theme}\' + $r.Value
    New-ItemProperty -Path $key -Name $r.Key -Value $p -PropertyType ExpandString -Force | Out-Null
    $paths += $p
}}
Set-ItemProperty -Path $key -Name '(default)' -Value 'Comix {theme}'
New-ItemProperty -Path "$key\Schemes" -Name 'Comix {theme}' -Value ($paths -join ',') -PropertyType ExpandString -Force | Out-Null
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SystemParametersInfo(int a,int b,System.IntPtr c,int d);'
[W.U]::SystemParametersInfo(0x57, 0, [IntPtr]::Zero, 3) | Out-Null
Write-Host 'Comix {theme} aplicado. Tamanho: Configuracoes > Acessibilidade > Ponteiro do mouse.'
"""


def build():
    preview = {}
    for theme, t in THEMES.items():
        d = os.path.join(ROOT, f"Comix {theme}")
        os.makedirs(d, exist_ok=True)
        names = []
        for role, base, fn in CURSORS:
            res, hot = fn(t)
            if isinstance(res, list):
                name, data = base + ".ani", ani_bytes(res, hot)
                preview[(theme, role)] = (res[0], hot)
            else:
                name, data = base + ".cur", cur_bytes(res, hot)
                preview[(theme, role)] = (res, hot)
            with open(os.path.join(d, name), "wb") as fh:
                fh.write(data)
            names.append((role, name))
        with open(os.path.join(d, "install.inf"), "w", encoding="utf-8") as fh:
            fh.write(INF.format(
                theme=theme,
                paths=",".join(f"%10%\\%CUR_DIR%\\%{r}%" for r, _ in names),
                files="\n".join(n for _, n in names),
                strings="\n".join(f'{r:<12}= "{n}"' for r, n in names)))
        with open(os.path.join(d, "Instalar.ps1"), "w", encoding="utf-8-sig") as fh:
            fh.write(PS1.format(theme=theme, roles="\n".join(f"    '{r}' = '{n}'" for r, n in names)))
    make_preview(preview)


def make_preview(preview, cell=56, scale=56, mark_hot=False):
    cols = len(CURSORS)
    W, H = cols * cell + 20, 4 * cell + 20
    sheet = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    for row, (theme, bg) in enumerate([("Light", (255, 255, 255)), ("Light", (40, 40, 44)),
                                       ("Dark", (255, 255, 255)), ("Dark", (40, 40, 44))]):
        sheet.paste(Image.new("RGBA", (W, cell), bg + (255,)), (0, 10 + row * cell))
        for i, (role, *_r) in enumerate(CURSORS):
            s, hot = preview[(theme, role)]
            sheet.alpha_composite(render(s, scale), (10 + i * cell, 10 + row * cell))
    sheet.save(os.path.join(ROOT, "preview.png"))
    small = Image.new("RGBA", (cols * 36 + 8, 2 * 36 + 8), (255, 255, 255, 255))
    for row, theme in enumerate(["Light", "Dark"]):
        for i, (role, *_r) in enumerate(CURSORS):
            small.alpha_composite(render(preview[(theme, role)][0], 32), (4 + i * 36 + 2, 4 + row * 36 + 2))
    small.save(os.path.join(ROOT, "preview_32px.png"))


if __name__ == "__main__":
    build()
    print("ok ->", ROOT)
