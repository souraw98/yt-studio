#!/usr/bin/env python3
"""Lightweight HTTP server for the YouTube Fast-Monetization Studio app."""

from __future__ import annotations

import json
import mimetypes
import os
import shutil
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

import engine
import video_pipeline

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(HERE, "static")
OUTPUT_DIR = os.path.join(HERE, "output")


class StudioHandler(BaseHTTPRequestHandler):
    server_version = "YTMonetizeStudio/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        # Keep stdout clean while still logging requests
        print(f"[yt-studio] {self.address_string()} - {fmt % args}")

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._send_json(200, {"ok": True, "yt_dlp": bool(shutil.which("yt-dlp"))})
            return

        if path == "/api/niches":
            self._send_json(200, {"niches": engine.NICHES})
            return

        if path == "/api/formulas":
            self._send_json(200, {"formulas": engine.FORMULAS})
            return

        if path.startswith("/output/"):
            rel_out = path[len("/output/"):]
            safe_out = os.path.normpath(os.path.join(OUTPUT_DIR, rel_out))
            if not safe_out.startswith(OUTPUT_DIR) or not os.path.isfile(safe_out):
                self._send_json(404, {"error": "Output file not found"})
                return
            ctype, _ = mimetypes.guess_type(safe_out)
            with open(safe_out, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        # Serve static files
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        safe_path = os.path.normpath(os.path.join(STATIC_DIR, rel))
        if not safe_path.startswith(STATIC_DIR) or not os.path.isfile(safe_path):
            self._send_json(404, {"error": "Not found"})
            return

        ctype, _ = mimetypes.guess_type(safe_path)
        with open(safe_path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json()
        except Exception as exc:
            self._send_json(400, {"error": f"Invalid JSON: {exc}"})
            return

        if path == "/api/viral/analyze":
            videos = body.get("videos", [])
            if isinstance(videos, dict):
                videos = videos.get("videos", [])
            min_mult = float(body.get("min_multiple", 1.5))
            self._send_json(200, engine.analyze_viral(videos, min_mult))
            return

        if path == "/api/viral/collect":
            url = (body.get("url") or "").strip()
            limit = max(4, min(50, int(body.get("limit", 20))))
            if not url:
                self._send_json(400, {"error": "Channel URL is required."})
                return
            if not shutil.which("yt-dlp"):
                self._send_json(501, {
                    "error": "yt-dlp is not installed on this machine. Run `yt-dlp --flat-playlist -J <channel_url>` locally or paste JSON below.",
                })
                return
            try:
                proc = subprocess.run(
                    ["yt-dlp", "--flat-playlist", "--playlist-end", str(limit), "-J", url],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=True,
                )
                data = json.loads(proc.stdout)
                ch_name = data.get("channel") or data.get("title") or url
                entries = data.get("entries") or []
                videos = [
                    {
                        "channel": ch_name,
                        "title": e.get("title") or "",
                        "views": int(e.get("view_count") or 0),
                        "duration": int(e.get("duration") or 0),
                        "url": e.get("url") or f"https://youtube.com/watch?v={e.get('id', '')}",
                    }
                    for e in entries
                    if e.get("title")
                ]
                self._send_json(200, {"channel": ch_name, "videos": videos})
            except Exception as exc:
                self._send_json(500, {"error": f"Failed to collect channel videos: {exc}"})
            return

        if path == "/api/hook/score":
            hook = body.get("hook") or ""
            if not hook.strip():
                self._send_json(400, {"error": "Hook text is required."})
                return
            self._send_json(200, engine.score_hook(hook))
            return

        if path == "/api/title/lint":
            title = body.get("title") or ""
            thumb = body.get("thumb") or ""
            if not title.strip():
                self._send_json(400, {"error": "Title text is required."})
                return
            self._send_json(200, engine.lint_title(title, thumb))
            return

        if path == "/api/plan/generate":
            niche_name = body.get("niche_name") or "AI Tools & Workflow Automation"
            weekly_hours = int(body.get("weekly_hours", 10))
            best_day = body.get("best_day") or "Thursday"
            anchor_title = body.get("anchor_title") or ""
            half_made = body.get("half_made") or ""
            self._send_json(
                200,
                engine.generate_plan(niche_name, weekly_hours, best_day, anchor_title, half_made),
            )
            return

        if path == "/api/video/script":
            niche_name = body.get("niche_name") or "AI Tools & Workflow Automation"
            title = body.get("title") or ""
            hook = body.get("hook") or ""
            thumb_text = body.get("thumb_text") or ""
            self._send_json(200, video_pipeline.build_script_scenes(niche_name, title, hook, thumb_text))
            return

        if path == "/api/video/render":
            title = body.get("title") or "Untitled Video"
            thumb_text = body.get("thumb_text") or ""
            scenes = body.get("scenes") or []
            seo = body.get("seo") or {}
            aspect = body.get("aspect") or "16:9"
            tts_provider = body.get("tts_provider") or "auto"
            api_key = (body.get("api_key") or "").strip()
            if not scenes:
                self._send_json(400, {"error": "At least one scene is required to render."})
                return
            try:
                res = video_pipeline.render_video_project(
                    title=title,
                    thumb_text=thumb_text,
                    scenes=scenes,
                    seo=seo,
                    aspect=aspect,
                    tts_provider=tts_provider,
                    api_key=api_key,
                )
                self._send_json(200, res)
            except Exception as exc:
                self._send_json(500, {"error": f"Render failed: {exc}"})
            return

        if path == "/api/youtube/publish":
            project_id = (body.get("project_id") or "").strip()
            title = body.get("title") or "Untitled Video"
            description = body.get("description") or ""
            tags = body.get("tags") or []
            privacy = body.get("privacy") or "private"
            if not project_id:
                self._send_json(400, {"error": "Render a video first to get a project_id."})
                return
            try:
                res = video_pipeline.publish_to_youtube(project_id, title, description, tags, privacy)
                self._send_json(200, res)
            except Exception as exc:
                self._send_json(500, {"error": f"Publish failed: {exc}"})
            return

        self._send_json(404, {"error": "Not found"})


def main() -> None:
    port = int(os.environ.get("PORT", "8765"))
    server = ThreadingHTTPServer(("127.0.0.1", port), StudioHandler)
    print(f"YouTube Fast-Monetization Studio running at http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
