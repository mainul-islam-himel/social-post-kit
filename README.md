# Social Post Kit

A Claude skill that designs social media posts in **Bangla and English**: 20 original, fully editable SVG templates, a small toolchain to fill and render them, and a converter that turns your own layered PSD files into a private template library.

![All templates](previews/_all.jpg)

## Install (Claude Code)

1. Download the kit into your skills folder. The same command works in PowerShell, macOS and Linux:
   ```
   git clone https://github.com/mainul-islam-himel/social-post-kit "$HOME/.claude/skills/social-post-kit"
   ```
   Without git: use **Code > Download ZIP**, unpack it, rename the folder to `social-post-kit` and move it to `.claude/skills` in your home folder. `SKILL.md` must sit directly inside `social-post-kit`.
2. Install the requirements:
   ```
   pip install -r "$HOME/.claude/skills/social-post-kit/requirements.txt"
   ```
3. Have Google Chrome installed, or run `playwright install chromium`.
4. Start a new Claude Code session and type `/social-post-kit`, or just ask for a post. Ready prompts are in [PROMPTS.md](PROMPTS.md).

You need Python 3.9 or newer and internet access (Google Fonts are loaded while rendering). The kit was tested on Windows 11. macOS and Linux should work but have not been tested.

## What it does

- Fills a template with your text, colours, logo and pictures, checks that the text fits, and exports PNG or JPG plus an editable SVG.
- Shapes Bangla correctly and converts old Bijoy text to Unicode.
- `scripts/build_library.py "<folder with PSD files>"` converts layered PSD/PSB files to editable SVG templates.

## Your own PSD files

The converted library is stored in `~/.social-post-kit/library`, outside this folder. That is deliberate: design packs you bought normally may not be shared as templates, whatever the file format. Keep that library to yourself and do not commit it to a public repository.

## Licence

- Code, guides, templates and illustrations: [MIT](LICENSE). You may use the designs you make for any purpose, including paid work.
- `assets/fonts/HindSiliguri-*.ttf`: SIL Open Font License 1.1, see `assets/fonts/OFL-HindSiliguri.txt`. Other fonts are loaded from Google Fonts and are not part of this repository.

Every name, price, date and phone number in the templates is a placeholder.

## বাংলায়

এটি Claude-এর একটি skill। বাংলা ও ইংরেজিতে সোশ্যাল মিডিয়া পোস্ট, স্টোরি, কভার ও ইউটিউব থাম্বনেইল বানায়। ফোল্ডারটি `.claude/skills/`-এ রাখুন, `pip install -r requirements.txt` চালান, তারপর Claude Code-এ `/social-post-kit` লিখে কাজ শুরু করুন। তৈরি প্রম্পট আছে `PROMPTS.md` ফাইলে।
