import argparse
import base64
import json
import os
import subprocess
import sys
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def tg_api(token, method, payload=None):
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"} if data else {})
    with urllib.request.urlopen(req, timeout=60) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    if not res.get("ok"):
        raise RuntimeError(f"Telegram API error ({method}): {res}")
    return res["result"]


def tg_download_file(token, file_id, dest_path):
    info = tg_api(token, "getFile", {"file_id": file_id})
    file_path = info["file_path"]
    url = f"https://api.telegram.org/file/bot{token}/{file_path}"
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(url, dest_path)
    return dest_path


def tg_send_video(token, chat_id, video_path, caption=""):
    boundary = uuid.uuid4().hex
    parts = []

    def add_field(name, value):
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode("utf-8")
        )

    # Encode fields properly as bytes
    body = bytearray()
    for name, val in (("chat_id", str(chat_id)), ("caption", caption), ("supports_streaming", "true")):
        body.extend(f"--{boundary}\r\n".encode("utf-8"))
        body.extend(f'Content-Disposition: form-data; name="{name}"\r\n\r\n{val}\r\n'.encode("utf-8"))

    video_bytes = Path(video_path).read_bytes()
    body.extend(f"--{boundary}\r\n".encode("utf-8"))
    body.extend(
        f'Content-Disposition: form-data; name="video"; filename="{Path(video_path).name}"\r\n'
        f"Content-Type: video/mp4\r\n\r\n".encode("utf-8")
    )
    body.extend(video_bytes)
    body.extend(f"\r\n--{boundary}--\r\n".encode("utf-8"))

    url = f"https://api.telegram.org/bot{token}/sendVideo"
    req = urllib.request.Request(
        url,
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    if not res.get("ok"):
        raise RuntimeError(f"Telegram sendVideo failed: {res}")
    return res["result"]


def send_scene_prompts(token, chat_id, data):
    scenes = data.get("scenes", [])
    lines = [
        f"🎙️ *Ready for your Voiceover!* ({len(scenes)} scenes)",
        "Reply with one voice note per scene in order:",
        "",
    ]
    for i, s in enumerate(scenes, 1):
        lines.append(f"*Scene {i}/{len(scenes)}*: {s.get('heading_en', '')}")
        if s.get("body_en"):
            lines.append(f"EN: {s['body_en']}")
        if s.get("body_hi"):
            lines.append(f"HI: {s['body_hi']}")
        lines.append("")
    lines.append("Send `/render` anytime if you want to build early.")
    tg_api(token, "sendMessage", {"chat_id": chat_id, "text": "\n".join(lines), "parse_mode": "Markdown"})


def main():
    parser = argparse.ArgumentParser(description="Cloud render job for Telegram Mobile Bridge")
    parser.add_argument("--mode", choices=["preview", "final"], required=True)
    parser.add_argument("--chat-id", required=True)
    parser.add_argument("--json-file-id", default="")
    parser.add_argument("--json-b64", default="")
    parser.add_argument("--json-path", default="content/earth_rotation.json")
    parser.add_argument("--voice-file-ids", default="[]")
    parser.add_argument("--language", choices=["en", "hi", "bilingual"], default="bilingual")
    args = parser.parse_args()

    token = os.environ["TELEGRAM_BOT_TOKEN"]
    work_dir = ROOT / "output" / "cloud_job"
    work_dir.mkdir(parents=True, exist_ok=True)

    if args.json_b64:
        input_json = work_dir / "reel.json"
        input_json.write_bytes(base64.b64decode(args.json_b64))
    elif args.json_file_id:
        input_json = work_dir / "reel.json"
        tg_download_file(token, args.json_file_id, input_json)
    else:
        input_json = ROOT / args.json_path

    data = json.loads(input_json.read_text(encoding="utf-8"))
    title = data.get("project", {}).get("title", "EduReel")

    if args.mode == "final":
        voice_ids = json.loads(args.voice_file_ids)
        audio_dir = ROOT / "assets" / "audio" / "generated"
        audio_dir.mkdir(parents=True, exist_ok=True)
        for i, fid in enumerate(voice_ids):
            if i >= len(data["scenes"]) or not fid:
                continue
            dest = audio_dir / f"voice_scene_{i + 1:02d}.ogg"
            tg_download_file(token, fid, dest)
            data["scenes"][i]["audio_file"] = dest.relative_to(ROOT).as_posix()
        input_json.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    out_mp4 = work_dir / ("silent_preview.mp4" if args.mode == "preview" else "final_synced_reel.mp4")
    cmd = [
        sys.executable,
        str(ROOT / "src" / "edureel" / "cli.py"),
        "render",
        "--input", str(input_json),
        "--output", str(out_mp4),
        "--language", args.language,
    ]
    if args.mode == "final":
        cmd.append("--sync-audio")

    subprocess.run(cmd, check=True)

    if args.mode == "preview":
        tg_send_video(token, args.chat_id, out_mp4, caption=f"🎬 Silent Preview: {title}")
        send_scene_prompts(token, args.chat_id, data)
    else:
        caption = f"✅ Final Synced Reel: {title}\nReady to download & upload from mobile! #Shorts #Science #EduReel"
        tg_send_video(token, args.chat_id, out_mp4, caption=caption)


if __name__ == "__main__":
    main()
