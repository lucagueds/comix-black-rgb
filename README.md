# Comix Black RGB

Tema de cursores preto com contorno RGB (arco-íris animado, ciclo de ~3 s). 17 cursores. Arte em pixel de 32 px (a do Black and Red original).

![preview](preview.gif)

## Windows (`windows/`)
- **Rápido (sem admin):** clique com o botão direito em `Instalar.ps1` → *Executar com PowerShell*. Instala em `%LOCALAPPDATA%\Cursors` e aplica.
- **Clássico:** botão direito em `install.inf` → *Instalar*, depois escolha "Comix Black RGB" em Painel de Controle → Mouse → Ponteiros.

## Linux (`linux/`)
```sh
cd linux && ./install.sh          # usuário atual
sudo ./install.sh --system        # todos os usuários
```
Formato Xcursor animado, com aliases para os nomes X11/CSS (GNOME, KDE, XFCE, Wayland/X11).


## Regenerar
```sh
python3 -m venv .venv && .venv/bin/pip install pillow
.venv/bin/python -I tools/pin_person.py "<pasta Comix Black and Red>" "<pasta com Pin.ani/Person.ani do commit 0b30efd>"   # cria Pin.cur/Person.cur
.venv/bin/python tools/rgb.py "<pasta Comix Black and Red>" windows   # recolore (mantem a sombra original)
.venv/bin/python tools/fix_bitmaps.py windows                          # hotspots e margens
.venv/bin/python tools/ani2xcursor.py windows linux/Comix-Black-RGB    # tema Linux
```

## Créditos e licença
- Original **ComixCursors** — Jens Luetkens (GPL).
- **ComixCursors Black and Red** — Zack_Leonhart, http://www.rw-designer.com/cursor-set/comixcursors-black-and-red (CC BY-NC).
- Versão RGB gerada com `tools/rgb.py`; ajustes de hotspot/margem em `tools/fix_bitmaps.py`; bordas e sombra refeitas em `tools/bordas_sombra.py`.
- `tools/relum.py` só corrige a cor (azul) de `.ani` antigos, sem refazer nada.

Uso **não comercial**, com atribuição (ver `windows/readme.txt`).
