"""Gera 'Comix Black RGB' a partir do 'Comix Black and Red': o vermelho vira um ciclo arco-iris animado.

Uso: python -I rgb.py "<pasta Comix Black and Red>" "<pasta de saida>" [--fluxo]

--fluxo: em vez do cursor inteiro trocar de cor, a borda mostra 3 cores vizinhas do arco-iris
         em faixas de cima para baixo, e as faixas descem continuamente (tema "Comix Black RGB Fluxo").
"""
import sys, os, struct, colorsys
from PIL import Image, ImageFilter, ImageChops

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
FLUXO = "--fluxo" in sys.argv
SOMBRA_FORMA = "--sombra-forma" in sys.argv   # redesenha a sombra original com o formato do cursor
SOMBRA_MENOR = "--sombra-menor" in sys.argv   # mesma sombra original, so menor e mais perto do cursor
MENOR = dict(escala=0.75, sobe=0.35)           # tamanho da sombra (1 = original); sobe = fracao da projecao original

PROJ_MIN = 5                                   # so diminui sombras que se projetam pelo menos isso (px)

def sombra_menor(im, dy):
    """Separa a sombra original do desenho, encolhe (em volta do centro do desenho) e sobe; mantem a projecao."""
    W, H = im.size; px = im.load()
    M = _core(im); pm = M.load()
    perto = [[any(pm[x + i, y + j] for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2)
                  if 0 <= x + i < W and 0 <= y + j < H) for x in range(W)] for y in range(H)]
    # campo da sombra: alpha do preto fora do desenho; embaixo do desenho e desconhecido -> preenche por difusao
    S = [[0.0 if perto[y][x] else float(px[x, y][3] if max(px[x, y][:3]) < 30 else 0) for x in range(W)] for y in range(H)]
    for _ in range(60):
        for y in range(H):
            for x in range(W):
                if perto[y][x]:
                    v = [S[y + j][x + i] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + i < W and 0 <= y + j < H]
                    S[y][x] = sum(v) / len(v)
    sh = Image.new("L", (W, H)); ps = sh.load()
    for y in range(H):
        for x in range(W): ps[x, y] = min(255, round(S[y][x]))
    ys = [y for y in range(H) for x in range(W) if pm[x, y]]; xs = [x for y in range(H) for x in range(W) if pm[x, y]]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    e = MENOR["escala"]   # saida(x,y) <- entrada(cx + (x-cx)/e, cy + (y+sobe-cy)/e)
    sh = sh.transform((W, H), Image.AFFINE, (1 / e, 0, cx - cx / e, 0, 1 / e, cy - cy / e + MENOR["sobe"] * dy / e), Image.BILINEAR)
    # nao recorta o desenho (o recorte estragava o aro escuro do "No"): perto do desenho fica o pixel original,
    # e de 1 a 6 px de distancia passa suave da sombra original para a nova
    D = _dist(M); psh = sh.load(); out = im.copy(); po = out.load()
    for y in range(H):
        for x in range(W):
            w = min(1.0, max(0.0, (D[y][x] - 1) / 5))
            if w <= 0: continue
            r, g, b, a = px[x, y]
            if max(r, g, b) >= 30 and a > 20: continue          # pixel colorido (brilho/borda): nao e sombra
            po[x, y] = (0, 0, 0, round(a * (1 - w) + psh[x, y] * w))
    return out

def _dist(M):
    """Distancia (chebyshev, px) de cada pixel ate o desenho."""
    W, H = M.size; pm = M.load(); INF = 99
    D = [[0 if pm[x, y] else INF for x in range(W)] for y in range(H)]
    for _ in range(W):
        mudou = False
        for y in range(H):
            for x in range(W):
                if D[y][x]:
                    v = min([D[y + j][x + i] for i in (-1, 0, 1) for j in (-1, 0, 1) if 0 <= x + i < W and 0 <= y + j < H]) + 1
                    if v < D[y][x]: D[y][x] = v; mudou = True
        if not mudou: break
    return D

BLUR_FORMA, REFORCO = 2.3, 1.35                # menos borrao que o original (aparece o formato) e um pouco mais escura

def _core(im):
    px = im.load(); W, H = im.size
    M = Image.new("L", (W, H)); pm = M.load()
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a >= 150 or (a >= 70 and max(r, g, b) >= 120): pm[x, y] = 255
    return M

def _sombra(M, dx, dy, blur, opac):
    W, H = M.size
    m = M.transform((W, H), Image.AFFINE, (1, 0, -dx, 0, 1, -dy), Image.BILINEAR)
    return m.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: round(v * opac))

def mede_sombra(im):
    """Acha deslocamento, borrao e opacidade da sombra original (melhor ajuste do desenho deslocado+borrado)."""
    import itertools
    M = _core(im); pm = M.load(); px = im.load(); W, H = im.size
    perto = lambda x, y: any(pm[x + i, y + j] for i in (-1, 0, 1) for j in (-1, 0, 1) if 0 <= x + i < W and 0 <= y + j < H)
    obs = [(x, y, px[x, y][3]) for y in range(H) for x in range(W) if not perto(x, y)]
    best = None
    for dx, dy, bl in itertools.product((0, 0.5, 1, 1.5, 2), (2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6), (1.5, 2, 2.5, 3, 3.5)):
        p = _sombra(M, dx, dy, bl, 1).load()
        xs = [(p[x, y], a) for x, y, a in obs]
        k = sum(u * v for u, v in xs) / (sum(u * u for u, _ in xs) or 1)
        e = sum((v - k * u) ** 2 for u, v in xs)
        if best is None or e < best[0]: best = (e, dx, dy, bl, k)
    return best[1:]

def _encosta(m):
    """Alpha maximo na moldura do quadro (2 linhas embaixo: fix_bitmaps pode descer o desenho 1 px)."""
    W, H = m.size; p = m.load()
    return max([p[x, y] for x in range(W) for y in (0, H - 2, H - 1)] + [p[x, y] for y in range(H) for x in (0, W - 1)])

def _moldura(W, H, fade=3):
    """Mascara que some suave nos ultimos px do quadro: a sombra esmaece em vez de ser cortada reta.
    Embaixo deixa 1 px a mais (fix_bitmaps pode descer o desenho 1 px)."""
    m = Image.new("L", (W, H)); p = m.load()
    for y in range(H):
        for x in range(W):
            d = min(x + 0.5, W - x - 0.5, y + 0.5, H - y - 1.5)
            p[x, y] = round(255 * max(0.0, min(1.0, d / fade)))
    return m

def shape_shadow(originais, frames):
    """Mesma posicao/projecao da sombra original, mas desenhada a partir do formato do cursor."""
    dx, dy, bl, k = mede_sombra(originais[0])
    W, H = frames[0].size
    masks = [_core(f) for f in frames]
    blur = BLUR_FORMA
    print(f"  {CUR}: sombra original dx={dx} dy={dy} borrao {bl} -> {blur:.1f}")
    out = []
    for f, m in zip(frames, masks):
        sh = ImageChops.multiply(_sombra(m, dx, dy, blur, k * REFORCO), _moldura(W, H))
        o = Image.merge("RGBA", (Image.new("L", (W, H), 0),) * 3 + (sh,))
        o.alpha_composite(f); out.append(o)
    return out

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

# fluxo: 6 cores (vermelho, amarelo, verde, ciano, azul, magenta), 3 visiveis por vez na altura do desenho
CORES, VISIVEIS, MACIEZ = 6, 3, 0.6    # MACIEZ: 0 = faixas secas, 1 = degrade continuo
ALTURA_MIN = 22                        # cursores baixos (ex.: SizeWE) usam no minimo esta altura: evita salto de cor entre linhas

def hue_fluxo(h, s):
    """h = fase do ciclo (0..1), s = altura no desenho (0 = topo, 1 = base) -> matiz."""
    f = h * CORES - s * VISIVEIS + VISIVEIS     # h cresce -> cada cor desce
    i, t = int(f // 1), f % 1
    a = 0.5 - MACIEZ / 2
    t = 0 if t < a else 1 if t > 1 - a else (t - a) / (1 - 2 * a)
    t = t * t * (3 - 2 * t)
    return (i + t) / CORES

def recolor(im, h, faixa=None):
    """faixa = (y0, y1) da altura do desenho; so usado no modo --fluxo."""
    hr, hg, hb = hue_rgb(h)
    px = im.load(); out = im.copy(); po = out.load()
    for y in range(im.height):
        if FLUXO:
            y0, y1 = faixa
            hr, hg, hb = hue_rgb(hue_fluxo(h, min(1, max(0, (y + 0.5 - y0) / max(1, y1 - y0)))))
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

def limpa_sombra(im):
    """Conserta a sombra (2+ px longe do desenho): tira buracos/degraus e a mancha colorida.
    - buraco ou degrau: o pixel nunca fica mais claro que 85% da media borrada dos vizinhos;
    - pico isolado: nao fica mais escuro que 1,6x essa media;
    - a sombra do original tem partes avermelhadas que o recolor pintava de arco-iris: vira preto neutro."""
    W, H = im.size; px = im.load()
    M = _core(im); D = _dist(M)
    longe = [[D[y][x] >= 2 for x in range(W)] for y in range(H)]
    F = [[float(px[x, y][3]) if longe[y][x] else 0.0 for x in range(W)] for y in range(H)]
    for _ in range(40):                                  # embaixo/perto do desenho: preenche por difusao
        for y in range(H):
            for x in range(W):
                if not longe[y][x]:
                    v = [F[y + j][x + i] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + i < W and 0 <= y + j < H]
                    F[y][x] = sum(v) / len(v)
    img = Image.new("L", (W, H)); pi = img.load()
    for y in range(H):
        for x in range(W): pi[x, y] = min(255, round(F[y][x]))
    B = img.filter(ImageFilter.GaussianBlur(1.0)).load()
    out = im.copy(); po = out.load()
    for y in range(H):
        for x in range(W):
            if not longe[y][x]: continue
            a = px[x, y][3]; b = B[x, y]
            a = max(a, round(0.85 * b)); a = min(a, round(1.6 * b + 6))
            po[x, y] = (0, 0, 0, a)
    return out

def build_one(fname):
    global CUR; CUR = fname
    frames, hot, rate = load(os.path.join(SRC, fname))
    originais = frames
    if NO_SHADOW or SOMBRA_FORMA:
        frames = [strip_shadow(f) for f in frames]
    if SOMBRA_FORMA:
        frames = shape_shadow(originais, frames)
    if SOMBRA_MENOR:
        dy = mede_sombra(frames[0])[1]          # projecao original deste cursor
        if dy >= PROJ_MIN:                     # sombra curta (mao, I, setas de mover...) ja e pequena: fica a original
            frames = [sombra_menor(f, dy) for f in frames]
        else:
            print(f"  {fname}: sombra curta (projecao {dy} px), mantida original")
    if not (NO_SHADOW or SOMBRA_FORMA):
        frames = [limpa_sombra(f) for f in frames]
    if rate is None:                      # estatico: 36 quadros x 5 jiffies = 3 s
        step = 5
        seq = [frames[0]] * (CYCLE // step)
    else:                                 # animado: mantem o ritmo original e varia a cor por cima
        period = rate * len(frames)       # duracao de uma volta da animacao original
        total = period * max(1, round(CYCLE / period))   # ciclo de cor = multiplo exato -> loop sem pulo
        step = rate if rate <= 5 else max(d for d in range(1, 6) if total % d == 0)
        n = total // step
        seq = [frames[(i * step // rate) % len(frames)] for i in range(n)]
    ys = [y for f in frames for y in range(f.height) for x in range(f.width) if f.getpixel((x, y))[3] >= 150]
    y0, y1 = min(ys), max(ys) + 1         # altura do desenho (sem a sombra)
    if y1 - y0 < ALTURA_MIN:              # estica a faixa em volta do centro
        c = (y0 + y1) / 2; y0, y1 = c - ALTURA_MIN / 2, c + ALTURA_MIN / 2
    faixa = (y0, y1)
    out = [recolor(f, i / len(seq), faixa) for i, f in enumerate(seq)]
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
T = "Comix Black RGB Fluxo" if FLUXO else "Comix Black RGB"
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
# Se der erro, a janela fica aberta mostrando a mensagem.
$ErrorActionPreference = 'Stop'
try {{
    $src  = Split-Path -Parent $MyInvocation.MyCommand.Path
    $dest = Join-Path $env:LOCALAPPDATA 'Cursors\\{T}'
    $anis = Get-ChildItem -Path $src -Filter '*.ani'
    if (-not $anis) {{ throw "Nenhum .ani encontrado em '$src'. Extraia o zip inteiro antes de executar." }}
    New-Item -ItemType Directory -Force $dest | Out-Null
    $anis | Unblock-File -ErrorAction SilentlyContinue
    Copy-Item $anis.FullName $dest -Force
    $roles = [ordered]@{{
{roles_ps}
    }}
    $key = 'HKCU:\\Control Panel\\Cursors'
    if (-not (Test-Path "$key\\Schemes")) {{ New-Item -Path "$key\\Schemes" -Force | Out-Null }}
    $paths = @()
    foreach ($r in $roles.GetEnumerator()) {{
        $p = '%LOCALAPPDATA%\\Cursors\\{T}\\' + $r.Value
        New-ItemProperty -Path $key -Name $r.Key -Value $p -PropertyType ExpandString -Force | Out-Null
        $paths += $p
    }}
    Set-ItemProperty -Path $key -Name '(default)' -Value '{T}'
    New-ItemProperty -Path "$key\\Schemes" -Name '{T}' -Value ($paths -join ',') -PropertyType ExpandString -Force | Out-Null
    if (-not ('CursorTheme.Native' -as [type])) {{
        Add-Type -Namespace CursorTheme -Name Native -MemberDefinition '[DllImport("user32.dll")] public static extern bool SystemParametersInfo(int a, int b, System.IntPtr c, int d);'
    }}
    [CursorTheme.Native]::SystemParametersInfo(0x57, 0, [IntPtr]::Zero, 3) | Out-Null
    Write-Host '{T} aplicado.' -ForegroundColor Green
}} catch {{
    Write-Host ''
    Write-Host 'ERRO ao instalar:' -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host ('Linha ' + $_.InvocationInfo.ScriptLineNumber + ': ' + $_.InvocationInfo.Line.Trim())
}}
Write-Host ''
Read-Host 'Pressione Enter para fechar'
"""
open(os.path.join(OUT, "Instalar.ps1"), "w", encoding="utf-8-sig").write(ps1)
# atalho que roda o .ps1 sem esbarrar na politica de execucao (arquivo baixado da internet)
open(os.path.join(OUT, "Instalar.bat"), "w", newline="\r\n").write(
    '@echo off\npowershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Instalar.ps1"\n')
print("ok")
