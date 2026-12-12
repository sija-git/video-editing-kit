# Video editing with Claude Code

This is a setup that lets Claude Code edit talking-head videos for you: Instagram reels, YouTube Shorts and long YouTube videos. You give it your raw footage, and it cuts out mistakes and silences, adds captions, zooms, graphics, sound effects and music, checks the result, and gets it ready to post.

It doesn't edit anything on its own. It's a set of instructions (skills), helper scripts and templates that Claude Code follows on your computer.

## What's inside
- `.claude/skills/`: one skill per editing job (cutting, captions, graphics, sound, finishing, review, packaging and more). `video-director` runs them in order.
- `.claude/commands/`: slash commands for each skill, for example `/video-director`.
- `.claude/agents/`: reviewers that watch each export and list what to fix.
- `tools/`: Python scripts for cutting, transcribing, captions, zooms, QA and more (`tools/README.md`).
- `remotion/`: video templates for graphics, captions, chapter cards, thumbnails and full assembly (`remotion/README.md`).
- `STYLE.md`: the style guide (sizes, safe zones, pacing, captions, sound). Change it to fit your own look.
- `CLAUDE.md`: the rules Claude Code reads at the start of every session.

## Tools it uses
| tool | what it's for | cost | link |
|---|---|---|---|
| Claude Code | runs the whole thing | needs a paid Claude plan (Pro or Max) | https://claude.com/product/claude-code |
| Claude in Chrome | lets Claude work in the Descript web editor and take screenshots for proof | free extension, needs a paid Claude plan | https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn |
| Descript | assembling and fine-tuning edits, captions, stock sound effects and music | free plan available, paid plans for more; you need your own account and API key | https://www.descript.com |
| Remotion | graphics, captions, cards and code-built videos | free for individuals and companies of up to 3 people | https://www.remotion.dev |
| ffmpeg | cutting, finishing, loudness | free | https://ffmpeg.org |
| Whisper (faster-whisper) | word-by-word transcripts, runs on your computer | free | https://github.com/SYSTRAN/faster-whisper |
| Python 3 | runs the scripts in `tools/` | free | https://www.python.org |
| Node.js 18+ | runs Remotion | free | https://nodejs.org |
| Figma (optional) | designing more complex graphics | free plan available | https://www.figma.com |
| Inter font | caption font, included in `assets/fonts/` | free (SIL Open Font License) | https://rsms.me/inter |

Descript API setup: https://help.descript.com/developers/get-started/quickstart

## Setup
1. Install Claude Code, Python 3, ffmpeg and Node.js 18+. Add the Claude in Chrome extension to Chrome.
2. Open a terminal in this folder and run:
   ```
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   cd remotion && npm install && cd ..
   ```
3. Get your Descript API key and save it in a file called `.env` in this folder:
   ```
   DESCRIPT_API_KEY=your-key-here
   ```
   `.env` is in `.gitignore`, so it won't get committed. Don't paste the key into the chat.
4. Optional: look through `STYLE.md` and change the font, colours and caption style to your own. The defaults in code are in `remotion/src/theme.ts`.

## Edit your first video
1. Put your raw video in `footage/<name>/`, for example `footage/first-reel/raw.mp4`.
2. Open Claude Code in this folder (`claude`).
3. Run `/video-director` and say what you want, for example: "Edit footage/first-reel/raw.mp4 into an Instagram reel."
4. It picks the format, cuts the video, adds captions and graphics, finishes it and runs the reviewers. It asks before it downloads, uploads or publishes anything.
5. The finished file goes in `exports/`. Ask `/video-packager` for a cover, caption, title or description when you're ready to post.

A few tips:
- If you use Descript, make a copy of your project first. Claude only works in the copy and never touches the original.
- Want it to edit like a creator you like? Give a clip to `/video-reference` and it will measure the style and copy it.
- Have a long video? `/video-clipper` turns it into Shorts and reels.
- When a video is done, `/wrap-up` archives the media and saves what was learned for next time.
