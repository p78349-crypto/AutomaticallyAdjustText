# AutomaticallyAdjustText v0.2

[한국어 문서 (Korean)](./README.ko.md)

A lightweight Windows Python (Tkinter) GUI for formatting scripts and text into natural, breath-paced segments for AI TTS / voiceover generation, with live TTS preview, pause/rate control, citation tracking, and `.pdhproj` / JSON export.

## Features

- **Natural Breath-Paced Formatting**: Automatically splits and formats long text for natural AI speech pacing.
- **Live TTS Preview**: Adjust speech rate (`80–300`) and pause (`ms`) and preview segment-by-segment playback without blocking the UI.
- **Citation & Project Export**: Optional auto-inserted citation numbers, `.pdhproj` project save/load, adjusted `.txt` export, and speech JSON export.
- **15 Languages & 5 Themes**: Instant switching across 15 languages and 5 themes (Dark, Nord Aurora, Warm Charcoal, Sepia, Light) with rounded buttons and `settings.json` persistence.

## Quick Start

```bash
pip install -r requirements.txt
python -m src.ui_app
```

On Windows, you can also launch via `run_app_hidden.vbs` (without a console window) or `run_app.bat`.

## License

**Distributed under CC BY-NC-SA 4.0 License. Free for personal/research use. Commercial utilization or proprietary redistribution is strictly prohibited.**
