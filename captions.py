"""Builds captions from the CLAUDE.md templates. No AI, no invented facts."""
import random

from brand import Brand
from config import env

MAX_CAPTION = 2200
MAX_HASHTAGS = 8


def build_caption(brand: Brand, kind: str, caption_line: str = None) -> str:
    """kind = 'reel' (morning template) or 'carousel' (evening template)."""
    template = brand.morning_template if kind == "reel" else brand.evening_template
    pkg = random.choice(brand.packages)
    fields = {
        "{slogan}": random.choice(brand.slogans),
        "{caption_line}": caption_line or random.choice(brand.caption_lines),
        "{proof}": random.choice(brand.proofs),
        "{package_line}": f"{pkg.name}: {pkg.price} · {pkg.duration} · {pkg.cancellation}",
        "{cancel_line}": f"{pkg.name}: {pkg.cancellation} · {pkg.duration}",
        "{cta}": random.choice(brand.cta_lines),
    }
    body = template
    for key, value in fields.items():
        body = body.replace(key, value)
    if "{" in body:
        raise SystemExit("A template placeholder in CLAUDE.md was not recognised: check the { } names.")

    link = env("WHATSAPP_LINK", "")
    if link:
        body += f"\nWhatsApp: {link}"

    core, rest = brand.hashtags[:4], brand.hashtags[4:]
    tags = core + random.sample(rest, k=min(3, len(rest)))
    tags = tags[:MAX_HASHTAGS]
    caption = body + "\n\n" + " ".join(tags)
    if len(caption) > MAX_CAPTION:
        raise SystemExit(f"Caption is {len(caption)} characters; Instagram allows {MAX_CAPTION}.")
    return caption
