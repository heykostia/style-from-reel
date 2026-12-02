---
name: style-from-reel
description: Turn one reference video (a Reel, TikTok, Short or YouTube clip) into a reusable editing recipe, STYLE.md - layouts, cut pace, captions, graphics, motion, colors, sound and structure - then use that recipe to edit your own footage. Use when the user gives a video link or file and asks to copy, clone, analyze or learn its editing style, or says "make a style from this reel". Keeps only the recipe, never the footage, music, faces or words.
---

# style-from-reel

Turn one reference video into `STYLE.md`: an editing recipe you can apply to your own footage. You copy **how** it is edited, never **what** is in it.

## Ground rules (always)
- Keep only the recipe. Never reuse the reference's footage, music, logos, faces, names or wording in the user's video.
- Name a style after its **look** (two words, for example `paper-coral`, `sky-popout`, `neon-grid`). Never put a creator's or channel's name in folder names, file names or notes. The source URL may appear once, inside `analysis.md`.
- One video at a time. Download only a URL the user gave in this conversation. Never search for or batch-download videos.
- Downloading someone else's video may break the platform's terms. Say so once if the user seems unaware, and offer to use a file they already have. The clip is for study only and gets deleted at the end.
- Ask before deleting anything. Never overwrite an existing style folder; pick a new name or ask.

## Requirements
- `ffmpeg` and `ffprobe` on PATH (required).
- Python 3.9+ (required, standard library only).
- `yt-dlp` on PATH (only to download from a link).
- `faster-whisper` Python package (optional, adds a transcript and speech pace).

Check first: `ffmpeg -version`, `ffprobe -version`, `python --version` (or `python3`). If something is missing, tell the user the one install command for their system and stop until it is installed:
- Windows: `winget install Gyan.FFmpeg`, `winget install yt-dlp.yt-dlp`
- macOS: `brew install ffmpeg yt-dlp`
- Linux: `sudo apt install ffmpeg` and `python3 -m pip install -U yt-dlp`
- Transcript (any system): `python -m pip install faster-whisper`

## Step 1: get the clip
Make the folder `styles/<look-name>/` in the current project. If the look name is not clear yet, use `styles/new-style/` and rename it after Step 3.

From a file the user has: copy it to `styles/<look-name>/clip.<ext>` (do not move the original).

From a link:
```
yt-dlp --no-playlist -f "bv*[height<=1080]+ba/b[height<=1080]" --merge-output-format mp4 -o "styles/<look-name>/clip.%(ext)s" "<url>"
```
No cookies, no logins. If it fails with an extractor error, suggest `yt-dlp -U` (or the system's upgrade command) and retry once. Private or login-only videos: ask the user to save the file themselves.

## Step 2: measure it
Run the helper script that ships with this skill (it sits in `scripts/` next to this file):
```
python "<this skill folder>/scripts/analyze.py" "styles/<look-name>/clip.mp4" --out "styles/<look-name>/work"
```
Options: `--threshold 0.2` (cut sensitivity: lower finds more cuts, higher if flashes count as cuts). Jump cuts between two near-identical shots can be missed: check the contact sheets and say the cut count is a lower bound. `--whisper small` (model for the transcript; `--whisper none` to skip), `--every 2` (seconds between contact-sheet frames).

It writes into `work/`:
- `metrics.json`: size, fps, duration, cut times, shot lengths (average, median, shortest, longest), cuts per 10 s, loudness (LUFS) and true peak, speech pace if transcribed.
- `sheets/sheet_01.jpg ...`: contact sheets, one frame every `--every` seconds, in order.
- `shots/shot_001_<time>.jpg ...`: one frame from the middle of each shot.
- `transcript.json` and `transcript.txt` if faster-whisper is installed.

## Step 3: look at it
Read every contact sheet, then the shot frames. For moments that need a closer look (a transition, a card animation, a caption reveal), pull frames around that time:
```
ffmpeg -ss <seconds> -i "<clip>" -t 1 -vf "fps=10,scale=360:-1,tile=5x2" -frames:v 1 "styles/<look-name>/work/zoom_<seconds>.jpg"
```
Work out, with times as evidence:
1. **Layouts**: the distinct screen arrangements (face full, split, face in a box, graphic full, screen recording). Rough share of time for each, and when each one is used (hook, explanation, numbers, call to action).
2. **Pacing**: shot length numbers from `metrics.json`, pauses cut or kept, punch-in zooms (how much, how often).
3. **Captions**: words per group, position per layout, font class (rounded sans, condensed caps, serif), fill, outline or shadow, highlight color, reveal (word by word, karaoke, ghosted next word).
4. **Graphics**: card types, corner radius, shadows, how they enter (pop, slide, blur-in), what triggers them (a spoken keyword), numbers counting up, arrows or circles.
5. **Background and compositing**: real room, green screen, AI cut-out, blurred copy of the footage, gradients, textures.
6. **Motion and transitions**: hard cuts, flashes, whips, zoom transitions, light leaks, and roughly how many per minute.
7. **Color and type**: approximate hex colors for background, accent and text; font look (name it only if you are sure, else "Inter-like").
8. **Sound**: loudness from `metrics.json`, music bed or none, sound effects on cuts or cards (state what you cannot confirm from frames).
9. **Structure**: the timeline as sections (hook, problem, proof, steps, call to action) with times, and the hook pattern of the first 3 s.

Say what you could not confirm (fast animations between frames, fonts, music). Do not invent details.

## Step 4: write the recipe
1. `styles/<look-name>/analysis.md`: what you observed, with times. First line: the source URL (or "local file"). Add what the user likes and dislikes once they tell you.
2. `styles/<look-name>/STYLE.md`: fill in `templates/STYLE.md` from this skill. Write numbers, not adjectives ("cut every 2.3 s", "caption at y 830 of 1920", "radius 24 px"). Remove sections that do not apply. Include **Pick it when** and **Not copied / limits**.
3. Show the user a short summary (layouts, pace, captions, signature trick) and ask what they like, what to drop and what to change. Put their answers into STYLE.md.

## Step 5: use it on the user's own video
When the user asks to edit their footage "in <look-name> style":
1. Read `styles/<look-name>/STYLE.md`.
2. Transcribe their footage (faster-whisper with word timestamps) and save `transcript.json` next to the footage copy.
3. Write a plan (`plan.json` or a table): cuts with times, which layout each section uses, zooms, every graphic and caption with the word it lands on. Show it to the user and wait for approval before rendering.
4. Build with the tools the user has: ffmpeg for cuts, crops, zooms, overlays and the final render; captions as ASS subtitles burned in with ffmpeg (or the user's caption tool); graphics as images or HTML rendered to video if they have a renderer. Never use the reference's footage, music or text.
5. Check the render: extract frames at 5 or more times and confirm the layout (no text over the mouth, cards inside safe zones, captions readable). Fix, then show the user.
6. When the user corrects something, update STYLE.md so the style stays right next time.

## Step 6: clean up
Tell the user the size of `clip.*` and `work/`, and offer to delete them once STYLE.md is done. The recipe and a few frames are enough. Delete only after a clear yes.

## Recording tips to give the user
Read them out of STYLE.md for that style: framing (headroom if the style cuts the person out, centered if it uses a face box), orientation (vertical 1080x1920 for Reels, TikTok and Shorts), even light, mic close, a few seconds of silence at the start for room tone.
