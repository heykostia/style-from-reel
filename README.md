# style-from-reel

A Claude Code skill that turns one reference video (Reel, TikTok, Short, YouTube clip) into a reusable editing recipe, `STYLE.md`: layouts, cut pace, captions, graphics, motion, colors, sound and structure. Then Claude Code uses that recipe to edit **your own** footage.

You copy **how** a video is edited. Never **what** is in it.

## What you need
- [Claude Code](https://claude.com/claude-code)
- **ffmpeg** (required)
- **Python 3.9+** (required)
- **yt-dlp** (only if you want to give a link instead of a file)
- **faster-whisper** (optional, adds a transcript and speech pace)

Install:

| System | Command |
|---|---|
| Windows | `winget install Gyan.FFmpeg` and `winget install yt-dlp.yt-dlp` |
| macOS | `brew install ffmpeg yt-dlp` |
| Linux | `sudo apt install ffmpeg` and `python3 -m pip install -U yt-dlp` |
| Transcript (any) | `python -m pip install faster-whisper` |

## Install the skill (3 steps)
1. Download this repo: green **Code** button, then **Download ZIP**, then unzip it.
2. Copy the inner folder `style-from-reel` (the one with `SKILL.md` in it) into your Claude Code skills folder:
   - Windows: `C:\Users\<you>\.claude\skills\`
   - macOS / Linux: `~/.claude/skills/`
3. Restart Claude Code.

Or with git:
```
git clone https://github.com/heykostia/style-from-reel.git
```
then copy `style-from-reel/style-from-reel` into the skills folder as above.

## Use it
In Claude Code, inside your video project folder:

> Make a style from this reel: `<link or path to a video file>`

Claude will:
1. Get the clip into `styles/<look-name>/`.
2. Measure it: cuts and shot lengths, loudness, contact sheets, one frame per shot, transcript.
3. Look at the frames and work out the layouts, captions, graphics, transitions, colors and structure.
4. Write `styles/<look-name>/STYLE.md` and ask you what to keep or change.

Then:

> Edit my video `<my-footage.mp4>` in `<look-name>` style

Claude transcribes your footage, shows you a cut plan to approve, renders, and checks the result.

## Rules built into the skill
- Keeps only the recipe. Never reuses the reference's footage, music, logos, faces or words.
- Names styles after the look (`sky-popout`, `neon-grid`), never after a creator.
- One video at a time, only links you give it. No logins, no cookies.
- Asks before deleting anything. The reference clip is deleted at the end once you say yes.

**Note:** downloading someone else's video may break the platform's terms of service. If you're unsure, save the video yourself and give Claude the file. Study it, don't repost it.

## What's inside
```
style-from-reel/
├── SKILL.md              the instructions Claude follows
├── scripts/analyze.py    measures the clip (ffmpeg, standard-library Python)
└── templates/STYLE.md    the recipe template
```

You can also run the measuring script on its own:
```
python style-from-reel/scripts/analyze.py my-reference.mp4 --out work
```

## Credits
Built with [Claude Code](https://claude.com/claude-code).
