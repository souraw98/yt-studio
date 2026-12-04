"""End-to-end AI video generation, thumbnail rendering, and YouTube upload pipeline."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import textwrap
import time
import urllib.request
from typing import Any

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUTPUT_ROOT = os.path.join(HERE, "output")
os.makedirs(OUTPUT_ROOT, exist_ok=True)


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def build_script_scenes(
    niche_name: str,
    title: str,
    hook: str,
    thumb_text: str = "",
) -> dict[str, Any]:
    """Generate a structured multi-scene script from the winning hook & title."""
    clean_title = title.strip() or f"How to Win in {niche_name}"
    clean_hook = hook.strip() or f"Why are you still doing {niche_name} the slow way when 3 free tools cut the work in half?"

    scenes = [
        {
            "id": 1,
            "label": "HOOK (0:00)",
            "heading": thumb_text.strip() or "STOP DOING IT THE SLOW WAY",
            "narration": clean_hook,
            "visual_cue": "High-contrast bold hook card + pattern interrupt",
        },
        {
            "id": 2,
            "label": "THE PROBLEM",
            "heading": "Why Most People Waste Hours Here",
            "narration": f"Most creators in {niche_name} jump straight into random tools without a repeatable system, which kills retention in the first 30 seconds.",
            "visual_cue": "Breakdown of the 3 common bottlenecks",
        },
        {
            "id": 3,
            "label": "STEP 1 — CORE SETUP",
            "heading": "Step 1: Pick the High-Intent Trigger",
            "narration": f"First, lock onto one specific outcome for {clean_title}. Concrete numbers and clear before-and-after stakes keep viewers watching.",
            "visual_cue": "Step-by-step screen workflow highlight",
        },
        {
            "id": 4,
            "label": "STEP 2 — AUTOMATION",
            "heading": "Step 2: Run the 3-Minute Workflow",
            "narration": "Second, connect your template so every draft starts 80 percent complete instead of staring at a blank screen.",
            "visual_cue": "Live workflow / template execution",
        },
        {
            "id": 5,
            "label": "PAYOFF & CTA",
            "heading": "Result + Next Video",
            "narration": "Put those two steps together and you cut production time in half while doubling watch-time. Subscribe and watch the next breakdown on screen.",
            "visual_cue": "Final result summary + end-screen CTA",
        },
    ]

    seo = build_seo_metadata(niche_name, clean_title, scenes)
    return {"title": clean_title, "scenes": scenes, "seo": seo}


def build_seo_metadata(niche_name: str, title: str, scenes: list[dict[str, Any]]) -> dict[str, Any]:
    """Generate YouTube description, chapter timestamps, and tags."""
    elapsed = 0.0
    chapters: list[str] = []
    for s in scenes:
        mins = int(elapsed // 60)
        secs = int(elapsed % 60)
        chapters.append(f"{mins}:{secs:02d} {s['label'].title()} — {s['heading']}")
        words = max(8, len(s["narration"].split()))
        elapsed += max(4.0, round(words / 2.4, 1))

    description = "\n".join([
        f"{title}",
        "",
        f"In this {niche_name} breakdown, we walk through the exact step-by-step system so you can get results faster.",
        "",
        "Chapters:",
        *chapters,
        "",
        "#youtube #tutorial #automation",
    ])

    raw_words = re.findall(r"[a-zA-Z0-9]+", f"{niche_name} {title}".lower())
    stop = {"the", "and", "for", "with", "this", "that", "you", "your", "how", "why", "into", "from"}
    tags = []
    for w in raw_words:
        if len(w) > 2 and w not in stop and w not in tags:
            tags.append(w)
    tags = (tags + [niche_name.lower(), "tutorial", "2026"])[:15]

    return {
        "title": title,
        "description": description,
        "tags": tags,
        "chapters": chapters,
        "privacy": "private",
    }


def _tts_openai(text: str, out_mp3: str, api_key: str, voice: str = "onyx") -> bool:
    req = urllib.request.Request(
        "https://api.openai.com/v1/audio/speech",
        data=json.dumps({"model": "tts-1", "input": text, "voice": voice}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        with open(out_mp3, "wb") as f:
            f.write(resp.read())
    return os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 0


def _tts_elevenlabs(text: str, out_mp3: str, api_key: str, voice_id: str = "21m00Tcm4TlvDq8ikWAM") -> bool:
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        data=json.dumps({"text": text, "model_id": "eleven_monolingual_v1"}).encode("utf-8"),
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        with open(out_mp3, "wb") as f:
            f.write(resp.read())
    return os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 0


def _probe_duration(media_path: str) -> float:
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", media_path],
        capture_output=True,
        text=True,
        check=True,
    )
    return max(2.0, float(proc.stdout.strip()))


def _generate_scene_audio(
    text: str,
    out_wav: str,
    tts_provider: str,
    api_key: str,
) -> tuple[float, str]:
    """Generate narration audio for a single scene and return (duration_sec, provider_used)."""
    tmp_mp3 = out_wav.replace(".wav", ".mp3")
    used = "silent-timed"

    if tts_provider == "openai" and api_key:
        try:
            if _tts_openai(text, tmp_mp3, api_key):
                subprocess.run(["ffmpeg", "-y", "-i", tmp_mp3, "-ar", "44100", "-ac", "2", out_wav],
                               capture_output=True, check=True)
                return _probe_duration(out_wav), "openai-tts"
        except Exception:
            pass

    if tts_provider == "elevenlabs" and api_key:
        try:
            if _tts_elevenlabs(text, tmp_mp3, api_key):
                subprocess.run(["ffmpeg", "-y", "-i", tmp_mp3, "-ar", "44100", "-ac", "2", out_wav],
                               capture_output=True, check=True)
                return _probe_duration(out_wav), "elevenlabs-tts"
        except Exception:
            pass

    if shutil.which("edge-tts"):
        try:
            subprocess.run(["edge-tts", "--text", text, "--write-media", tmp_mp3],
                           capture_output=True, check=True, timeout=25)
            subprocess.run(["ffmpeg", "-y", "-i", tmp_mp3, "-ar", "44100", "-ac", "2", out_wav],
                           capture_output=True, check=True)
            return _probe_duration(out_wav), "edge-tts"
        except Exception:
            pass

    # Guaranteed offline fallback: timed silent track at ~150 wpm
    words = max(6, len(text.split()))
    dur = max(3.5, round(words / 2.4, 2))
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", str(dur), out_wav],
        capture_output=True,
        check=True,
    )
    return dur, used


def _render_scene_frame(
    scene: dict[str, Any],
    idx: int,
    total: int,
    width: int,
    height: int,
    out_png: str,
) -> None:
    """Render a clean kinetic slide frame with burned-in caption bar."""
    img = Image.new("RGB", (width, height), (15, 17, 21))
    draw = ImageDraw.Draw(img)

    # Subtle top accent bar & progress track
    draw.rectangle([0, 0, width, 10], fill=(255, 59, 48))
    prog_w = int(width * (idx / max(1, total)))
    draw.rectangle([0, height - 10, prog_w, height], fill=(59, 130, 246))

    is_vertical = height > width
    pad_x = 72 if is_vertical else 110

    f_label = _load_font(28 if is_vertical else 30, bold=True)
    f_head = _load_font(54 if is_vertical else 64, bold=True)
    f_sub = _load_font(34 if is_vertical else 36, bold=False)

    # Scene badge
    draw.text((pad_x, 90 if is_vertical else 95), f"{idx}/{total} · {scene['label']}", font=f_label, fill=(255, 107, 99))

    # Heading
    wrap_head = textwrap.wrap(scene["heading"], width=22 if is_vertical else 30)
    y = 170 if is_vertical else 185
    for line in wrap_head[:4]:
        draw.text((pad_x, y), line, font=f_head, fill=(240, 244, 250))
        y += 72 if is_vertical else 84

    # Subtitle / narration box near bottom
    box_top = height - (440 if is_vertical else 280)
    draw.rounded_rectangle(
        [pad_x - 24, box_top, width - pad_x + 24, height - 70],
        radius=18,
        fill=(25, 29, 38),
        outline=(48, 56, 72),
        width=2,
    )
    wrap_sub = textwrap.wrap(scene["narration"], width=34 if is_vertical else 58)
    sy = box_top + 28
    for line in wrap_sub[:5]:
        draw.text((pad_x, sy), line, font=f_sub, fill=(215, 222, 234))
        sy += 46 if is_vertical else 48

    img.save(out_png)


def _render_thumbnail(title: str, thumb_text: str, out_png: str) -> None:
    """Render a 1280x720 high-contrast YouTube thumbnail."""
    w, h = 1280, 720
    img = Image.new("RGB", (w, h), (18, 20, 28))
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 28, h], fill=(255, 59, 48))
    f_big = _load_font(96, bold=True)
    f_small = _load_font(36, bold=True)

    main_text = (thumb_text.strip() or title.strip()[:28]).upper()
    lines = textwrap.wrap(main_text, width=14)[:3]
    y = 150
    for line in lines:
        draw.text((88, y), line, font=f_big, fill=(255, 255, 255))
        y += 118

    draw.rounded_rectangle([88, 560, 520, 632], radius=12, fill=(255, 59, 48))
    draw.text((112, 574), "STEP-BY-STEP GUIDE", font=f_small, fill=(255, 255, 255))
    img.save(out_png)


def _fmt_srt_time(sec: float) -> str:
    ms = int(round((sec - int(sec)) * 1000))
    total_s = int(sec)
    h, rem = divmod(total_s, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def render_video_project(
    title: str,
    thumb_text: str,
    scenes: list[dict[str, Any]],
    seo: dict[str, Any],
    aspect: str = "16:9",
    tts_provider: str = "auto",
    api_key: str = "",
) -> dict[str, Any]:
    """Render MP4 video, thumbnail PNG, SRT captions, and metadata JSON."""
    project_id = f"yt-{int(time.time())}"
    proj_dir = os.path.join(OUTPUT_ROOT, project_id)
    os.makedirs(proj_dir, exist_ok=True)

    width, height = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    clips: list[str] = []
    srt_lines: list[str] = []
    cursor = 0.0
    providers_used: set[str] = set()

    for idx, scene in enumerate(scenes, start=1):
        png_path = os.path.join(proj_dir, f"frame_{idx}.png")
        wav_path = os.path.join(proj_dir, f"audio_{idx}.wav")
        clip_path = os.path.join(proj_dir, f"clip_{idx}.mp4")

        _render_scene_frame(scene, idx, len(scenes), width, height, png_path)
        dur, prov = _generate_scene_audio(scene["narration"], wav_path, tts_provider, api_key)
        providers_used.add(prov)

        subprocess.run(
            [
                "ffmpeg", "-y", "-loop", "1", "-i", png_path, "-i", wav_path,
                "-c:v", "libx264", "-tune", "stillimage", "-c:a", "aac", "-b:a", "192k",
                "-pix_fmt", "yuv420p", "-shortest", "-r", "30", clip_path,
            ],
            capture_output=True,
            check=True,
        )
        clips.append(clip_path)

        srt_lines.extend([
            str(idx),
            f"{_fmt_srt_time(cursor)} --> {_fmt_srt_time(cursor + dur)}",
            scene["narration"],
            "",
        ])
        cursor += dur

    concat_txt = os.path.join(proj_dir, "concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for c in clips:
            f.write(f"file '{c}'\n")

    final_mp4 = os.path.join(proj_dir, "video.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", final_mp4],
        capture_output=True,
        check=True,
    )

    thumb_png = os.path.join(proj_dir, "thumbnail.png")
    _render_thumbnail(title, thumb_text, thumb_png)

    srt_path = os.path.join(proj_dir, "captions.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(srt_lines))

    meta_path = os.path.join(proj_dir, "metadata.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(seo, f, indent=2)

    return {
        "project_id": project_id,
        "duration_sec": round(cursor, 1),
        "aspect": aspect,
        "tts_used": sorted(providers_used),
        "video_url": f"/output/{project_id}/video.mp4",
        "thumbnail_url": f"/output/{project_id}/thumbnail.png",
        "captions_url": f"/output/{project_id}/captions.srt",
        "metadata_url": f"/output/{project_id}/metadata.json",
        "output_dir": proj_dir,
    }


def publish_to_youtube(
    project_id: str,
    title: str,
    description: str,
    tags: list[str],
    privacy: str = "private",
) -> dict[str, Any]:
    """Upload rendered video & thumbnail via YouTube Data API v3 if OAuth credentials exist."""
    proj_dir = os.path.join(OUTPUT_ROOT, project_id)
    video_path = os.path.join(proj_dir, "video.mp4")
    thumb_path = os.path.join(proj_dir, "thumbnail.png")

    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Rendered video not found for project {project_id}")

    secrets_path = os.path.join(HERE, "client_secrets.json")
    token_path = os.path.join(HERE, "youtube_token.json")

    if not os.path.exists(secrets_path):
        return {
            "uploaded": False,
            "reason": "missing_client_secrets",
            "message": (
                "Upload-ready bundle saved! To enable 1-click YouTube posting, place your Google Cloud "
                "`client_secrets.json` (YouTube Data API v3 enabled) inside `yt-studio/` and install "
                "`google-auth-oauthlib`."
            ),
            "bundle_dir": proj_dir,
        }

    try:
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError as exc:
        return {
            "uploaded": False,
            "reason": "missing_oauth_lib",
            "message": f"Install `google-auth-oauthlib` to authorize YouTube uploads ({exc}).",
            "bundle_dir": proj_dir,
        }

    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, scopes)
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(secrets_path, scopes)
        creds = flow.run_local_server(port=0)
        with open(token_path, "w", encoding="utf-8") as f:
            f.write(creds.to_json())

    youtube = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags[:15],
            "categoryId": "28",  # Science & Technology
        },
        "status": {"privacyStatus": privacy if privacy in ("private", "unlisted", "public") else "private"},
    }
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    video_id = response["id"]

    if os.path.exists(thumb_path):
        youtube.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(thumb_path)).execute()

    return {
        "uploaded": True,
        "video_id": video_id,
        "youtube_url": f"https://www.youtube.com/watch?v={video_id}",
        "privacy": privacy,
    }
