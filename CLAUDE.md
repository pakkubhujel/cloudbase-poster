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
- Classic Himalayan Cruise | $60/adult | 20–30 min flight, 2–3 hours total | Free cancellation
- Annapurna & Historical Ridge Cross-Country | $90/adult | 35–55 min flight, ~3 hours total | Free cancellation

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
1–2 short lines that open the caption: a hook plus a reason to book. No weather claims, no guarantees, no invented scarcity, discounts or reviews.
- Ever wondered what Pokhara looks like from the sky? Your seat is a tandem flight away.
- Step off Sarangkot and Phewa Lake opens up beneath you. This is the view people travel here for.
- You don't need any experience. A briefed, CAAN-regulated pilot flies, you enjoy the view.
- One flight, a whole new view of Pokhara Valley. Add it to your Pokhara plan.
- Planning your Pokhara days? A tandem flight over the lake and the Annapurna range is the one thing to book first.
- Your best Pokhara photo is waiting up here. Come and take it.
- Solo traveller, couple, family or friends: there is a seat for your group in the sky.
- We take care of the pickup from Lakeside. You just bring the smile.
- From the first briefing to the landing, you are guided at every step.
- Short on time? The Classic Himalayan Cruise fits neatly into one Pokhara morning.
- Want a longer flight? The Annapurna & Historical Ridge Cross-Country gives you more time in the air.
- Save this for your Pokhara trip, then message us your dates.

## Booking CTA Lines
Final booking line of the caption (rotated). Every line must point to WhatsApp or the bio link.
- Message us on WhatsApp or tap the bio link for weather-permitting slots.
- Send us your dates on WhatsApp or use the bio link to reserve a weather-permitting slot.
- Ready to fly? Tap the bio link or message us on WhatsApp.
- Tell us your dates on WhatsApp, or reserve through the bio link.

## Visual Text
Words and colours used inside the Reels and carousel slides. Format: name: value
- End card title: Ready to fly Pokhara?
- End card line: Message us on WhatsApp or tap the link in bio
- Brand tag: CLOUDBASE PARAGLIDING · POKHARA
- Accent colour: #FFB547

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
- Placeholders used below: {slogan} {caption_line} {proof} {package_line} {cancel_line} {cta}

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
{cta}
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
{cta}
```
