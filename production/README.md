# Aqeeq: "Dubai in one take" (30 s, 16:9)

One unbroken camera move through Dubai, led by a **brand-red growth arrow**: a chart line with a
notched arrowhead. Each landmark carries one service, and the film ends on an ad blimp carrying the
Aqeeq message. The rough 3D version (greybox) is built in Blender from code, then restyled to
realistic footage with an AI video model.

**Brand rules**
- The only saturated colour is **Aqeeq red `#E31E24`**: the arrow, badges, pins, bars, the air taxi's stripe.
- Everything else is neutral: city in light stone/grey, UI cards white `#FFFFFF` or ink `#2B2A29`, sky warm off-white `#F8F7F5`.
- Platforms are suggested by shapes (search bar, play button, map pin), never by their logos. The air taxi is generic: no manufacturer branding.
- **Landscape 16:9 master (1920×1080, 24 fps)** for the website and YouTube; a 9:16 reframe for Reels later.

## Timeline

| Time | Frames | Location | Service | Arrow and camera | On screen |
|---|---|---|---|---|---|
| 0–6.5 s | 1–158 | Sheikh Zayed Road → Burj Khalifa | SEO / performance | Climbs the road in one smooth, steady rise, wraps the tower once, then leaves over the spire in a wide, gentle arc. The camera chases, then circles outside the tower | Search bar "marketing agency dubai" + **#1**, **+248% REACH**, rooftop bar chart, map pin, Aqeeq mark on a tower crown, NEW LEAD, ROAS 6.2x |
| 6–9 s | 140–210 | Dubai Frame | Branding | Dives from above the spire and threads **straight through the Frame**; the camera follows right behind | Colour swatches (red / ink / white) in the opening, an "Aa" type card, a BRAND KIT chip |
| 9–16 s | 210–380 | Beach → Burj Al Arab | Social media | Skims the sea and loops the sail once; the camera orbits outside | Hearts rising, +12K FOLLOWERS, "Love this!", a phone-shaped reel card on the water |
| 16–23 s | 380–560 | Sky over the sea, Dubai Marina on the left | Ads / videography | Climbs and flies wingtip-to-wingtip with a **new eVTOL air taxi**, which peels off ahead | SPONSORED, CPC -38%, REC |
| 23–30 s | 560–720 | Ad blimp | Aqeeq end card | Sweeps in **underneath** the blimp, an underline below the hull that never crosses the message; the camera settles side-on | **"SEEN. CLICKED. / SOLD."** in LED dots, Aqeeq mark on the tail fin. Hold for the logo and contact details in the edit |

## Files

- `dubai_one_take.py`: builds the whole 30 s scene in Blender from code.
- `dubai_one_take.blend`: the built scene. Open it in Blender 4.x to adjust by hand.
- `dubai_one_take_preview.mp4`: the greybox render, 960×540.

```bash
blender -b -P production/dubai_one_take.py -- --render-full
```

## From greybox to realistic video (AI)

1. **Render the greybox** at full size (`--render-full`, 1920×1080).
2. **Cut it into clips of about 5 s at the fast moments**:
   - 0–6 s Burj Khalifa
   - 6–9 s Frame
   - 9–16 s Burj Al Arab (two clips)
   - 16–23 s air taxi (two clips)
   - 23–30 s blimp
3. **Prepare reference images** on plain white backgrounds:
   - Burj Khalifa, the Dubai Frame and Burj Al Arab at golden hour
   - a glossy red 3D arrow (`#E31E24`)
   - frosted-white UI cards
   - a white eVTOL air taxi with a red stripe
   - a white blimp with a black LED dot-matrix panel
   - the Aqeeq mark
4. **Restyle each clip** with a video-to-video model that takes reference images: Seedance, Runway, Kling or Luma. Check which handles motion control best when you start.
   - Keep **structure / motion strength high** so the camera path, arrow, cards and blimp text stay exactly where Blender put them.
   - Prompt (adapt per clip):
     > Photorealistic FPV drone shot through Dubai at golden hour. A glossy, glowing brand-red (#E31E24) 3D arrow streaks ahead, leaving a smooth red trail. Floating frosted-white UI cards with red accents. Clean, premium, minimal, cinematic, warm light. Keep the camera motion, the arrow, every card and all text exactly as in the input video. No extra logos, no extra text.
   - For the blimp clip, also say: "Keep the LED dot-matrix text exactly: SEEN. CLICKED. / SOLD." AI often garbles text. If it does, keep the Blender text layer and composite it over the AI footage.
5. **Edit**: join the clips at the motion beats, add whooshes and sound design, and finish on the blimp with the Aqeeq logo, phone number and email. For a "how it's made" post, stack the greybox under the AI result.
6. **Post** with the platform's AI-content label switched on.
