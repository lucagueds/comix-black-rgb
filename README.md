# Comix Black RGB

Tema de cursores preto com contorno RGB (arco-íris animado, ciclo de ~3 s). 17 cursores.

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
Para regenerar a partir dos `.ani`: `python3 tools/ani2xcursor.py windows linux/Comix-Black-RGB`.

## Créditos e licença
- Original **ComixCursors** — Jens Luetkens (GPL).
- **ComixCursors Black and Red** — Zack_Leonhart, http://www.rw-designer.com/cursor-set/comixcursors-black-and-red (CC BY-NC).
- Variante RGB gerada com `tools/rgb.py`.

Uso **não comercial**, com atribuição (ver `windows/readme.txt`).
