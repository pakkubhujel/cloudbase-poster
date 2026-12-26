"""Reads brand facts, pricing, safety rules and caption templates from CLAUDE.md."""
import re
from dataclasses import dataclass, field

from config import BRAND_FILE


@dataclass
class Package:
    name: str
    price: str
    duration: str
    cancellation: str


@dataclass
class Brand:
    rules: list = field(default_factory=list)
    proofs: list = field(default_factory=list)
    packages: list = field(default_factory=list)
    slogans: list = field(default_factory=list)
    onscreen_hooks: list = field(default_factory=list)
    caption_lines: list = field(default_factory=list)
    hashtags: list = field(default_factory=list)
    cta_lines: list = field(default_factory=list)
    visual: dict = field(default_factory=dict)
    morning_template: str = ""
    evening_template: str = ""


def _sections(text):
    sections, current, fence = {}, None, False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            fence = not fence
            if current is not None:
                sections[current].append(line)
            continue
        if not fence:
            m = re.match(r"^#{2,3}\s+(.+?)\s*$", line)
            if m:
                current = m.group(1)
                sections[current] = []
                continue
        if current is not None:
            sections[current].append(line)
    return sections


def _find(sections, prefix):
    for title, lines in sections.items():
        if title.lower().startswith(prefix.lower()):
            return lines
    raise SystemExit(f'CLAUDE.md is missing the section "{prefix}".')


def _bullets(lines):
    return [l.strip()[2:].strip() for l in lines if l.strip().startswith("- ")]


def _code(lines):
    inside, out = False, []
    for l in lines:
        if l.strip().startswith("```"):
            if inside:
                break
            inside = True
            continue
        if inside:
            out.append(l)
    return "\n".join(out).strip("\n")


def load_brand():
    if not BRAND_FILE.exists():
        raise SystemExit(f"CLAUDE.md not found at {BRAND_FILE}")
    s = _sections(BRAND_FILE.read_text(encoding="utf-8"))
    brand = Brand(
        rules=_bullets(_find(s, "Brand Rules")),
        proofs=_bullets(_find(s, "Proof Points")),
        slogans=_bullets(_find(s, "Approved Slogans")),
        onscreen_hooks=_bullets(_find(s, "On-screen Hooks")),
        caption_lines=_bullets(_find(s, "Caption Lines")),
        hashtags=_bullets(_find(s, "Hashtags")),
        cta_lines=_bullets(_find(s, "Booking CTA Lines")),
        morning_template=_code(_find(s, "Morning Template")),
        evening_template=_code(_find(s, "Evening Template")),
    )
    for row in _bullets(_find(s, "Visual Text")):
        name, _, value = row.partition(":")
        brand.visual[name.strip().lower()] = value.strip()
    for row in _bullets(_find(s, "Packages")):
        parts = [p.strip() for p in row.split("|")]
        if len(parts) != 4:
            raise SystemExit(f'Package line needs 4 parts separated by "|": {row}')
        brand.packages.append(Package(*parts))
    for name in ("proofs", "packages", "slogans", "onscreen_hooks", "caption_lines", "hashtags", "cta_lines"):
        if not getattr(brand, name):
            raise SystemExit(f"CLAUDE.md section for '{name}' is empty.")
    if not brand.morning_template or not brand.evening_template:
        raise SystemExit("CLAUDE.md needs both a Morning Template and an Evening Template code block.")
    return brand
