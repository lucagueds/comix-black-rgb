"""Ajustes finos nos .ani do Comix Black RGB, sem mexer no desenho.

- Help2: hotspot (4,0) -> (4,1), a ponta real da seta (antes caia 1 px acima, num pixel quase transparente).
- UpArrow: hotspot (23,2) -> (22,2), a ponta real (antes 1 px a direita, alpha 13).
- Help2, IBeam, SizeNS, SizeAll: o brilho encostava na borda de cima; desce o desenho 1 px
  (o hotspot desce junto, entao o clique continua no mesmo ponto do desenho).

- Todos: remove manchas soltas quase invisiveis (ex.: borrao no quadro 2 do Help2 original).

Uso: python3 tools/fix_bitmaps.py windows
"""
import os, struct, sys
from PIL import Image

D = sys.argv[1]
FIX = {  # arquivo: (novo hotspot no desenho original, deslocamento vertical)
    "Help2.ani": ((4, 1), 1),
    "UpArrow.ani": ((22, 2), 0),
    "Pin.ani": ((4, 1), 1),      # mesma base do Help2
    "Person.ani": ((4, 1), 1),
    "IBeam.ani": (None, 1),
    "SizeNS.ani": (None, 1),
    "SizeAll.ani": (None, 1),
}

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

def despeckle(im):
    """Apaga grupos de pixels desconectados do desenho cuja opacidade maxima e < 16."""
    a = im.getchannel("A").load(); W, H = im.size; seen = set(); out = im.copy(); po = out.load()
    for y0 in range(H):
        for x0 in range(W):
            if not a[x0, y0] or (x0, y0) in seen: continue
            comp, st = [], [(x0, y0)]; seen.add((x0, y0))
            while st:
                x, y = st.pop(); comp.append((x, y))
                for i in (-1, 0, 1):
                    for j in (-1, 0, 1):
                        q = (x + i, y + j)
                        if 0 <= q[0] < W and 0 <= q[1] < H and q not in seen and a[q]:
                            seen.add(q); st.append(q)
            if max(a[p] for p in comp) < 16:
                for p in comp: po[p] = (0, 0, 0, 0)
    return out

for name in sorted(f for f in os.listdir(D) if f.endswith(".ani")):
    newhot, dy = FIX.get(name, (None, 0))
    p = os.path.join(D, name); b = open(p, "rb").read()
    if dy:   # com a sombra original inteira, descer pode cortar a sombra no rodape: entao nao desce
        for cid, pos, sz in chunks(b, 12, len(b)):
            if cid == b"LIST" and b[pos:pos + 4] == b"fram":
                for c2, p2, s2 in chunks(b, pos + 4, pos + sz):
                    im = read_cur(b[p2:p2 + s2])[0]
                    if im.getchannel("A").crop((0, im.height - dy, im.width, im.height)).getextrema()[1] > 2:
                        print(name, "nao desce: cortaria a sombra"); dy = 0; break
    out = b""
    for cid, pos, sz in chunks(b, 12, len(b)):
        data = b[pos:pos + sz]
        if cid == b"LIST" and data[:4] == b"fram":
            icons = b""
            for c2, p2, s2 in chunks(b, pos + 4, pos + sz):
                im, hot = read_cur(b[p2:p2 + s2]); im = despeckle(im)
                if dy:
                    cut = im.getchannel("A").crop((0, im.height - dy, im.width, im.height)).getextrema()[1]
                    assert cut <= 2, name   # so perde sombra invisivel (alpha <= 2)
                    im = im.transform(im.size, Image.AFFINE, (1, 0, 0, 0, 1, -dy))
                hx, hy = newhot or hot
                icons += chunk(b"icon", write_cur(im, (hx, hy + dy)))
            data = b"fram" + icons
        out += chunk(cid, data)
    open(p, "wb").write(b"RIFF" + struct.pack("<I", len(out) + 4) + b"ACON" + out)
    print(name, "ok")
