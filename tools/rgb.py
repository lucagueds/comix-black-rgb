"""Gera 'Comix Black RGB' a partir do 'Comix Black and Red': o vermelho vira um ciclo arco-iris animado.

Uso: python -I rgb.py "<pasta Comix Black and Red>" "<pasta de saida>"
"""
import sys, os, struct, colorsys
from PIL import Image

SRC, OUT = sys.argv[1], sys.argv[2]
CYCLE = 360  # duracao do ciclo de cor em jiffies (1/60 s) = 6 s

# ------------------------------------------------------------------ leitura
def parse_cur(b):
    n = struct.unpack_from("<HHH", b, 0)[2]
    w, h, _, _, hx, hy, sz, off = struct.unpack_from("<BBBBHHII", b, 6)
    d = b[off:off + sz]; hs = struct.unpack_from("<I", d, 0)[0]
    w, h = w or 256, h or 256
    im = Image.frombytes("RGBA", (w, h), d[hs:hs + w * h * 4], "raw", "BGRA").transpose(Image.FLIP_TOP_BOTTOM)
    return im, (hx, hy)

def chunks(b, pos, end):
    while pos + 8 <= end:
        cid = b[pos:pos + 4]; sz = struct.unpack_from("<I", b, pos + 4)[0]
        yield cid, pos + 8, sz
        pos += 8 + sz + (sz & 1)

def load(path):
    """-> (frames[list of Image], hotspot, rate_jiffies)"""
    b = open(path, "rb").read()
    if not path.lower().endswith(".ani"):
        im, hot = parse_cur(b); return [im], hot, None
    frames, rate = [], 10
    for cid, p, sz in chunks(b, 12, len(b)):
        if cid == b"anih": rate = struct.unpack_from("<9I", b, p)[7]
        if cid == b"LIST" and b[p:p + 4] == b"fram":
            for c2, p2, s2 in chunks(b, p + 4, p + sz):
                if c2 == b"icon": frames.append(parse_cur(b[p2:p2 + s2]))
    return [f[0] for f in frames], frames[0][1], rate

NO_SHADOW = "--sem-sombra" in sys.argv

def strip_shadow(im):
    """Remove a sombra: pixels pretos puros e semitransparentes fora do desenho."""
    out = im.copy(); po = out.load(); W, H = im.size
    # nucleo do desenho = preenchimento opaco ou contorno vermelho/claro
    core = {(x, y) for y in range(H) for x in range(W)
            for r, g, b, a in [po[x, y]] if a >= 150 or (a >= 70 and max(r, g, b) >= 120)}
    keep = {(x + i, y + j) for (x, y) in core for i in (-1, 0, 1) for j in (-1, 0, 1)}  # +1 px de antialias
    FLOOR = 10   # menor tom do preenchimento: evita pontos preto-puro (sombra projetada interna)
    for y in range(H):
        for x in range(W):
            r, g, b, a = po[x, y]
            if not a: continue
            if (x, y) in core:
                if r < FLOOR and g < FLOOR and b < FLOOR:
                    po[x, y] = (FLOOR, 0, 0, a)
                continue
            mx = max(r, g, b)
            if (x, y) not in keep or mx < 8:
                po[x, y] = (0, 0, 0, 0); continue
            # pixel de borda = contorno (cor) + sombra (preto). A sombra so escurece e soma opacidade;
            # a parte do contorno e a cor pre-multiplicada. Separa as duas e descarta a sombra.
            k = mx / 255.0
            na = round(a * k)
            po[x, y] = (0, 0, 0, 0) if na < 3 else (round(r / k), round(g / k), round(b / k), na)
    return out

# ------------------------------------------------------------------ recolor
LMIN = 0.20  # luminancia minima do contorno: sem isso o azul puro (0.07) quase some no fundo escuro

def _lin(v): return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
def _lum(c): return 0.2126 * _lin(c[0]) + 0.7152 * _lin(c[1]) + 0.0722 * _lin(c[2])

def hue_rgb(h):
    c = colorsys.hsv_to_rgb(h % 1.0, 1.0, 1.0)
    if _lum(c) >= LMIN: return c
    lo, hi = 0.0, 1.0                     # clareia (mistura com branco) so o trecho azul/violeta
    for _ in range(30):
        t = (lo + hi) / 2
        if _lum(tuple(x + (1 - x) * t for x in c)) < LMIN: lo = t
        else: hi = t
    return tuple(x + (1 - x) * hi for x in c)

def recolor(im, h):
    hr, hg, hb = hue_rgb(h)
    px = im.load(); out = im.copy(); po = out.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0: continue
            m = min(r, g, b)               # componente neutra (branco/cinza) fica igual
            e = r - m                      # "quanto de vermelho" o pixel tem
            if e <= 0: continue
            w = min(1.0, max(0.0, (r - 95) / 110.0))   # 0 = preenchimento escuro, 1 = contorno
            w = w * w * (3 - 2 * w)
            # contorno: cor do arco-iris; preenchimento: preto levemente tingido pela cor atual
            cr = e * (w * hr + (1 - w) * (0.30 * hr + 0.42))
            cg = e * (w * hg + (1 - w) * (0.30 * hg + 0.42))
            cb = e * (w * hb + (1 - w) * (0.30 * hb + 0.42))
            po[x, y] = (min(255, round(m + cr)), min(255, round(m + cg)), min(255, round(m + cb)), a)
    return out

# ------------------------------------------------------------------ escrita
def dib(img):
    w, h = img.size; px = img.tobytes("raw", "BGRA")
    rows = [px[y * w * 4:(y + 1) * w * 4] for y in range(h)][::-1]
    al = img.getchannel("A").tobytes(); mrow = ((w + 31) // 32) * 4; mask = bytearray()
    for y in reversed(range(h)):
        row = bytearray(mrow)
        for x in range(w):
            if al[y * w + x] == 0: row[x >> 3] |= 0x80 >> (x & 7)
        mask += row
    return struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, len(px) + len(mask), 0, 0, 0, 0) + b"".join(rows) + bytes(mask)

def cur(img, hot):
    d = dib(img)
    return struct.pack("<HHH", 0, 2, 1) + struct.pack("<BBBBHHII", img.width % 256, img.height % 256, 0, 0, hot[0], hot[1], len(d), 22) + d

def chunk(cid, data):
    return cid + struct.pack("<I", len(data)) + data + (b"\0" if len(data) % 2 else b"")

def ani(frames, hot, rate):
    icons = b"".join(chunk(b"icon", cur(f, hot)) for f in frames)
    anih = struct.pack("<9I", 36, len(frames), len(frames), 0, 0, 0, 0, rate, 1)
    body = b"ACON" + chunk(b"anih", anih) + chunk(b"LIST", b"fram" + icons)
    return b"RIFF" + struct.pack("<I", len(body)) + body

# ------------------------------------------------------------------ montagem
ROLES = [("Arrow", "Arrow.cur"), ("Help", "Help2.ani"), ("AppStarting", "AppStarting.ani"), ("Wait", "Wait.ani"),
         ("Crosshair", "Crosshair.cur"), ("IBeam", "IBeam.cur"), ("NWPen", "NwPen.cur"), ("No", "No.cur"),
         ("SizeNS", "SizeNS.cur"), ("SizeWE", "SizeWE.cur"), ("SizeNWSE", "SizeNWSE.cur"), ("SizeNESW", "SizeNESW.cur"),
         ("SizeAll", "SizeAll.cur"), ("UpArrow", "UpArrow.cur"), ("Hand", "Hand.cur"), ("Pin", "Pin.cur"), ("Person", "Person.cur")]

def build_one(fname):
    frames, hot, rate = load(os.path.join(SRC, fname))
    if NO_SHADOW:
        frames = [strip_shadow(f) for f in frames]
    if rate is None:                      # estatico: 36 quadros x 5 jiffies = 3 s
        step = 5
        seq = [frames[0]] * (CYCLE // step)
    else:                                 # animado: mantem o ritmo original e varia a cor por cima
        period = rate * len(frames)       # duracao de uma volta da animacao original
        total = period * max(1, round(CYCLE / period))   # ciclo de cor = multiplo exato -> loop sem pulo
        step = rate if rate <= 5 else max(d for d in range(1, 6) if total % d == 0)
        n = total // step
        seq = [frames[(i * step // rate) % len(frames)] for i in range(n)]
    out = [recolor(f, i / len(seq)) for i, f in enumerate(seq)]
    return out, hot, step

os.makedirs(OUT, exist_ok=True)
names, preview = [], {}
for role, fname in ROLES:
    name = os.path.splitext(fname)[0] + ".ani"
    if not os.path.exists(os.path.join(SRC, fname)):     # o zip do Black and Red nao traz Pin/Person
        if not os.path.exists(os.path.join(OUT, name)):
            print(f"{role:12} {fname} nao existe na origem, pulando"); continue
        out, hot, step = load(os.path.join(OUT, name))   # mantem o .ani que ja esta na pasta de saida
        names.append((role, name)); preview[role] = (out, step)
        print(f"{role:12} {name:18} mantido (sem original)"); continue
    out, hot, step = build_one(fname)
    open(os.path.join(OUT, name), "wb").write(ani(out, hot, step))
    names.append((role, name)); preview[role] = (out, step)
    print(f"{role:12} {name:18} {len(out)} quadros x {step} jiffies")

# ------------------------------------------------------------------ preview GIF animado
N = CYCLE // 5; S = 3; cell = 32 * S + 8
gif = []
for k in range(N):
    fr = Image.new("RGBA", (len(names) * cell, 2 * cell), (255, 255, 255, 255))
    fr.paste(Image.new("RGBA", (len(names) * cell, cell), (36, 36, 40, 255)), (0, cell))
    for i, (role, _) in enumerate(names):
        frames, step = preview[role]
        im = frames[int(k * 5 / step) % len(frames)].resize((32 * S, 32 * S), Image.NEAREST)
        for row in (0, 1): fr.alpha_composite(im, (i * cell + 4, row * cell + 4))
    gif.append(fr.convert("RGB"))
gif[0].save(os.path.join(OUT, "preview.gif"), save_all=True, append_images=gif[1:], duration=83, loop=0)
gif[0].save(os.path.join(OUT, "preview.png"))

# ------------------------------------------------------------------ instaladores
T = "Comix Black RGB"
paths = ",".join(f"%10%\\%CUR_DIR%\\%{r}%" for r, _ in names)
inf = f"""; {T} - clique com o botao direito > Instalar
; Baseado em ComixCursors (Jens Luetkens, GPL) / Black and Red (Zack_Leonhart, CC BY-NC)
[Version]
signature="$CHICAGO$"

[DefaultInstall]
CopyFiles = Scheme.Cur
AddReg    = Scheme.Reg

[DestinationDirs]
Scheme.Cur = 10,"%CUR_DIR%"

[Scheme.Reg]
HKCU,"Control Panel\\Cursors\\Schemes","%SCHEME_NAME%",0x00020000,"{paths}"

[Scheme.Cur]
""" + "\n".join(n for _, n in names) + f"""

[Strings]
CUR_DIR     = "Cursors\\{T}"
SCHEME_NAME = "{T}"
""" + "\n".join(f'{r:<12}= "{n}"' for r, n in names) + "\n"
open(os.path.join(OUT, "install.inf"), "w", encoding="utf-8").write(inf)

roles_ps = "\n".join(f"    '{r}' = '{n}'" for r, n in names)
ps1 = f"""# Instala e APLICA o tema "{T}" so para o usuario atual (sem admin).
$ErrorActionPreference = 'Stop'
$src  = Split-Path -Parent $MyInvocation.MyCommand.Path
$dest = Join-Path $env:LOCALAPPDATA 'Cursors\\{T}'
New-Item -ItemType Directory -Force $dest | Out-Null
Copy-Item (Join-Path $src '*.ani') $dest -Force
$roles = [ordered]@{{
{roles_ps}
}}
$key = 'HKCU:\\Control Panel\\Cursors'
$paths = @()
foreach ($r in $roles.GetEnumerator()) {{
    $p = '%LOCALAPPDATA%\\Cursors\\{T}\\' + $r.Value
    New-ItemProperty -Path $key -Name $r.Key -Value $p -PropertyType ExpandString -Force | Out-Null
    $paths += $p
}}
Set-ItemProperty -Path $key -Name '(default)' -Value '{T}'
New-ItemProperty -Path "$key\\Schemes" -Name '{T}' -Value ($paths -join ',') -PropertyType ExpandString -Force | Out-Null
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SystemParametersInfo(int a,int b,System.IntPtr c,int d);'
[W.U]::SystemParametersInfo(0x57, 0, [IntPtr]::Zero, 3) | Out-Null
Write-Host '{T} aplicado.'
"""
open(os.path.join(OUT, "Instalar.ps1"), "w", encoding="utf-8-sig").write(ps1)
print("ok")
