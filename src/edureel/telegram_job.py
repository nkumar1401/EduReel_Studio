import argparse
import base64
import json
import os
import shutil
import subprocess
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


def get_audio_duration(audio_path):
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    try:
        out = subprocess.check_output(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return float(out) if out else None
    except Exception:
        return None


def mux_cinematic_audio(raw_video, out_video, scenes, work_dir):
    """Mix subtle cinematic ambient pad + scene transition UI SFX + creator voiceovers."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg not found")

    total_dur = sum(float(s.get("duration", 6)) for s in scenes)
    inputs = ["-i", str(raw_video)]
    # Input 1: subtle warm cinematic ambient pulse bed (-26 dB)
    inputs += [
        "-f", "lavfi", "-t", str(total_dur),
        "-i", "aevalsrc=0.025*sin(2*PI*110*t)*(0.6+0.4*sin(2*PI*0.5*t))+0.015*sin(2*PI*165*t):s=44100",
    ]

    filter_parts = ["[1:a]volume=0.8[bg]"]
    mix_labels = ["[bg]"]
    input_idx = 2
    cursor_ms = 0

    for i, scene in enumerate(scenes):
        dur = float(scene.get("duration", 6))
        # Cinematic transition: bass thud + crisp UI snap
        inputs += [
            "-f", "lavfi", "-t", "0.24",
            "-i", "aevalsrc=(0.12*sin(2*PI*(65-28*t)*t)*exp(-14*t))+(0.06*sin(2*PI*(700+850*t)*t)*exp(-24*t)):s=44100",
        ]
        lbl_sfx = f"[sfx{i}]"
        filter_parts.append(f"[{input_idx}:a]adelay={cursor_ms}|{cursor_ms}{lbl_sfx}")
        mix_labels.append(lbl_sfx)
        input_idx += 1

        audio = scene.get("audio_file", "")
        audio_path = (ROOT / audio) if audio else None
        if audio_path and audio_path.exists():
            inputs += ["-i", str(audio_path)]
            lbl_v = f"[v{i}]"
            filter_parts.append(f"[{input_idx}:a]aresample=44100,adelay={cursor_ms}|{cursor_ms}{lbl_v}")
            mix_labels.append(lbl_v)
            input_idx += 1

        cursor_ms += int(dur * 1000)

    filter_parts.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[aout]")
    cmd = [
        ffmpeg, "-y", *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        str(out_video),
    ]
    subprocess.run(cmd, check=True)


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
    parser = argparse.ArgumentParser(description="Cloud 4K Remotion render job for Telegram Mobile Bridge")
    parser.add_argument("--mode", choices=["preview", "final"], required=True)
    parser.add_argument("--chat-id", required=True)
    parser.add_argument("--json-file-id", default="")
    parser.add_argument("--json-b64", default="")
    parser.add_argument("--json-path", default="content/earth_rotation.json")
    parser.add_argument("--voice-file-ids", default="[]")
    parser.add_argument("--broll-file-ids", default="[]")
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
    data.setdefault("project", {})["language_mode"] = args.language
    # Default to 4K vertical (2160x3840) unless explicitly overridden
    data["project"].setdefault("width", 2160)
    data["project"].setdefault("height", 3840)
    title = data["project"].get("title", "EduReel")

    # Download optional Google Flow B-roll MP4 clips into remotion/public/broll/
    broll_ids = json.loads(args.broll_file_ids)
    if broll_ids:
        broll_dir = ROOT / "remotion" / "public" / "broll"
        broll_dir.mkdir(parents=True, exist_ok=True)
        for i, fid in enumerate(broll_ids):
            if i >= len(data["scenes"]) or not fid:
                continue
            dest = broll_dir / f"broll_{i + 1:02d}.mp4"
            tg_download_file(token, fid, dest)
            data["scenes"][i]["broll_video"] = f"broll/broll_{i + 1:02d}.mp4"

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
            aud_dur = get_audio_duration(dest)
            if aud_dur is not None:
                data["scenes"][i]["duration"] = max(2.5, round(aud_dur + 0.4, 2))

    props_file = work_dir / "remotion_props.json"
    props_file.write_text(json.dumps({"data": data}, ensure_ascii=False), encoding="utf-8")

    raw_mp4 = work_dir / "remotion_raw.mp4"
    out_mp4 = work_dir / ("silent_preview_4k.mp4" if args.mode == "preview" else "final_synced_reel_4k.mp4")

    npx_cmd = "npx.cmd" if os.name == "nt" else "npx"
    subprocess.run(
        [
            npx_cmd, "remotion", "render", "src/index.ts", "EduReel",
            str(raw_mp4),
            f"--props={props_file}",
            "--crf=23",
        ],
        cwd=str(ROOT / "remotion"),
        check=True,
    )

    mux_cinematic_audio(raw_mp4, out_mp4, data["scenes"], work_dir)

    # Guard against Telegram Bot API 50 MB upload limit for 4K renders
    if out_mp4.stat().st_size > 48 * 1024 * 1024:
        compressed_mp4 = work_dir / f"compressed_{out_mp4.name}"
        subprocess.run(
            [
                shutil.which("ffmpeg"), "-y", "-i", str(out_mp4),
                "-c:v", "libx264", "-crf", "27", "-maxrate", "6M", "-bufsize", "12M",
                "-c:a", "copy", str(compressed_mp4),
            ],
            check=True,
        )
        out_mp4 = compressed_mp4

    if args.mode == "preview":
        tg_send_video(token, args.chat_id, out_mp4, caption=f"🎬 4K Silent Preview: {title}")
        send_scene_prompts(token, args.chat_id, data)
    else:
        caption = f"✅ 4K Final Synced Reel: {title}\nReady to download & upload from mobile! #Shorts #AI #EduReel"
        tg_send_video(token, args.chat_id, out_mp4, caption=caption)


if __name__ == "__main__":
    main()
