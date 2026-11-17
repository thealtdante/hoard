# Hoard

Aplicação desktop leve, minimalista e multiplataforma (**Linux**, **macOS** e **Windows**) em **Python + PySide6 (Qt6)** para download de vídeos e áudios de redes sociais com `yt-dlp`, `ffmpeg`/`ffprobe`, `mutagen`, detecção automática de runtime JS (`deno`/`node`/`bun`/`qjs`) e Modo Turbo opcional via `aria2`.

## Recursos

- **Janela borderless multiplataforma** com cantos arredondados e 5 temas ao vivo (**Padrão**, **White Mode**, **Dark OLED 3D**, **Âmbar Terminal**, **Nord Slate**).
- **Setup inicial e Health Check** em `Configurações → Dependências` com instalação portável em 1 clique sem exigir `sudo`/admin.
- **Download rápido ou em lote (`.txt`)** com Drag & Drop, seleção de formato (`MP4`, `MKV`, `WEBM`, `MOV`, `MP3`, `M4A`, `OPUS`, `FLAC`, `WAV`) e slider de qualidade adaptativo.
- **Modo Avançado**: Cookies de navegador ou `cookies.txt`, Recorte (Clip) com slider interativo + detecção de duração e corte preciso/rápido, Legendas, Metadados/Capa, SponsorBlock, Playlist e Codec.
- **Bandeja do sistema + Instância única (`--toggle`)**: atalho recomendado `Ctrl + Alt + H` (Linux/Windows) ou `Ctrl + Option + H` (macOS).

## Instalação rápida

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/python scripts/install.py
```

Depois disso, o **Hoard** aparece nativamente no lançador do sistema (KDE KRunner / GNOME / macOS `~/Applications/Hoard.app` / Menu Iniciar do Windows) e no comando `hoard`.

Para remover o registro do sistema:

```bash
.venv/bin/python scripts/uninstall.py
```

## Comandos de desenvolvimento

- Executar: `.venv/bin/python -m baixar`
- Alternar janela (instância única): `.venv/bin/python -m baixar --toggle`
- Testar: `.venv/bin/python -m unittest discover -s tests -v`
- Verificar limite de linhas: `rtk bash scripts/check-file-size.sh`

## Licença

[MIT](LICENSE)
