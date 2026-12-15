# Aqeeq: "Dubai in one take"

A single unbroken camera move through Dubai, led by a **brand-red growth arrow**: a chart line that
climbs, dips and climbs again. It reads instantly as "results". It drives through each landmark, and
each landmark carries one service. Everything is greybox in Blender first, then restyled to realistic
footage with an AI video model.

**Brand rules for every scene**
- The only saturated colour is **Aqeeq red `#E31E24`**: the arrow, badges, pins, bars, play buttons.
- Everything else is neutral: city in light stone/grey, UI cards in white `#FFFFFF` or ink `#2B2A29`, sky warm off-white `#F8F7F5`.
- No other brand colours (no Google blue, no Instagram gradient). Platforms are suggested by shapes (search bar, play button, map pin), never logos.
- **Landscape 16:9 master (1920×1080, 24 fps)** for the website and YouTube. Reels/TikTok get a 9:16 reframe later.

## Scenes

| # | Landmark | Service | Arrow action | Marketing UI on screen | Length |
|---|---|---|---|---|---|
| 1 | Burj Khalifa | SEO + Performance | Rises up Sheikh Zayed Road like a chart line, spirals up the tower, fires out over the spire | Search bar "marketing agency dubai" + **#1** badge, **+248% REACH** chip, video card, rooftop bar chart, map pin, cards orbiting the tower (NEW LEAD, ROAS 6.2x, 12.4K), Aqeeq mark crowning a tower | 12 s |
| 2 | Dubai Frame | Branding | Dives and threads straight **through the Frame** | Brand-guideline cards (logo, colour swatches, type specimen) floating inside the frame opening | ~8 s |
| 3 | Burj Al Arab | Social media | Skims the sea, loops around the sail | Like/comment/share bubbles rising like spray, a phone-shaped reel card on the water | ~8 s |
| 4 | Desert | Google Ads / Videography | Carves a red trail across the dunes like a sandboard | Ad cards on the dunes, a camera rig and clapper, ends on the Aqeeq end card | ~8 s |

## Scene 1: shot list (frames at 24 fps)

| Frames | Time | Camera | What happens |
|---|---|---|---|
| 1–40 | 0.0–1.7 s | Low FPV chase, 24 m up, off to the right of the arrow, down Sheikh Zayed Road | The red arrow (a notched arrowhead on a thick line, always turned to camera) draws itself out of the road; lane lines rush past. Search bar with **#1** badge pops in on the left |
| 40–100 | 1.7–4.2 s | Chase continues, arrow climbs-dips-climbs | **+248% REACH** chip pops on the right, the video card pops on the left, the Aqeeq mark sits on a tower crown. Burj Khalifa rises ahead |
| 100–130 | 4.2–5.4 s | Peels off the road towards the tower | Bar chart and map pin on the rooftops below |
| 130–205 | 5.4–8.5 s | Orbits outside the tower, looking in at it | The red line wraps Burj Khalifa; NEW LEAD, ROAS 6.2x and 12.4K cards orbit with it |
| 205–236 | 8.5–9.8 s | Tilts up with the arrow | The arrow fires out above the spire, pointing north (towards the Frame) |
| 226–288 | 9.4–12 s | Smooth pull-back to a wide reveal | The whole red spiral around Burj Khalifa reads as one growth line. Hold, then hand off to scene 2 |

## Files

- `scene01_burj_khalifa.py`: builds the whole scene in Blender from code (city, Burj Khalifa, arrow, UI, camera).
- `scene01_burj_khalifa.blend`: the built scene. Open it in Blender 4.x to tweak.
- `scene01_preview.mp4`: the greybox render, 960×540. This is what goes into the AI video tool.

Re-build or render:

```bash
blender -b -P production/scene01_burj_khalifa.py -- --save
```

```bash
blender -b -P production/scene01_burj_khalifa.py -- --render-full
```

## From greybox to realistic video (AI)

1. **Render the greybox** at full size (`--render-full`, 1920×1080).
2. **Cut it into 4–5 s segments** at fast-motion moments (frames 1–100, 100–205, 205–288). AI models hold up best on short clips.
3. **Prepare reference images** on plain white backgrounds:
   - Burj Khalifa at golden hour
   - Sheikh Zayed Road
   - a glossy red 3D arrow (`#E31E24`)
   - white glass UI cards
   - the Aqeeq mark
4. **Restyle each segment** with a video-to-video model that accepts reference images. Seedance (as in the reference reel), Runway, Kling and Luma all offer this. Check which handles motion control best when you start.
   - Keep the **structure / motion strength high** so the camera path and arrow stay exactly as in Blender.
   - Prompt (adapt per segment):
     > Photorealistic FPV drone shot through Downtown Dubai at golden hour, Sheikh Zayed Road and Burj Khalifa, glass towers with warm reflections. A glossy, glowing brand-red (#E31E24) 3D arrow streaks through the scene leaving a smooth red trail. Floating frosted-glass white UI cards with red accents. Clean, premium, minimal, cinematic. Keep the camera motion, the arrow and every card exactly where they are in the input video. No text changes, no extra logos.
5. **Edit**: join the segments, add whooshes and sound design, and the Aqeeq end card. For the "how it's made" post, stack the greybox under the AI result, as in the reference reel.
6. **Post** with the platform's AI-content label switched on.
