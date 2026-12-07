#!/bin/sh
# Instala o tema para o usuario atual (~/.local/share/icons). Use --system para /usr/share/icons (sudo).
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/icons"
[ "$1" = "--system" ] && DEST=/usr/share/icons
mkdir -p "$DEST"
cp -a "$DIR/Comix-Black-RGB" "$DEST/"
echo "Instalado em $DEST/Comix-Black-RGB"
if command -v gsettings >/dev/null 2>&1; then
  gsettings set org.gnome.desktop.interface cursor-theme 'Comix-Black-RGB' 2>/dev/null && echo "Aplicado (GNOME)." || true
fi
echo "KDE: Configuracoes > Cores e Temas > Cursores. Outros: defina XCURSOR_THEME=Comix-Black-RGB"
