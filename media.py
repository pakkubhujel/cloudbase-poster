"""FFmpeg (Reels) and Pillow (carousel slides)."""
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

try:  # iPhone .heic photos
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

from config import ASSETS_DIR, env, env_int

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
FFMPEG = env("FFMPEG_PATH", "ffmpeg")
FFPROBE = env("FFPROBE_PATH", "ffprobe")
LOGO = ASSETS_DIR / "logo.png"

REEL_W, REEL_H = 1080, 1920
SLIDE_W, SLIDE_H = 1080, 1350
MIN_SECONDS, MAX_SECONDS = 15.5, 29.5  # safely inside the 15-30 s target
MAX_SLIDE_BYTES = 8 * 1024 * 1024


def find_font():
    candidates = [
        env("FONT_PATH", ""),
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    return None


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"{Path(cmd[0]).name} failed:\n{r.stderr[-1500:]}")
    return r.stdout.strip()


def probe_duration(path):
    out = _run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                "-of", "default=nw=1:nk=1", str(path)])
    return float(out)


def has_audio(path):
    out = _run([FFPROBE, "-v", "error", "-select_streams", "a",
                "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path)])
    return "audio" in out


def _ff_path(p):
    """Escape a file path for use inside an FFmpeg filter (needed on Windows: C:\\ -> C\\:/)."""
    return str(p).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")


# ------------------------------------------------------------------ Reels
def make_reel(source: Path, hook: str, out_path: Path) -> Path:
    """Create a 1080x1920 H.264/AAC MP4, 15-30 s, with burned-in hook text and optional logo."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    is_photo = source.suffix.lower() in IMAGE_EXT
    font = find_font()
    if not font:
        raise RuntimeError("No font found for hook text. Set FONT_PATH in .env to a .ttf file.")

    hook_file = out_path.with_suffix(".hook.txt")
    hook_file.write_text(textwrap.fill(hook, width=22), encoding="utf-8")

    if is_photo:
        target = 15.5
        bg = (f"[0:v]scale={REEL_W*2}:{REEL_H*2}:force_original_aspect_ratio=increase,"
              f"crop={REEL_W*2}:{REEL_H*2},"
              f"zoompan=z='min(zoom+0.0006,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
              f":d={int(target*30)}:s={REEL_W}x{REEL_H}:fps=30,setsar=1,format=yuv420p[bg]")
        loop = False
        audio_in_source = False
    else:
        dur = probe_duration(source)
        target = min(max(dur, MIN_SECONDS), MAX_SECONDS)
        loop = dur < MIN_SECONDS
        bg = (f"[0:v]scale={REEL_W}:{REEL_H}:force_original_aspect_ratio=increase,"
              f"crop={REEL_W}:{REEL_H},setsar=1,fps=30,format=yuv420p[bg]")
        audio_in_source = has_audio(source)

    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
    if loop:
        cmd += ["-stream_loop", "-1"]
    cmd += ["-i", str(source)]
    next_idx = 1
    logo_idx = None
    if LOGO.exists():
        cmd += ["-i", str(LOGO)]
        logo_idx = next_idx
        next_idx += 1
    silent_idx = None
    if not audio_in_source:
        cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
        silent_idx = next_idx

    chain = bg
    if logo_idx is not None:  # subtle logo, bottom-left, above Instagram's caption area
        chain += (f";[{logo_idx}:v]scale=170:-1,format=rgba,colorchannelmixer=aa=0.7[lg]"
                  f";[bg][lg]overlay=48:H-h-330[v1]")
    else:
        chain += ";[bg]null[v1]"

    hook_secs = env_int("HOOK_SECONDS", 5)
    enable = f":enable='between(t,0,{hook_secs})'" if hook_secs > 0 else ""
    chain += (f";[v1]drawtext=fontfile='{_ff_path(font)}':textfile='{_ff_path(hook_file)}'"
              f":fontsize=70:fontcolor=white:line_spacing=16:x=(w-text_w)/2:y=h*0.18"
              f":box=1:boxcolor=black@0.45:boxborderw=30:shadowcolor=black@0.6:shadowx=2:shadowy=2"
              f"{enable}[v]")

    audio_map = f"{silent_idx}:a" if silent_idx is not None else "0:a:0"
    cmd += ["-filter_complex", chain, "-map", "[v]", "-map", audio_map,
            "-t", f"{target:.2f}",
            "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "21",
            "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart", str(out_path)]
    _run(cmd)

    final = probe_duration(out_path)
    if not (15.0 <= final <= 30.0):
        raise RuntimeError(f"Reel length came out as {final:.1f}s (needs 15-30s).")
    hook_file.unlink(missing_ok=True)
    return out_path


# ------------------------------------------------------------------ Carousel
def _font(size):
    path = find_font()
    try:
        return ImageFont.truetype(path, size) if path else ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def _wrap(draw, text, font, max_w):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= max_w:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def _add_hook(img, hook):
    draw = ImageDraw.Draw(img)
    font = _font(64)
    lines = _wrap(draw, hook, font, SLIDE_W - 200)
    line_h = 64 + 16
    block_h = line_h * len(lines) + 60
    top = 90
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(overlay).rectangle([60, top, SLIDE_W - 60, top + block_h], fill=(0, 0, 0, 120))
    img = Image.alpha_composite(img, overlay)
    draw = ImageDraw.Draw(img)
    y = top + 30
    for line in lines:
        w = draw.textlength(line, font=font)
        x = (SLIDE_W - w) / 2
        draw.text((x + 2, y + 2), line, font=font, fill=(0, 0, 0, 160))
        draw.text((x, y), line, font=font, fill=(255, 255, 255, 255))
        y += line_h
    return img


def _add_logo(img):
    if not LOGO.exists():
        return img
    logo = Image.open(LOGO).convert("RGBA")
    w = 150
    logo = logo.resize((w, int(logo.height * w / logo.width)), Image.LANCZOS)
    logo.putalpha(logo.getchannel("A").point(lambda a: int(a * 0.7)))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    layer.paste(logo, (SLIDE_W - w - 40, SLIDE_H - logo.height - 40), logo)
    return Image.alpha_composite(img, layer)


def make_carousel(photos, hook, out_dir: Path):
    """Create 1080x1350 (4:5) JPEG slides, each under 8 MB. Hook text goes on slide 1."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, src in enumerate(photos, 1):
        img = Image.open(src)
        img = ImageOps.exif_transpose(img).convert("RGB")
        img = ImageOps.fit(img, (SLIDE_W, SLIDE_H), Image.LANCZOS, centering=(0.5, 0.5)).convert("RGBA")
        if i == 1 and hook:
            img = _add_hook(img, hook)
        img = _add_logo(img).convert("RGB")
        out = out_dir / f"slide_{i:02d}.jpg"
        quality = 92
        while True:
            img.save(out, "JPEG", quality=quality, optimize=True, progressive=True)
            if out.stat().st_size < MAX_SLIDE_BYTES or quality <= 60:
                break
            quality -= 5
        if out.stat().st_size >= MAX_SLIDE_BYTES:
            raise RuntimeError(f"{out.name} is still over 8 MB.")
        paths.append(out)
    return paths


def make_thumb(video: Path, out_path: Path):
    """Small still image from a Reel, used on the approval page."""
    _run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-ss", "1", "-i", str(video),
          "-frames:v", "1", "-vf", "scale=360:-2", str(out_path)])
    return out_path
