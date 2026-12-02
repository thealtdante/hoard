# Hoard

[![Release](https://img.shields.io/github/v/release/thealtdante/hoard?style=flat-square)](https://github.com/thealtdante/hoard/releases)
[![CI & Release](https://img.shields.io/github/actions/workflow/status/thealtdante/hoard/ci-release.yml?style=flat-square&label=CI)](https://github.com/thealtdante/hoard/actions/workflows/ci-release.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg?style=flat-square)](https://www.python.org/)

Aplicação desktop leve e multiplataforma (**Linux**, **Windows** e **macOS**) em Python + PySide6 para download de vídeos e áudios de redes sociais e plataformas web.

## Download

Baixe a versão pronta para o seu sistema na página de [**Releases**](https://github.com/thealtdante/hoard/releases/latest):

- **Linux:** `.AppImage`, `.deb` ou binário portátil (`Hoard-linux-x86_64`)
- **Windows:** instalador (`Hoard-windows-x86_64-setup.exe`) ou portátil (`Hoard-windows-x86_64.exe`)
- **macOS:** imagem de disco (`Hoard-macos.dmg`) ou bundle (`Hoard-macos.zip`)

## Recursos

- **Motor completo:** `yt-dlp[curl-cffi]` com pareamento automático de `--impersonate`, `ffmpeg`/`ffprobe`, `mutagen`, detecção automática de runtime JS (`deno`, `node`, `bun`, `qjs`) e modo Turbo via `aria2c`.
- **Download único ou em lote:** suporte a links diretos ou arquivos `.txt` (com arrastar e soltar) e resumo detalhado por item ao finalizar.
- **Modo Avançado:** cookies do navegador, recorte com detecção automática de duração, legendas, capa/metadados, SponsorBlock, playlist e seleção de codec.
- **Multiplataforma e configurável:** pasta de destino e pasta de cache configuráveis, 5 temas em tempo real, ícone na bandeja, registro nativo no sistema e logs rotativos locais.

## Executando a partir do código-fonte

```bash
python -m venv .venv
.venv/bin/pip install -e .
.venv/bin/python -m baixar
```

## Testes

```bash
.venv/bin/python -m unittest discover -s tests -v
```

## Build e CI

Os binários e instaladores para Linux, Windows e macOS são gerados automaticamente pelo workflow [ci-release.yml](.github/workflows/ci-release.yml) usando [build_binary.py](scripts/build_binary.py) em tags `v*` ou execução manual (`workflow_dispatch`).

## Créditos

Construído sobre projetos de código aberto: [yt-dlp](https://github.com/yt-dlp/yt-dlp), [FFmpeg](https://ffmpeg.org/), [aria2](https://aria2.github.io/), [Mutagen](https://mutagen.readthedocs.io/) e [PySide6](https://doc.qt.io/qtforpython-6/).

## Aviso legal

O Hoard é apenas uma interface gráfica para ferramentas de download de uso pessoal. Utilize o aplicativo apenas para baixar conteúdos aos quais você tenha direito ou permissão de acesso, respeitando os termos de serviço das plataformas e os direitos autorais aplicáveis. O usuário é o único responsável pelo uso da ferramenta.
