# Pytthon yt-dlp

## Prerequisites

- Python (only tested on Python 3.14+)
- [uv](https://docs.astral.sh/uv/) (you can use pip too)
- [FFmpeg](https://www.ffmpeg.org/) (added to PATH)
- [Deno](https://deno.com/) (any [js-runtime](https://github.com/yt-dlp/yt-dlp/wiki/EJS) required for yt-dlp)

## Usage

1. Enter the video url
2. Select your video format
3. Select your audio format
4. Download
5. Enjoy!

## Installation

1. Clone the repository
2. Create a `config.yaml` file and copy the contents of `config_example.yaml` into it
3. Install all dependencies: `uv sync`
      - As of writing, installing the `yt-dlp` and `PyYaml` packages are sufficient: `uv add yt-dlp PyYaml` or `pip install yt-dlp PyYaml`
4. Run `main.py`
      - `uv run main.py` or `python main.py`

## Upgrading packages

```
uv lock --upgrade
```

## Sample Batch File

```batch
@echo off
cd /d "PATH/TO/PROJECT_ROOT"
@echo on
@py.exe "PATH/TO/main.py" %*
@pause
```
