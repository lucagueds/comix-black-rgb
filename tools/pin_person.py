"""Cria Pin.cur e Person.cur no estilo do Black and Red original (o zip nao traz esses dois).

Base: quadro 1 do Help2.ani original (seta + circulo, com a sombra original). Apaga o "?" dentro do circulo
e desenha o icone (alfinete / pessoa) no mesmo vermelho, copiando o formato do icone dos .ani antigos do repo.

Uso: python3 -I tools/pin_person.py "<pasta Black and Red>" "<pasta com Pin.ani/Person.ani antigos>"
     (grava Pin.cur e Person.cur na pasta do Black and Red; depois rode rgb.py normalmente)
"""
import os, sys
from PIL import Image
SRC, OLD = sys.argv[1], sys.argv[2]
sys.argv = ["rgb.py", SRC, SRC]
_code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rgb.py")).read()
exec(_code.split("NO_SHADOW =")[0])                                        # load()
exec(_code.split("# ------------------------------------------------------------------ escrita")[1].split("def ani(")[0])  # cur()

CX, CY, R = 20.0, 11.0, 5.2     # miolo do circulo do Help2 original
DY_OLD = 2                       # nos .ani antigos o circulo esta 2 px mais baixo

base, hot, _ = load(os.path.join(SRC, "Help2.ani")); base = base[0]; pb = base.load()
ins = [(x, y) for y in range(32) for x in range(32) if (x - CX) ** 2 + (y - CY) ** 2 < R * R]
fill = sorted((pb[p] for p in ins if pb[p][0] < 100), key=lambda c: c[0]); fill = fill[len(fill) // 2]
red = max((pb[p] for p in ins), key=lambda c: c[0])
for n in ("Pin", "Person"):
    old = load(os.path.join(OLD, n + ".ani"))[0][0].load()
    im = base.copy(); pi = im.load()
    for (x, y) in ins:
        r, g, b, a = old[x, y + DY_OLD]
        t = min(1, max(0, (max(r, g, b) - 70) / 170)) if a > 100 else 0
        pi[x, y] = tuple(round(fill[i] + (red[i] - fill[i]) * t) for i in range(3)) + (pb[x, y][3],)
    open(os.path.join(SRC, n + ".cur"), "wb").write(cur(im, hot))
    print(n + ".cur ok")
