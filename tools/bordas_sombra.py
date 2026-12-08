"""Refaz as bordas e a sombra dos .ani do Comix Black RGB (rodar depois de relum.py).

Problemas no desenho original (32 px):
- A sombra preta esta "assada" nos mesmos pixels do contorno: o antialias da borda vira mistura de
  cor + sombra, e em trechos inclinados aparece o preenchimento escuro por fora do contorno
  (falhas/dentes pretos na linha colorida).
- Desenho todo semitransparente (alpha maximo ~200): contorno e corpo deixam o fundo vazar.
- A sombra e grande (~5 px de borrao) e em varios cursores encosta na borda do quadro de 32 px,
  sendo cortada em linha reta.

O que este script faz, quadro a quadro:
1. separa desenho e sombra (sombra = preto puro; borda = cobertura estimada descontando a sombra local);
2. deixa o nucleo do desenho opaco e pinta todo pixel de borda externa com a cor do contorno;
3. gera uma sombra nova, curta e suave, a partir da mascara do desenho, que cabe no quadro.

Uso: python3 tools/bordas_sombra.py windows
"""
import os, struct, sys, colorsys
from PIL import Image, ImageFilter, ImageChops

CORE_A = 150             # alpha a partir do qual o pixel e "dentro do desenho" no original
SOMBRA = dict(dx=1, dy=1, blur=1.2, opac=0.45)
LMIN = 0.20

# ---- cor do contorno (igual a relum.py / rgb.py)
def _lin(v): return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
def _lum(c): return 0.2126 * _lin(c[0]) + 0.7152 * _lin(c[1]) + 0.0722 * _lin(c[2])
def hue_rgb(h):
    c = colorsys.hsv_to_rgb(h % 1.0, 1.0, 1.0)
    if _lum(c) >= LMIN: return c
    lo, hi = 0.0, 1.0
    for _ in range(30):
        t = (lo + hi) / 2
        if _lum(tuple(x + (1 - x) * t for x in c)) < LMIN: lo = t
        else: hi = t
    return tuple(x + (1 - x) * hi for x in c)

# ---- leitura/escrita
def chunks(b, pos, end):
    while pos + 8 <= end:
        cid, sz = b[pos:pos + 4], struct.unpack_from("<I", b, pos + 4)[0]
        yield cid, pos + 8, sz
        pos += 8 + sz + (sz & 1)

def chunk(cid, data):
    return cid + struct.pack("<I", len(data)) + data + (b"\0" if len(data) % 2 else b"")

def read_cur(d):
    w, h, _, _, hx, hy, sz, off = struct.unpack_from("<BBBBHHII", d, 6)
    img = d[off:off + sz]; hs = struct.unpack_from("<I", img, 0)[0]
    im = Image.frombytes("RGBA", (w, h), img[hs:hs + w * h * 4], "raw", "BGRA").transpose(Image.FLIP_TOP_BOTTOM)
    return im, (hx, hy)

def write_cur(im, hot):
    w, h = im.size; px = im.tobytes("raw", "BGRA")
    rows = [px[y * w * 4:(y + 1) * w * 4] for y in range(h)][::-1]
    al = im.getchannel("A").tobytes(); mrow = ((w + 31) // 32) * 4; mask = bytearray()
    for y in reversed(range(h)):
        row = bytearray(mrow)
        for x in range(w):
            if al[y * w + x] == 0: row[x >> 3] |= 0x80 >> (x & 7)
        mask += row
    dib = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, len(px) + len(mask), 0, 0, 0, 0) + b"".join(rows) + bytes(mask)
    return struct.pack("<HHH", 0, 2, 1) + struct.pack("<BBBBHHII", w % 256, h % 256, 0, 0, hot[0], hot[1], len(dib), 22) + dib

# ---- processamento
def fix_frame(im, h):
    W, H = im.size; px = im.load()
    alpha = [[px[x, y][3] for x in range(W)] for y in range(H)]
    core = [[alpha[y][x] >= CORE_A for x in range(W)] for y in range(H)]   # corpo + contorno (inclui preto puro)
    ref = sorted(alpha[y][x] for y in range(H) for x in range(W) if core[y][x])
    acore = ref[len(ref) // 2] if ref else 200
    oc = tuple(round(255 * v) for v in hue_rgb(h))   # cor do contorno deste quadro (mesma de rgb.py)
    def classify(q, src):
        """Pixel fora do nucleo, vizinho de src (ja aceito). -> (cobertura, cor) ou None.
        Antialias de verdade cai rapido para fora (o vizinho seguinte quase some); sombra cai devagar."""
        x, y = q; r, g, b, a = px[x, y]
        nx, ny = 2 * x - src[0], 2 * y - src[1]                 # proximo pixel na mesma direcao, para fora
        a_out = alpha[ny][nx] if 0 <= nx < W and 0 <= ny < H else 0
        mx = max(r, g, b)
        c_line = mx * a / (255.0 * acore)                        # cobertura de contorno (cor viva)
        c_geo = (a - a_out) / max(1.0, acore - a_out) if a_out < 0.5 * a else 0.0
        if max(c_line, c_geo) < 0.10: return None
        if c_geo >= c_line: return c_geo, (r, g, b)              # borda do proprio desenho (ex.: aro do "No")
        return c_line, oc                                        # contorno misturado com sombra -> cor do contorno
    acc = {(x, y) for y in range(H) for x in range(W) if core[y][x]}
    edge = {}
    for it in range(16):   # anel de antialias (2 px); depois so segue tracos finos e fortes (haste do I)
        front = {}
        for (x, y) in list(acc):
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    q = (x + i, y + j)
                    if 0 <= q[0] < W and 0 <= q[1] < H and q not in acc:
                        v = classify(q, (x, y))
                        if v and it >= 2 and (alpha[q[1]][q[0]] < 60 or v[0] < 0.15): v = None
                        if v and (q not in front or v[0] > front[q][0]): front[q] = v
        if not front: break
        edge.update(front); acc |= set(front)
    draw = Image.new("RGBA", (W, H)); pd = draw.load()
    for y in range(H):
        for x in range(W):
            if core[y][x]: pd[x, y] = px[x, y][:3] + (255,)
    for (x, y), (c, col) in edge.items():
        pd[x, y] = tuple(col) + (min(255, round(255 * c)),)
    A = draw.getchannel("A")
    # sombra nova a partir da mascara do desenho
    S = SOMBRA
    sh = A.point(lambda v: round(v * S["opac"])).filter(ImageFilter.GaussianBlur(S["blur"]))
    sh = ImageChops.offset(sh, S["dx"], S["dy"])
    sh.paste(0, (0, 0, W, S["dy"])); sh.paste(0, (0, 0, S["dx"], H))   # o offset nao pode dar a volta
    out = Image.merge("RGBA", (Image.new("L", (W, H), 0),) * 3 + (sh,))
    out.alpha_composite(draw)
    return out

if __name__ == "__main__":
    D = sys.argv[1]
    for name in sorted(f for f in os.listdir(D) if f.endswith(".ani")):
        p = os.path.join(D, name); b = open(p, "rb").read(); out = b""
        for cid, pos, sz in chunks(b, 12, len(b)):
            data = b[pos:pos + sz]
            if cid == b"LIST" and data[:4] == b"fram":
                icons = [read_cur(b[p2:p2 + s2]) for c2, p2, s2 in chunks(b, pos + 4, pos + sz) if c2 == b"icon"]
                n = len(icons)
                data = b"fram" + b"".join(chunk(b"icon", write_cur(fix_frame(im, i / n), hot))
                                          for i, (im, hot) in enumerate(icons))
            out += chunk(cid, data)
        open(p, "wb").write(b"RIFF" + struct.pack("<I", len(out) + 4) + b"ACON" + out)
        print(name, "ok")
