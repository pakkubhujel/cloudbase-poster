# Cloudbase Paragliding Nepal — Instagram Brand Rules

> This file is the single source of truth for brand facts, pricing, safety wording and the booking CTA.
> The Python scripts READ it on every run. To change a price, slogan or template, edit it here — not in the code.
> Keep the `##` / `###` headings and the `- ` bullet format, because the scripts parse them.

## Brand Rules
- Include 1–2 proof points in every post.
- Never invent live wind speeds, guaranteed cloudbase heights, or unverified discounts.
- Never guarantee a flight. Flights are always weather-permitting.
- Only use the prices and durations listed under "Packages".

## Proof Points
- Tandem flights over the Pokhara Valley from Sarangkot, with Phewa Lake & Annapurna views
- CAAN-regulated pilots
- Weather-checked launch windows
- Hassle-free Lakeside pickup
- Clear pilot briefing before every launch

## Packages
<!-- Format: Name | Price | Duration | Cancellation -->
- Classic Himalayan Cruise | $80/adult | 2–3 hours total | Free cancellation
- Annapurna & Historical Ridge Cross-Country | $130/adult | 45–60+ min flight, ~3 hours total | Free cancellation

## Approved Slogans
- Rise Above Pokhara. Fly With Cloudbase.
- Where Sarangkot Meets the Sky.
- Calm Hands. Wide Horizons. Pokhara From Above.
- Your First Step Off Sarangkot, Our Everyday Craft.
- Clear Briefings. Smooth Launches. Unforgettable Views.

## On-screen Hooks
Short text burned into the first seconds of a Reel (and onto carousel slide 1).
A file `raw/<same-name>.txt` next to a clip/photo overrides this: line 1 = on-screen hook, line 2 (optional) = caption line.
- Sarangkot takeoff. Pokhara below.
- Phewa Lake from the sky
- Your first step off Sarangkot
- Pokhara Valley, from above
- Lift off. Look down.

## Caption Lines
1–2 line openers for the caption. No weather claims, no guarantees.
- Lift off from Sarangkot and watch Phewa Lake open up beneath you.
- Pokhara Valley looks different from above. Come and see it for yourself.
- One run off Sarangkot, one wide view over Lakeside and the lake.
- A tandem flight with a briefed, CAAN-regulated pilot beside you the whole way.
- Planning your Pokhara days? Add a tandem flight over the valley.

## Hashtags
First 4 are always used; 3 more are picked at random (7 total, never above 8).
- #Pokhara
- #Sarangkot
- #ParaglidingPokhara
- #ParaglidingNepal
- #PhewaLake
- #Annapurna
- #VisitNepal
- #LakesidePokhara
- #TandemParagliding
- #PokharaNepal

## Caption Line Decor Rules
- Wrap the slogan between thin ornamental dividers using simple Unicode lines (safe on Instagram iOS and Android).
- Keep spacing airy: 1–2 short lines per block, max 5–8 hashtags at the bottom.
- Always end the caption body with the WhatsApp / bio-link booking line.
- Placeholders used below: {slogan} {caption_line} {proof} {package_line} {cancel_line}

### Morning Template (8:00 AM Action Reel)
```
━━━━━━━━━━ ✦ ━━━━━━━━━━
{slogan}
━━━━━━━━━━ ✦ ━━━━━━━━━━

{caption_line}

── Why Fly Cloudbase ──
◇ {proof}
◇ {package_line}

────────────────────────
Message us on WhatsApp or tap the bio link for weather-permitting slots.
```

### Evening Template (7:00 PM 4:5 Carousel or Guest Story)
```
─────── ◈ ───────
{slogan}
─────── ◈ ───────

{caption_line}

── Why Fly Cloudbase ──
◇ {proof}
◇ {cancel_line}

────────────────────────
Planning Pokhara tomorrow? DM or message on WhatsApp to reserve.
```
