# Comix Black RGB

Tema de cursores preto com contorno RGB (arco-íris animado, ciclo de ~6 s). 17 cursores. Arte em pixel de 32 px (a do Black and Red original).

![preview](preview.gif)

## Os 17 cursores

| # | Função no Windows | Arquivo | Nome no Linux | Animação |
|---|---|---|---|---|
| 1 | Seleção normal | `Arrow.ani` | `default` | só cor |
| 2 | Seleção de ajuda | `Help2.ani` | `help` | desenho + cor |
| 3 | Trabalhando em segundo plano | `AppStarting.ani` | `progress` | desenho + cor |
| 4 | Ocupado | `Wait.ani` | `wait` | desenho + cor |
| 5 | Seleção de precisão | `Crosshair.ani` | `crosshair` | só cor |
| 6 | Seleção de texto | `IBeam.ani` | `text` | só cor |
| 7 | Manuscrito | `NwPen.ani` | `pencil` | só cor |
| 8 | Não disponível | `No.ani` | `not-allowed` | só cor |
| 9 | Redimensionamento vertical | `SizeNS.ani` | `ns-resize` | só cor |
| 10 | Redimensionamento horizontal | `SizeWE.ani` | `ew-resize` | só cor |
| 11 | Redimensionamento diagonal 1 | `SizeNWSE.ani` | `nwse-resize` | só cor |
| 12 | Redimensionamento diagonal 2 | `SizeNESW.ani` | `nesw-resize` | só cor |
| 13 | Mover | `SizeAll.ani` | `move` | só cor |
| 14 | Seleção alternativa | `UpArrow.ani` | `up-arrow` | só cor |
| 15 | Seleção de link | `Hand.ani` | `pointer` | só cor |
| 16 | Seleção de local | `Pin.ani` | `pin` | só cor |
| 17 | Seleção de pessoa | `Person.ani` | `person` | só cor |

Pin e Person não existem no Black and Red original: são montados a partir do Help2 (`tools/pin_person.py`).
No Linux cada cursor também responde pelos nomes antigos/CSS equivalentes (lista em `tools/ani2xcursor.py`).

## Windows (`windows/`)
- **Rápido (sem admin):** dê dois cliques em `Instalar.bat` (ou botão direito em `Instalar.ps1` → *Executar com PowerShell*). Instala em `%LOCALAPPDATA%\Cursors` e aplica; se der erro, a janela fica aberta mostrando a mensagem.
- **Clássico:** botão direito em `install.inf` → *Instalar*, depois escolha "Comix Black RGB" em Painel de Controle → Mouse → Ponteiros.

## Variante Fluxo — só Windows (`windows-fluxo/`)
Mesmo desenho, mesmos 17 cursores, mas a borda não troca de cor inteira: mostra **3 cores do arco-íris por vez**, em faixas de cima para baixo, que **descem** continuamente (volta completa em ~6 s).

![preview fluxo](windows-fluxo/preview.gif)

Instala igual ao Windows normal (`Instalar.bat` ou `install.inf`); o esquema aparece como "Comix Black RGB Fluxo".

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
.venv/bin/python -I tools/rgb.py "<pasta Comix Black and Red>" windows --sombra-menor   # recolore (sombra original, um pouco menor e mais perto)
.venv/bin/python tools/fix_bitmaps.py windows                          # hotspots e margens
.venv/bin/python tools/ani2xcursor.py windows linux/Comix-Black-RGB    # tema Linux
.venv/bin/python -I tools/rgb.py "<pasta Comix Black and Red>" windows-fluxo --fluxo --sombra-menor && .venv/bin/python tools/fix_bitmaps.py windows-fluxo   # variante Fluxo
```

## Créditos e licença
- Original **ComixCursors** — Jens Luetkens (GPL).
- **ComixCursors Black and Red** — Zack_Leonhart, http://www.rw-designer.com/cursor-set/comixcursors-black-and-red (CC BY-NC).
- Versão RGB gerada com `tools/rgb.py` a partir do Black and Red, mantendo desenho e sombra originais; Pin/Person em `tools/pin_person.py`; ajustes de hotspot/margem em `tools/fix_bitmaps.py`.
- `tools/bordas_sombra.py` e `tools/relum.py` são de versões antigas e não fazem parte do processo atual.

Uso **não comercial**, com atribuição (ver `windows/readme.txt`).
