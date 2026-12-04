# YT Monetize Studio

End-to-end local studio for YouTube fast-monetization research, AI video generation, and publishing:

1. **Niche & RPM** — Compare fast-monetization & evergreen niches.
2. **Viral Outliers (`yt-viral`)** — Rank competitor videos by multiple over each channel's own median and classify titles against 21 hook formulas.
3. **Hook Lab (`yt-script`)** — Score spoken hooks across Specificity, Address, Stakes, Curiosity, and Brevity.
4. **Title & Thumbnail Linter (`yt-package`)** — Check desktop/mobile truncation, vague words, numbers, and title-vs-thumbnail duplication.
5. **Launch Plan (`yt-plan`)** — Generate a capacity-aware weekly schedule (Anchor + Cheap upload + 3 Shorts).
6. **AI Video Studio** — Build scenes, generate voiceover (`OpenAI TTS`, `ElevenLabs`, `edge-tts`, or timed fallback), and render `16:9` / `9:16` `.mp4` + `thumbnail.png` + `captions.srt` via `ffmpeg` and `Pillow`.
7. **SEO & Post** — Auto-generate description, chapters, and tags, and upload via YouTube Data API v3.

## Quick Start

```bash
python3 server.py
```

Open `http://127.0.0.1:8765` in your browser.
