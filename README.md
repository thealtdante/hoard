# Hoard

Aplicação desktop leve e multiplataforma (Linux, macOS e Windows) em Python + PySide6 para download de vídeos e áudios de redes sociais.

## Recursos

- **Motor completo:** `yt-dlp[curl-cffi]` com pareamento automático de `--impersonate`, `ffmpeg`/`ffprobe`, `mutagen`, detecção automática de runtime JS (`deno`, `node`, `bun`, `qjs`) e modo Turbo via `aria2c`.
- **Download único ou em lote:** suporte a links diretos ou arquivos `.txt` com resumo detalhado por item.
- **Modo Avançado:** cookies do navegador, recorte com detecção automática de duração, legendas, capa/metadados, SponsorBlock, playlist e seleção de codec.
- **Multiplataforma e configurável:** pasta de destino e pasta de cache configuráveis, temas em tempo real, ícone na bandeja, registro nativo no sistema e logs rotativos locais.

## Executando em desenvolvimento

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

Os binários standalone para Linux, Windows e macOS são gerados automaticamente pelo workflow [ci-release.yml](.github/workflows/ci-release.yml) usando [build_binary.py](scripts/build_binary.py) em tags `v*` ou execução manual (`workflow_dispatch`).

## Créditos

Construído sobre projetos de código aberto: [yt-dlp](https://github.com/yt-dlp/yt-dlp), [FFmpeg](https://ffmpeg.org/), [aria2](https://aria2.github.io/), [Mutagen](https://mutagen.readthedocs.io/) e [PySide6](https://doc.qt.io/qtforpython-6/).

## Aviso legal

O Hoard é apenas uma interface gráfica para ferramentas de download de uso pessoal. Utilize o aplicativo apenas para baixar conteúdos aos quais você tenha direito ou permissão de acesso, respeitando os termos de serviço das plataformas e os direitos autorais aplicáveis. O usuário é o único responsável pelo uso da ferramenta.
