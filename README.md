# Baixar

Aplicação desktop leve e multiplataforma em Python + PySide6 (Qt) para download de mídias de redes sociais.

## Stack planejada

- Interface: Python + PySide6 (Qt6)
- Engine (fase posterior): `yt-dlp`, `ffmpeg`, `ffprobe`, `mutagen`
- Detecção automática de runtime JS (`node`, `deno`, `qjs`, `bun`), suporte opcional a `aria2` (modo turbo) e cookies de navegador.

## Comandos

- Verificar limite de linhas: `rtk bash scripts/check-file-size.sh`
- Executar: `.venv/bin/python -m baixar`
- Testar: `.venv/bin/python -m unittest discover -s tests -v`
