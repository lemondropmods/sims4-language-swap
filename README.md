# Sims 4 Language Swap

Is your copy of The Sims 4 stuck in the wrong language? This tool makes the
game show text in another language, for example English on a Russian-locked
copy.

**It does not change your game files or saves.** It builds one small mod file
from your own game's text. Delete that file and everything goes back to normal.

## Why this exists
Some regional copies are locked to one language. The EA app can't change the
language after install, and the old Origin option is gone. Your game folder
still contains text for every language, so this tool copies one language's
text into the slot your game reads.

## Requirements
- Python 3.8 or newer (python.org). No extra packages.
- macOS or Windows.

## Easiest way: the app (no code)
1. Go to the **Releases** page and download the zip for your system.
2. Unzip it and open **Sims4LanguageSwap**.
   - Windows: if SmartScreen warns, click "More info" > "Run anyway".
   - Mac: right-click the app, choose "Open", then "Open" again.
3. Pick the language you want to see, and the language your game is locked to.
4. Click **Create mod**.
5. Open the game: Game Options > Other > enable **Custom Content and Mods**.
6. Restart the game.

The app is unsigned, so the warning is normal. The code is all in this repo.

## Using the script instead
1. **Back up first** (see below).
2. Download `sims4_language_swap.py`.
3. Open Terminal (Mac) or Command Prompt (Windows) and run:

       python3 sims4_language_swap.py --list

   This shows the languages in your install (e.g. `ENG_US`, `RUS_RU`).
   On Windows, use `python` instead of `python3`.
4. Run it with your game's current language as `--to`:

       python3 sims4_language_swap.py --from ENG_US --to RUS_RU

5. Open the game: Game Options > Other > enable **Custom Content and Mods**.
6. Restart the game.

If the game folder isn't found, add `--game-dir "<path to The Sims 4>"`.

## Undo
Delete the file it created in:
`Documents/Electronic Arts/The Sims 4/Mods/` (named `zzz_ENG_US_over_RUS_RU.package`).

## Back up first
Copy `Documents/Electronic Arts/The Sims 4` somewhere safe before trying any mod.

## Limits
- Text baked into images, and the launcher, may stay in the old language.
- Run the tool again after big game updates.
- Not tested on every platform. Please open an issue with your results.

## Legal
Not affiliated with EA or Maxis. The tool contains no game content. It only
rearranges text already in your own installed copy. Please don't share the
generated `.package` file, since it contains EA's text. Share this tool instead.

MIT License.
