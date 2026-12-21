# page-engine

Code for my faceless AI / tech / money page on TikTok and Instagram. The daily scheduled task clones this repo so every post uses the same characters, voices and styles.

## Setup (fresh session)

```bash
bash setup.sh      # ~5-10 min on CPU: Python packages, CPU PyTorch, Chatterbox, Kokoro models, voice reference clips
```

Needs network access to PyPI, download.pytorch.org, github.com and huggingface.co.

## What's in here

| Folder | What it does |
|---|---|
| `voices/voice.py` | Free open-source voices. Kokoro makes British reference clips for **narrator** (George), **dave** (Lewis) and **priya** (Emma); Chatterbox Turbo speaks each line in that voice; faster-whisper checks every line and regenerates it if it comes out wrong. |
| `episodes/episode.py` | **Dave and Priya** episode renderer: cartoon characters, pub set, lip-sync, blinks, gestures, sitcom camera cuts, pop-up number cards, captions, title and end cards, pub murmur. Driven by an episode JSON file. |
| `episodes/example_santa_rally.json` | First episode ("Dave discovers the Santa rally"), use as a template. |
| `voices/lipsync.py` | **Rhubarb Lip Sync** mouth shapes (A-H, X: proper cartoon mouths for each sound) and **word timings** from faster-whisper, cached next to each line's wav. Used automatically by episodes. |
| `explainer/manim_explainer.py` | **Main explainer engine.** Smooth Manim animations (word reveals, counting numbers, growing bars, comparison cards, numbered steps, end question) at 1080x1920 with the narrator voice. Driven by a spec JSON; see `example_titanium.json`. |
| `explainer/engine.py` | Older Pillow kinetic-text engine; fallback if Manim won't install (`example_videos.py` shows two). |
| `slides/render.py` | Carousel slide renderer (`example_make.py` shows three posts). Built for the Monday "Midnight" look; adapt colours/fonts for other days. |

## Making a standard explainer video (Manim)

1. Copy `explainer/example_titanium.json`. Set `theme` (bg, fg, accent, muted, font, body_font, number_font) to the day's look.
2. Write 5-8 `scenes`, each with `say` (narrator line, emotion tags allowed) and a scene type: `hook`, `number`, `bars`, `compare`, `steps`, `text` or `question` (fields listed at the top of `manim_explainer.py`). Use `*asterisks*` for accent words.
3. `python explainer/manim_explainer.py my_video.json "My video.mp4"`. Voices are generated and Whisper-checked into `my_video_vo/`. Scene lengths follow the voice.

## Making a Dave and Priya episode

1. Copy `episodes/example_santa_rally.json` and write the new episode:
   - `title`: two short lines for the 2-second title card, e.g. `["Wednesday night.", "Down the pub."]`
   - `accent`: that day's accent colour (Mon `#D4FF3A`, Tue `#E63B2E`, Wed any bright colour, Thu `#FF7A1A`, Fri `#39FF88`, Sat `#FFD43B`, Sun `#E0A100`)
   - `lines`: 10-14 lines, each `{"who": "dave"|"priya", "say": "...", "caption": "...", "popup": null|{...}}`
     - `say` is what's spoken. Start with one emotion tag where it fits: `[happy] [sarcastic] [dramatic] [surprised] [chuckle] [sigh] [groan] [laugh] [whispering] [gasp]`. Write numbers as spoken ("the S and P 500", "zero point seven percent"). No ALL-CAPS words. Give very short lines a few extra words of context.
     - `caption` is the on-screen text; wrap key words in `*asterisks*` to colour them with the accent.
     - `popup` (optional, 1-3 per episode) shows on a wide shot:
       - `{"type": "tiles", "label": "...", "count": 4, "icon": "up"|"down", "caption": "..."}`
       - `{"type": "bars", "label": "...", "bars": [{"label": "...", "value": "...", "frac": 0-1, "color": "#hex"}]}`
       - `{"type": "calendar", "label": "...", "days": [["DEC", "24"], ...], "caption": "..."}`
       - `{"type": "number", "label": "...", "number": 140, "prefix": "", "suffix": "+", "caption": "..."}`
   - `end`: `{"big": ["line 1", "line 2 (accent)"], "sub": "Comment below", "disclaimer": "Not financial advice. For information only." or null}`
2. Check a few frames: `python episodes/episode.py my_episode.json stills --stills 3 15 30`
3. Render: `python episodes/episode.py my_episode.json "My episode.mp4"` (voices are generated and Whisper-checked into `my_episode_vo/` first; delete a line's wav, plus its `.mouth.json` and `.words.json`, to regenerate it).

Mouths are driven by Rhubarb Lip Sync and the captions highlight each word as it's spoken (the `caption` field is only used if word timings fail). Both fall back automatically if something breaks.

### The characters (keep them consistent)
- **Dave**: over-excited, gullible, always about to get rich or have his life changed by a gadget. Lovable. Mustard hoodie, spiky brown hair, sits left.
- **Priya**: dry, sharp, actually understands money and tech, deadpan, gets the best line, eats Dave's chips. Teal top, long black hair, sits right.
- If money comes up, Priya makes clear she's not giving financial advice (as a joke is fine) and the end card carries the disclaimer. Every fact Priya states must be verified.
