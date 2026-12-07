"""Converte os .ani do tema Windows em um tema Xcursor para Linux.

Uso: python3 ani2xcursor.py <pasta windows> <pasta saida do tema>
Requer Pillow. Tamanhos 32/48/64/96 (Xcursor nao comprime: 128/256 deixariam o tema enorme).
"""
import io, os, struct, sys
from PIL import Image
KEEP = {32, 48, 64, 96}

SRC, OUT = sys.argv[1], sys.argv[2]
NAME = "Comix Black RGB"

# arquivo .ani -> nome principal X11 + aliases (nomes CSS/freedesktop e legados)
MAP = {
    "Arrow.ani":       ("default", ["left_ptr", "arrow", "top_left_arrow", "context-menu", "copy", "alias", "dnd-copy", "dnd-link", "dnd-move", "dnd-none", "x-cursor"]),
    "Help2.ani":       ("help", ["question_arrow", "whats_this", "left_ptr_help", "5c6cd98b3f3ebcb1f9c7f1c204630408", "d9ce0ab605698f320427677b458ad60b"]),
    "AppStarting.ani": ("progress", ["left_ptr_watch", "half-busy", "00000000000000020006000e7e9ffc3f", "08e8e1c95fe2fc01f976f1e063a24ccd", "3ecb610c1bf2410f44200f48c40d3599"]),
    "Wait.ani":        ("wait", ["watch"]),
    "Crosshair.ani":   ("crosshair", ["cross", "tcross", "cell", "cross_reverse", "diamond_cross"]),
    "IBeam.ani":       ("text", ["xterm", "ibeam", "vertical-text"]),
    "NwPen.ani":       ("pencil", ["draft"]),
    "No.ani":          ("not-allowed", ["no-drop", "forbidden", "circle", "crossed_circle", "03b6e0fcb3499374a867c041f52298f0"]),
    "SizeNS.ani":      ("ns-resize", ["row-resize", "n-resize", "s-resize", "sb_v_double_arrow", "v_double_arrow", "size_ver", "top_side", "bottom_side", "split_v", "00008160000006810000408080010102"]),
    "SizeWE.ani":      ("ew-resize", ["col-resize", "e-resize", "w-resize", "sb_h_double_arrow", "h_double_arrow", "size_hor", "left_side", "right_side", "split_h", "028006030e0e7ebffc7f7070c0600140", "14fef782d02440884392942c11205230"]),
    "SizeNWSE.ani":    ("nwse-resize", ["nw-resize", "se-resize", "size_fdiag", "top_left_corner", "bottom_right_corner", "c7088f0f3e6c8088236ef8e1e3e70000"]),
    "SizeNESW.ani":    ("nesw-resize", ["ne-resize", "sw-resize", "size_bdiag", "top_right_corner", "bottom_left_corner", "fcf1c3c7cd4491d801f1e1c78f100000"]),
    "SizeAll.ani":     ("move", ["all-scroll", "fleur", "size_all", "grabbing", "closedhand", "grab", "openhand", "fcf21c00b30f7e3f83fe0dfd12e71cff", "4498f0e0c1937ffe01fd06f973665830", "9081237383d90e509aa00f00170e968f"]),
    "UpArrow.ani":     ("up-arrow", ["center_ptr", "sb_up_arrow"]),
    "Hand.ani":        ("pointer", ["hand", "hand1", "hand2", "pointing_hand", "e29285e634086352946a0e7090d73106", "9d800788f1b08800ae810202380a0822"]),
    "Pin.ani":         ("pin", []),
    "Person.ani":      ("person", []),
}

def chunks(b, pos, end):
    while pos + 8 <= end:
        cid, sz = b[pos:pos + 4], struct.unpack_from("<I", b, pos + 4)[0]
        yield cid, pos + 8, sz
        pos += 8 + sz + (sz & 1)

def parse_cur(d):
    """-> lista de (w, h, hx, hy, pixels ARGB premultiplicado)"""
    out = []
    for i in range(struct.unpack_from("<H", d, 4)[0]):
        w, h, _, _, hx, hy, sz, off = struct.unpack_from("<BBBBHHII", d, 6 + 16 * i)
        w, h = w or 256, h or 256
        img = d[off:off + sz]
        if w not in KEEP: continue
        if img[:8] == b"\x89PNG\r\n\x1a\n":
            im = Image.open(io.BytesIO(img)).convert("RGBA")
        else:
            hs = struct.unpack_from("<I", img, 0)[0]
            im = Image.frombytes("RGBA", (w, h), img[hs:hs + w * h * 4], "raw", "BGRA").transpose(Image.FLIP_TOP_BOTTOM)
        px = []
        raw = im.tobytes()
        for r, g, b_, a in zip(raw[0::4], raw[1::4], raw[2::4], raw[3::4]):
                px.append((a << 24) | ((r * a // 255) << 16) | ((g * a // 255) << 8) | (b_ * a // 255))
        out.append((w, h, hx, hy, px))
    return out

def load_ani(path):
    b = open(path, "rb").read()
    rate, seq, rates, icons = 10, None, None, []
    for cid, p, sz in chunks(b, 12, len(b)):
        if cid == b"anih": rate = struct.unpack_from("<9I", b, p)[7]
        elif cid == b"rate": rates = list(struct.unpack_from(f"<{sz//4}I", b, p))
        elif cid == b"seq ": seq = list(struct.unpack_from(f"<{sz//4}I", b, p))
        elif cid == b"LIST" and b[p:p + 4] == b"fram":
            icons = [parse_cur(b[p2:p2 + s2]) for c2, p2, s2 in chunks(b, p + 4, p + sz) if c2 == b"icon"]
    seq = seq or list(range(len(icons)))
    rates = rates or [rate] * len(seq)
    return [(icons[i], max(1, round(r * 1000 / 60))) for i, r in zip(seq, rates)]

def xcursor(frames):
    imgs = []
    for icon, delay in frames:
        for w, h, hx, hy, px in icon:
            imgs.append((w, struct.pack("<9I", 36, 0xFFFD0002, w, 1, w, h, hx, hy, delay) + struct.pack(f"<{len(px)}I", *px)))
    n = len(imgs)
    out = struct.pack("<4sIII", b"Xcur", 16, 0x10000, n)
    pos = 16 + 12 * n
    for w, data in imgs:
        out += struct.pack("<III", 0xFFFD0002, w, pos); pos += len(data)
    return out + b"".join(d for _, d in imgs)

cdir = os.path.join(OUT, "cursors")
os.makedirs(cdir, exist_ok=True)
for fname, (main, aliases) in MAP.items():
    open(os.path.join(cdir, main), "wb").write(xcursor(load_ani(os.path.join(SRC, fname))))
    for a in aliases:
        p = os.path.join(cdir, a)
        if os.path.lexists(p): os.remove(p)
        os.symlink(main, p)
open(os.path.join(OUT, "index.theme"), "w").write(f"[Icon Theme]\nName={NAME}\nComment=Comix preto com contorno RGB animado\nInherits=default\n")
open(os.path.join(OUT, "cursor.theme"), "w").write(f"[Icon Theme]\nName={NAME}\nInherits={NAME}\n")
print("ok ->", OUT)
