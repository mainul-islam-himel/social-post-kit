---
name: social-post-kit
description: Design ready-to-post social media visuals in Bangla or English from 20 original, fully editable SVG templates drawn from Bangladeshi street and craft motifs, and deliver PNG plus SVG. Use for a Facebook, Instagram or LinkedIn post, ad, cover, story, YouTube thumbnail, sale or price offer, price list, restaurant menu, internet package, product ad, tea or food post, admission or course post, hiring post, quote, shop notice, Eid, Pohela Boishakh or Bijoy Dibosh greeting, and when the user says "post design koro", "banner banao", "thumbnail banao" or "FB post". Also turns the user's own layered PSD files into a private searchable template library, and converts Bijoy text to Unicode.
---

# Social Post Kit

Below, `$K` is the folder that holds this file. Run commands with Python 3.9 or newer.

| Path | What it holds |
|---|---|
| `previews/_all.jpg` | Contact sheet of all 20 templates with their ids. Look here first. |
| `previews/<id>.jpg`, `templates/<id>.svg` | One design: picture and editable source |
| `references/templates.md` | What each template is for, its idea, and what to watch when changing it |
| `references/layouts.md` | Sizes, layout patterns, type scale, copy limits |
| `references/bangla.md` | Bangla fonts, digits, line height, Bijoy conversion |
| `references/index.json` | Slot data. Query it with `find.py`, do not read it whole. |
| `~/.social-post-kit/library/` | The user's own converted templates, if they made any. View `sheets/*.jpg` there. |

First use on a computer: `pip install -r $K/requirements.txt`. Google Chrome is used for rendering; without it run `playwright install chromium`.

## Workflow

1. **Settle the brief.** Purpose, exact copy, size, brand colours, logo, pictures. Ask only if the actual offer or message is missing. Never invent prices, dates, phone numbers, statistics or testimonials: remove the slot or mark it as a placeholder.
2. **Choose.** View the contact sheet and read `references/templates.md`. If the user has a library, search that too.
3. **Choose the route.**
   - **A. Fill a template** when the content fits its slots.
   - **B. New design** when the content has another shape, or the user wants something original. Read `references/layouts.md` and the last part of `references/templates.md`, then write a new SVG at the exact pixel size. Do not just recolour a template and call it new.
4. **Build, render, look at the PNG, fix.** Never hand over a design you have not viewed.
5. **Deliver** the PNG and the SVG in the user's working folder, never inside this skill folder.

## Commands

```bash
python $K/scripts/find.py --use price --lang bn
python $K/scripts/find.py --id sale-01            # text slot numbers, picture slots, colours
python $K/scripts/fill.py job.json out.svg
python $K/scripts/render.py out.svg --scale 2     # PNG; prints layout warnings
```

`job.json`:

```json
{"template":"product-01",
 "texts":{"1":"ঘানি ভাঙা\nসরিষার তেল","3":"১ লিটার","4":"৩২০৳","5":"অর্ডার: 01XXX-XXXXXX","6":""},
 "images":{"0":"C:/pictures/bottle.png"},
 "colors":{"#F4B322":"#E9C46A"},
 "remove":["Honeycomb"]}
```

- Fill **every** text slot or remove it with `""`. The demo names, prices, dates and phone numbers must not survive.
- `"remove"` drops a layer by name. List names with `grep -o 'data-name="[^"]*"' $K/templates/<id>.svg | sort -u`.
- The dashed `LOGO` box is a placeholder: put `"remove":["Logo"]`, set its text slot to `""`, and add the user's logo as an `<image>` in the same place. With no logo, set the brand name there as text.
- Picture slots show drawn demo art. `kind: cutout` needs a transparent PNG or WebP and is stood on the bottom of the slot; `photo` is cropped to fill. `render.py` lists every slot that still shows demo art. Keep it only if the drawing really suits the user's product.
- A text value may be `{"text":"৬৫%","size":0.85,"dx":0,"dy":12}` to scale or nudge it, or a list with one string per line.
- `"fonts":{"Anek Bangla":"Baloo Da 2"}` changes a typeface to any other Google font.
- `render.py` shrinks text wider than its slot. If it reports a shrink below 72%, shorten the copy or add `\n`.
- Latin text replaced by Bangla gets a Bangla typeface automatically.
- Anything else: edit the SVG by hand. It is plain, named, layered markup.

## The user's own PSD files

```bash
python $K/scripts/build_library.py "C:/designs/My pack" --limit 5     # try a few first
python $K/scripts/build_library.py "C:/designs/My pack"
```

The PSD files are only read. The result goes to `~/.social-post-kit/library`, and `find.py` and `fill.py` then use it together with the kit. Check these fields:

- `fidelity`: `high` is close to the original; `medium` and `low` lost some effects, so compare with the preview and repair by hand.
- `baked_text: true`: some lettering is part of a picture and cannot be typed over. The flag does not catch every case, so always look for leftover demo text in the render.

Library designs keep their own licence. Use them for the user's work as that licence allows. Never copy them into this folder or publish them.

## Check before delivering

- Viewed at full size and at about 300 px wide. The headline still reads at 300 px (160 px for a thumbnail).
- No demo text, logo box or unwanted demo art left. Spelling, price, date and phone match the brief exactly.
- Text margins at least 5% of the width. Contrast at least 4.5:1, or 3:1 for large headlines.
- Bangla: conjuncts joined, no letter-spacing, matras not cut off, one digit system.
- Facebook cover: message inside the centre 75%. Story: top 250 px and bottom 340 px free of text. YouTube thumbnail: lower right corner clear.
- Never attach a real person's name or a quote to drawn or stock faces.

## Limits to mention when they matter

- Output is SVG, PNG or JPG, not PSD. The SVG uses live text, so the fonts must be installed to edit it in Illustrator, Figma or Inkscape.
- Fonts other than Hind Siliguri are loaded from Google Fonts, so rendering needs internet access.
- The PSD converter handles 8-bit files; warped text and some blend effects are approximated.
