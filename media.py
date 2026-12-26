"""Pro-style editing: colour-graded multi-clip Reels with branded text and a booking end card,
and polished 4:5 carousel slides (cover, photo slides, booking slide). FFmpeg + Pillow."""
import random
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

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
FONT_DIR = ASSETS_DIR / "fonts"
MUSIC_DIR = ASSETS_DIR / "music"

REEL_W, REEL_H = 1080, 1920
SLIDE_W, SLIDE_H = 1080, 1350
XFADE = 0.5            # seconds of crossfade between clips
END_CARD_SECONDS = 3.6
MAX_SLIDE_BYTES = 8 * 1024 * 1024
DEFAULT_VISUAL = {"end card title": "Ready to fly Pokhara?",
                  "end card line": "Message us on WhatsApp or tap the link in bio",
                  "brand tag": "CLOUDBASE PARAGLIDING · POKHARA", "accent colour": "#FFB547"}


# ----------------------------------------------------------------- helpers
def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"{Path(cmd[0]).name} failed:\n{r.stderr[-1800:]}")
    return r.stdout.strip()


def probe_duration(path):
    return float(_run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)]))


def has_audio(path):
    return "audio" in _run([FFPROBE, "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type",
                            "-of", "csv=p=0", str(path)])


def _vis(brand):
    v = dict(DEFAULT_VISUAL)
    if brand is not None:
        v.update(brand.visual)
    return v


def _rgb(hex_colour):
    h = hex_colour.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def font(weight, size):
    for name in (f"Poppins-{weight}.ttf", "Poppins-Bold.ttf"):
        p = FONT_DIR / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    for c in (env("FONT_PATH", ""), r"C:\Windows\Fonts\arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if c and Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default(size=size)


def _wrap(draw, text, fnt, max_w):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            line = trial
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def _text(draw, xy, text, fnt, fill, anchor="la", shadow=True):
    x, y = xy
    if shadow and fnt.size >= 40:
        off = max(2, fnt.size // 28)
        draw.text((x + off, y + off + 1), text, font=fnt, fill=(0, 0, 0, 140), anchor=anchor)
    draw.text((x, y), text, font=fnt, fill=fill, anchor=anchor)


def _block(draw, text, fnt, cx, y, max_w, fill, gap=1.22, align="center", x_left=None):
    """Draws wrapped text; returns the y below the block."""
    size = fnt.size
    for line in _wrap(draw, text, fnt, max_w):
        if align == "center":
            _text(draw, (cx, y), line, fnt, fill, anchor="ma")
        else:
            _text(draw, (x_left, y), line, fnt, fill, anchor="la")
        y += int(size * gap)
    return y


def _tracked(draw, cx, y, text, fnt, fill, spacing=5):
    """Letter-spaced, centred small caps style text."""
    widths = [draw.textlength(ch, font=fnt) + spacing for ch in text]
    x = cx - sum(widths) / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += w


def _gradient(size, y0, y1, a0, a1):
    """Black layer whose opacity goes from a0 (at y0) to a1 (at y1); a1 continues below y1."""
    w, h = size
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    ramp = Image.linear_gradient("L").resize((w, max(1, y1 - y0)), Image.BILINEAR).point(lambda v: int(a0 + (a1 - a0) * v / 255))
    layer.paste(Image.new("RGBA", (w, ramp.height), (0, 0, 0, 255)), (0, y0), ramp)
    if y1 < h:
        layer.paste(Image.new("RGBA", (w, h - y1), (0, 0, 0, a1)), (0, y1))
    return layer


def _pill(draw, box, fill):
    draw.rounded_rectangle(box, radius=(box[3] - box[1]) // 2, fill=fill)


def _package_lines(brand):
    return [(p.name, f"{p.price} · {p.duration} · {p.cancellation}") for p in (brand.packages if brand else [])]


def _booking_panel(canvas, cx, top, brand, vis, accent, title_size=76, max_w=900):
    """Title, accent bar, the two flight options and a WhatsApp/bio-link pill. Returns the bottom y."""
    d = ImageDraw.Draw(canvas)
    y = _block(d, vis["end card title"], font("Bold", title_size), cx, top, max_w, (255, 255, 255, 255), 1.15)
    d.rounded_rectangle((cx - 60, y + 28, cx + 60, y + 36), radius=4, fill=accent + (255,))
    y += 74
    for name, detail in _package_lines(brand):
        y = _block(d, name, font("SemiBold", 42), cx, y, max_w, (255, 255, 255, 255), 1.2)
        y = _block(d, detail, font("Medium", 31), cx, y, max_w, accent + (255,), 1.25) + 16
    y += 30
    pill_font = font("Bold", 34)
    lines = _wrap(d, vis["end card line"], pill_font, max_w - 100)
    ph = 36 + 46 * len(lines)
    d.rounded_rectangle((cx - max_w // 2, y, cx + max_w // 2, y + ph), radius=ph // 2 if len(lines) == 1 else 36, fill=accent + (255,))
    ty = y + 18
    for line in lines:
        d.text((cx, ty), line, font=pill_font, fill=(20, 26, 34, 255), anchor="ma")
        ty += 46
    return y + ph


# ----------------------------------------------------------------- Reels
def _hook_overlay(hook, vis, accent, out):
    img = Image.new("RGBA", (REEL_W, REEL_H), (0, 0, 0, 0))
    img.alpha_composite(_top_gradient(780, 170))
    d = ImageDraw.Draw(img)
    _tracked(d, REEL_W // 2, 270, vis["brand tag"], font("SemiBold", 30), accent + (255,))
    d.rounded_rectangle((REEL_W // 2 - 50, 322, REEL_W // 2 + 50, 330), radius=4, fill=accent + (255,))
    _block(d, hook, font("Bold", 88), REEL_W // 2, 372, 900, (255, 255, 255, 255), 1.14)
    img.save(out)


def _top_gradient(height, alpha):
    layer = Image.new("RGBA", (REEL_W, REEL_H), (0, 0, 0, 0))
    ramp = Image.linear_gradient("L").transpose(Image.FLIP_TOP_BOTTOM).resize((REEL_W, height), Image.BILINEAR).point(lambda v: int(alpha * v / 255))
    layer.paste(Image.new("RGBA", (REEL_W, height), (0, 0, 0, 255)), (0, 0), ramp)
    return layer


def _end_overlay(brand, vis, accent, out):
    img = Image.new("RGBA", (REEL_W, REEL_H), (0, 0, 0, 0))
    img.alpha_composite(_gradient((REEL_W, REEL_H), 760, 1250, 0, 215))
    _booking_panel(img, REEL_W // 2, 930, brand, vis, accent)
    img.save(out)


def _prep_photo(src, out):
    img = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    img.thumbnail((3200, 3200))
    img.save(out, "JPEG", quality=95)
    return out


def make_reel(sources, hook, out_path: Path, brand=None) -> Path:
    """1080x1920 H.264/AAC MP4, ~15-30 s: graded clips (or photos) with crossfades, hook text and a booking end card."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    work = out_path.parent
    vis = _vis(brand)
    accent = _rgb(vis["accent colour"])
    sources = [Path(s) for s in sources]
    photos = sources[0].suffix.lower() in IMAGE_EXT
    n = len(sources)

    # ---- segment lengths
    if photos:
        total_target = 20.0
        seg = (total_target + (n - 1) * XFADE) / n
        lens, loops, starts = [seg] * n, [False] * n, [0.0] * n
        files = [_prep_photo(s, work / f"photo_{i}.jpg") for i, s in enumerate(sources)]
        audio_from_clip = False
    else:
        files = sources
        durs = [probe_duration(s) for s in sources]
        if n == 1:
            lens = [min(max(durs[0], 15.5), 29.5)]
            loops, starts = [durs[0] < 15.5], [0.0]
        else:
            seg = (22.0 + (n - 1) * XFADE) / n
            lens = [min(d, seg) for d in durs]
            if sum(lens) - (n - 1) * XFADE < 16.0:  # clips too short: loop them to fill the time
                lens = [seg] * n
            loops = [d < l - 0.05 for d, l in zip(durs, lens)]
            starts = [0.0 if lp else max(0.0, (d - l) * 0.3) for d, l, lp in zip(durs, lens, loops)]
        audio_from_clip = n == 1 and has_audio(sources[0])
    total = sum(lens) - (n - 1) * XFADE

    hook_secs = env_int("HOOK_SECONDS", 5)
    hook_secs = hook_secs if hook_secs > 0 else total - END_CARD_SECONDS
    hook_png, end_png = work / "hook.png", work / "endcard.png"
    _hook_overlay(hook, vis, accent, hook_png)
    _end_overlay(brand, vis, accent, end_png)

    # ---- inputs
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
    for f, l, lp, st in zip(files, lens, loops, starts):
        if photos:
            cmd += ["-i", str(f)]
        elif lp:
            cmd += ["-stream_loop", "-1", "-t", f"{l:.2f}", "-i", str(f)]
        else:
            cmd += ["-ss", f"{st:.2f}", "-t", f"{l:.2f}", "-i", str(f)]
    idx = n
    logo_idx = None
    if LOGO.exists():
        cmd += ["-i", str(LOGO)]
        logo_idx, idx = idx, idx + 1
    cmd += ["-loop", "1", "-t", f"{hook_secs + 0.4:.2f}", "-i", str(hook_png)]
    hook_idx, idx = idx, idx + 1
    cmd += ["-loop", "1", "-t", f"{END_CARD_SECONDS + 0.5:.2f}", "-i", str(end_png)]
    end_idx, idx = idx, idx + 1
    music = sorted(p for p in MUSIC_DIR.glob("*") if p.suffix.lower() in {".mp3", ".m4a", ".wav", ".aac", ".ogg"}) if MUSIC_DIR.exists() else []
    music_idx = silent_idx = None
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(random.choice(music))]
        music_idx, idx = idx, idx + 1
    elif not audio_from_clip:
        cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
        silent_idx, idx = idx, idx + 1

    # ---- video filters
    parts = []
    for i in range(n):
        if photos:
            frames = int(lens[i] * 30)
            zoom = ("min(zoom+0.0007,1.15)" if i % 2 == 0 else "if(lte(on,1),1.15,max(zoom-0.0007,1.0))")
            parts.append(f"[{i}:v]scale={REEL_W*2}:{REEL_H*2}:force_original_aspect_ratio=increase,crop={REEL_W*2}:{REEL_H*2},"
                         f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={REEL_W}x{REEL_H}:fps=30,"
                         f"setsar=1,format=yuv420p[s{i}]")
        else:
            parts.append(f"[{i}:v]scale={REEL_W}:{REEL_H}:force_original_aspect_ratio=increase,crop={REEL_W}:{REEL_H},"
                         f"setsar=1,fps=30,format=yuv420p,setpts=PTS-STARTPTS[s{i}]")
    cur, cur_len = "s0", lens[0]
    for k in range(1, n):
        parts.append(f"[{cur}][s{k}]xfade=transition=fade:duration={XFADE}:offset={cur_len - XFADE:.3f}[x{k}]")
        cur, cur_len = f"x{k}", cur_len + lens[k] - XFADE
    # colour grade: contrast, richer colour, crisp detail, soft vignette
    parts.append(f"[{cur}]eq=contrast=1.07:saturation=1.22:brightness=0.015:gamma=0.97,"
                 f"unsharp=5:5:0.5:5:5:0.0,vignette=PI/4,format=yuv420p[g]")
    last = "g"
    if logo_idx is not None:
        parts.append(f"[{logo_idx}:v]scale=170:-1,format=rgba,colorchannelmixer=aa=0.7[lg]")
        parts.append(f"[{last}][lg]overlay=48:H-h-330[v1]")
        last = "v1"
    parts.append(f"[{hook_idx}:v]format=rgba,fade=t=in:st=0:d=0.5:alpha=1,fade=t=out:st={hook_secs - 0.2:.2f}:d=0.5:alpha=1,setpts=PTS+0.3/TB[hk]")
    parts.append(f"[{last}][hk]overlay=0:0:eof_action=pass[v2]")
    end_start = total - END_CARD_SECONDS
    parts.append(f"[{end_idx}:v]format=rgba,fade=t=in:st=0:d=0.6:alpha=1,setpts=PTS+{end_start:.2f}/TB[en]")
    parts.append(f"[v2][en]overlay=0:0:eof_action=repeat,format=yuv420p[v]")

    # ---- audio
    if music_idx is not None:
        parts.append(f"[{music_idx}:a]atrim=0:{total:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=1,"
                     f"afade=t=out:st={total - 1.5:.2f}:d=1.5,aformat=sample_rates=44100:channel_layouts=stereo[a]")
        amap = "[a]"
    elif silent_idx is not None:
        amap = f"{silent_idx}:a"
    else:
        amap = "0:a:0"

    cmd += ["-filter_complex", ";".join(parts), "-map", "[v]", "-map", amap, "-t", f"{total:.2f}",
            "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "19",
            "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", str(out_path)]
    _run(cmd)
    for tmp in (hook_png, end_png, *(work / f"photo_{i}.jpg" for i in range(n))):
        tmp.unlink(missing_ok=True)

    final = probe_duration(out_path)
    if not (15.0 <= final <= 30.0):
        raise RuntimeError(f"Reel length came out as {final:.1f}s (needs 15-30s).")
    return out_path


def make_thumb(video: Path, out_path: Path):
    _run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-ss", "1.2", "-i", str(video),
          "-frames:v", "1", "-vf", "scale=360:-2", str(out_path)])
    return out_path


# ----------------------------------------------------------------- Carousel
def _enhance(img):
    img = ImageOps.autocontrast(img, cutoff=0.4)
    img = ImageEnhance.Color(img).enhance(1.18)
    img = ImageEnhance.Contrast(img).enhance(1.05)
    return ImageEnhance.Sharpness(img).enhance(1.25)


def _logo(img):
    if not LOGO.exists():
        return img
    logo = Image.open(LOGO).convert("RGBA")
    w = 150
    logo = logo.resize((w, int(logo.height * w / logo.width)), Image.LANCZOS)
    logo.putalpha(logo.getchannel("A").point(lambda a: int(a * 0.75)))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    layer.paste(logo, (SLIDE_W - w - 40, 40), logo)
    return Image.alpha_composite(img, layer)


def _dots(img, i, n, accent):
    d = ImageDraw.Draw(img)
    r, gap = 7, 26
    x0 = SLIDE_W // 2 - (n - 1) * gap // 2
    for k in range(n):
        c = accent + (255,) if k == i else (255, 255, 255, 150)
        d.ellipse((x0 + k * gap - r, 1296 - r, x0 + k * gap + r, 1296 + r), fill=c)


def _cover(img, hook, vis, accent):
    img.alpha_composite(_gradient((SLIDE_W, SLIDE_H), 650, 1350, 0, 215))
    d = ImageDraw.Draw(img)
    _tracked(d, SLIDE_W // 2, 820, vis["brand tag"], font("SemiBold", 28), accent + (255,))
    d.rounded_rectangle((SLIDE_W // 2 - 50, 868, SLIDE_W // 2 + 50, 876), radius=4, fill=accent + (255,))
    _block(d, hook, font("Bold", 80), SLIDE_W // 2, 910, 900, (255, 255, 255, 255), 1.14)
    f = font("Medium", 30)
    pill = (SLIDE_W - 250, 1236, SLIDE_W - 40, 1286)
    d.rounded_rectangle(pill, radius=25, fill=(0, 0, 0, 120))
    cy = (pill[1] + pill[3]) // 2
    d.text((pill[0] + 38, cy), "Swipe", font=f, fill=(255, 255, 255, 255), anchor="lm")
    ax = pill[2] - 42
    d.line([(ax - 8, cy - 11), (ax + 6, cy), (ax - 8, cy + 11)], fill=accent + (255,), width=5, joint="curve")


def _booking_slide(img, brand, vis, accent):
    img.alpha_composite(Image.new("RGBA", img.size, (0, 0, 0, 120)))
    img.alpha_composite(_gradient((SLIDE_W, SLIDE_H), 200, 900, 0, 120))
    _booking_panel(img, SLIDE_W // 2, 300, brand, vis, accent, title_size=72)


def make_carousel(photos, hook, out_dir: Path, brand=None):
    """1080x1350 (4:5) JPEG slides, each under 8 MB: cover, graded photo slides, and a booking slide last."""
    out_dir.mkdir(parents=True, exist_ok=True)
    vis = _vis(brand)
    accent = _rgb(vis["accent colour"])
    n = len(photos)
    paths = []
    for i, src in enumerate(photos):
        img = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        img = ImageOps.fit(img, (SLIDE_W, SLIDE_H), Image.LANCZOS, centering=(0.5, 0.45))
        img = _enhance(img).convert("RGBA")
        if i == 0:
            _cover(img, hook, vis, accent)
        elif i == n - 1:
            _booking_slide(img, brand, vis, accent)
        else:
            img.alpha_composite(_gradient((SLIDE_W, SLIDE_H), 1000, 1350, 0, 110))
        _dots(img, i, n, accent)
        img = _logo(img).convert("RGB")
        out = out_dir / f"slide_{i + 1:02d}.jpg"
        quality = 93
        while True:
            img.save(out, "JPEG", quality=quality, optimize=True, progressive=True)
            if out.stat().st_size < MAX_SLIDE_BYTES or quality <= 60:
                break
            quality -= 5
        if out.stat().st_size >= MAX_SLIDE_BYTES:
            raise RuntimeError(f"{out.name} is still over 8 MB.")
        paths.append(out)
    return paths
