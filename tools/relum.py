"""Corrige o 'apagao' do azul no ciclo RGB, recolorindo os .ani ja gerados (nao precisa da pasta original).

Cada pixel colorido foi gerado como  base + k * cor(h)  (ver recolor() em rgb.py). Como cor(h) no HSV puro
sempre tem um canal = 0 e outro = 1, da pra recuperar base e k de cada quadro e trocar a cor pela nova.

Uso: python3 tools/relum.py windows
"""
import os, struct, sys, colorsys
from PIL import Image

# ---- leitura/escrita (copiado de fix_bitmaps.py)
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


LMIN = 0.20   # luminancia minima do contorno (~ a do vermelho puro, 0.213)

def _lin(v): return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
def lum(c): return 0.2126 * _lin(c[0]) + 0.7152 * _lin(c[1]) + 0.0722 * _lin(c[2])

def old_rgb(h): return colorsys.hsv_to_rgb(h % 1.0, 1.0, 1.0)

def new_rgb(h):
    """Mesmo arco-iris, mas clareia (mistura com branco) onde a cor fica escura demais: azul/violeta."""
    c = old_rgb(h)
    if lum(c) >= LMIN: return c
    lo, hi = 0.0, 1.0
    for _ in range(30):
        t = (lo + hi) / 2
        if lum(tuple(x + (1 - x) * t for x in c)) < LMIN: lo = t
        else: hi = t
    return tuple(x + (1 - x) * hi for x in c)

def recolor_frame(im, h):
    old, new = old_rgb(h), new_rgb(h)
    z = min(range(3), key=lambda j: old[j]); o = max(range(3), key=lambda j: old[j])  # canal 0 e canal 1
    px = im.load(); out = im.copy(); po = out.load()
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            if not p[3]: continue
            base, k = p[z], p[o] - p[z]
            if k <= 0: continue
            po[x, y] = tuple(min(255, round(base + k * new[j])) for j in range(3)) + (p[3],)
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
                data = b"fram" + b"".join(chunk(b"icon", write_cur(recolor_frame(im, i / n), hot))
                                          for i, (im, hot) in enumerate(icons))
            out += chunk(cid, data)
        open(p, "wb").write(b"RIFF" + struct.pack("<I", len(out) + 4) + b"ACON" + out)
        print(name, "ok")
