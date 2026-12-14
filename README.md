# EduReel Studio — MVP

A local-first starter project for producing vertical whiteboard/infographic educational videos.
It creates a scene-based MP4 from JSON using Pillow + FFmpeg. Add narration audio as optional
per-scene files. Use Canva for optional custom graphics and Clipchamp for final manual polish.

## Requirements
- Python 3.10+
- FFmpeg installed and available on PATH
- Python packages: `pip install -r requirements.txt`

## Quick start
1. Install FFmpeg:
   - Windows: `winget install Gyan.FFmpeg`
   - macOS: `brew install ffmpeg`
   - Ubuntu/Debian: `sudo apt install ffmpeg`
2. Create environment:
   - Windows: `py -m venv .venv` then `.venv\Scripts\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
3. Install packages: `pip install -r requirements.txt`
4. Render sample:
   `python -m edureel render --input content/sample_pyramids.json --output output/pyramids_bilingual.mp4`
   Run from the `src` folder: `python -m edureel ...` or set `PYTHONPATH=src`.
   Easiest:
   `python src/edureel/cli.py render --input content/sample_pyramids.json --output output/pyramids_bilingual.mp4`

## Add narration
For each scene, set `audio_file` to a local audio file path relative to the project root.
The audio is loop-padded or trimmed to the scene duration. If omitted, the scene renders silently.
For personal narration, record your voice and set that file as `audio_file`.
For AI narration, generate MP3/WAV with your chosen TTS service and place it under
`assets/audio/generated/`. The starter does not call paid APIs or assume free quotas.

## Bilingual format
The sample uses English and Hindi text on the same scene. For readability, narration is
represented as two separate tracks in a single scene (`audio_file_en`, `audio_file_hi`).
The MVP renders one selected narration track per export:
`--language en` or `--language hi`.
To publish one bilingual video, use `--language bilingual`; this renders both text lines
and does not automatically synthesize two voices. For bilingual audio, create a combined
audio file per scene and set `audio_file` to it, or edit the sample to use a single combined
narration recording.

## Customize
- Change `content/sample_pyramids.json`.
- Put a Unicode font supporting Devanagari in `assets/fonts/` and set `font_path`.
  On Windows, `C:/Windows/Fonts/mangal.ttf` is a common Hindi font.
- Use Canva to create diagrams/illustrations and export PNGs into `assets/images/`.
  Set `image` on a scene to the relative path.
- Import the rendered MP4 into Clipchamp for final captions, music, audio balance and export.

## Notes
- This is a working visual-rendering MVP, not an automatic research or fact-checking system.
- Verify historical/scientific claims before publishing.
- Use only music, images, fonts and voice likenesses you have rights to use.
- Do not clone another person's voice without permission.
