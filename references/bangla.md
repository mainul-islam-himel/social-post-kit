# Bangla typography

All of these are open-licence Google Fonts with proper Unicode Bangla. Hind Siliguri is bundled; the others load from the internet when rendering.

| Font | Good for |
|---|---|
| Anek Bangla 600 to 800 | Headlines, prices, most business posts |
| Hind Siliguri 400 to 600 | Body text |
| Baloo Da 2 | Friendly, food, children |
| Atma | Handwritten feeling: price lists, notes |
| Galada | Festive headline: Eid, Boishakh, covers |
| Tiro Bangla | Quotes, literature, serious text |
| Noto Serif Bengali | News, formal notice |
| Mina | Technical, simple |

- Letter-spacing 0, always. It breaks the matra line.
- Line height 1.1 to 1.2 for a tight two-line headline, 1.35 or more for body text. Check that vowel signs above and below do not touch the next line.
- Bangla looks smaller than Latin at the same size: raise it by 10 to 15%.
- Use Bangla digits and ৳ in Bangla copy. Phone numbers and URLs may stay in Latin. Do not mix digit systems inside one price list.
- Prefer everyday words: "অর্ডার করুন", "বিস্তারিত জানুন".
- Check conjuncts in the render, letter by letter: ক্ষ, জ্ঞ, ন্ধ, স্ট, র্ভ.

## Old Bijoy or SutonnyMJ text

Text such as `Avgvi` is ANSI, not Unicode. Convert it before use:

```bash
cd $K/scripts && python -c "from bijoy import conv; print(conv(open('C:/old.txt',encoding='utf-8').read()))"
```

Read the result once. Rare conjuncts can need a manual correction.
