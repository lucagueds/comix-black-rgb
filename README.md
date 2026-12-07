# Comix Black RGB

Tema de cursores preto com contorno RGB (arco-íris animado, ciclo de ~3 s). 17 cursores, desenhados em vetor e exportados em vários tamanhos (Windows: 32–256 px; Linux: 32–96 px), nítidos em qualquer escala/DPI.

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
python3 -m venv .venv && .venv/bin/pip install resvg_py pillow
.venv/bin/python tools/build_rgb.py                                  # windows/*.ani + preview
.venv/bin/python tools/ani2xcursor.py windows linux/Comix-Black-RGB  # tema Linux
```

## Créditos e licença
- Original **ComixCursors** — Jens Luetkens (GPL).
- **ComixCursors Black and Red** — Zack_Leonhart, http://www.rw-designer.com/cursor-set/comixcursors-black-and-red (CC BY-NC).
- Formas vetoriais redesenhadas no estilo Comix (`tools/comix_shapes.py`); versão RGB em `tools/build_rgb.py`.
- `tools/rgb.py`: script antigo (recolore os bitmaps 32 px do Black and Red), mantido como referência.

Uso **não comercial**, com atribuição (ver `windows/readme.txt`).
