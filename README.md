# UGV Humwatan Edition (urdgvu)

**API:** [urdu-bible-api-humwatan.vercel.app](https://urdu-bible-api-humwatan.vercel.app)  
**Developer docs:** [urdu-bible-api-humwatan.vercel.app/docs](https://urdu-bible-api-humwatan.vercel.app/docs)  
**API repo:** [github.com/sgeorge83/urdu-bible-api-humwatan](https://github.com/sgeorge83/urdu-bible-api-humwatan)  
**Website:** [ugvhumwatan.org](https://ugvhumwatan.org/en/)  
**Raw base URL:** `https://raw.githubusercontent.com/sgeorge83/urdu-bible-data2/main`

## About

This repository hosts the **UGV Humwatan Edition** of the Holy Bible (کتابِ مقدّس) as structured JSON, plus the official USFM it was built from.

The Humwatan Edition is the Urdu Geo Version with terms that traditional Urdu-speaking Christians use, including the words for God, priest, and temple, and some names of the prophets. The text was last updated on 3 December 2026.

**Contents**

- `metadata.json` — translation info, publisher, license
- `books.json` — 66 books with Urdu names and chapter counts
- `chapters/{book}/{chapter}.json` — 1,189 chapter files (30,669 verse markers)
- `source/usfm/` — the 66 official USFM book files, unchanged
- `scripts/build_json.py` — rebuilds the JSON from those USFM files

**Translation:** UGV Humwatan Edition (`urdgvu`), 2026  
**Script:** Urdu  
**Source:** [Urdu_USFM.zip](https://ugvhumwatan.org/static/Urdu_USFM.zip)

## Structure

```text
urdu-bible-data2/
├── README.md
├── metadata.json
├── books.json
├── scripts/build_json.py
├── source/usfm/
│   ├── 02-GENurdgvu.usfm
│   └── ...
└── chapters/
    ├── 1/                 # Genesis (50 chapters)
    │   ├── 1.json
    │   └── ...
    ├── 40/                # Matthew
    └── 66/                # Revelation (22 chapters)
```

### Example URLs

```text
https://raw.githubusercontent.com/sgeorge83/urdu-bible-data2/main/metadata.json
https://raw.githubusercontent.com/sgeorge83/urdu-bible-data2/main/books.json
https://raw.githubusercontent.com/sgeorge83/urdu-bible-data2/main/chapters/1/1.json
```

### Chapter file format

```json
{
  "book": 1,
  "book_name": "پَیدایش",
  "chapter": 1,
  "verse_count": 31,
  "sections": [
    {
      "verse": 1,
      "level": "s1",
      "text": "دنیا کی تخلیق کا پہلا دن: روشنی"
    }
  ],
  "verses": [
    {
      "book_name": "پَیدایش",
      "book": 1,
      "chapter": 1,
      "verse": 1,
      "text": "ابتدا میں خدا نے آسمان اور زمین کو بنایا۔"
    }
  ]
}
```

`sections` is present only when the chapter has headings. A heading’s `verse` is the verse it precedes. Headings are reader aids, not scripture.

A verse published as a range, such as 11–12, keeps one object. `verse` is the first number and `verse_end` is the last. Footnotes are removed from `text` and stored on that verse as `notes`, so the sentence stays continuous.

Rebuild the JSON with:

```text
python3 scripts/build_json.py
```

## License

Copyright © 2026 Urdu Geo Version.

This Bible is made available under the [Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0)](https://creativecommons.org/licenses/by-nc-nd/4.0/) license.

You may share and redistribute this Bible translation or extracts from it in any format, provided that:

- You include the above copyright and source information.
- You do not sell this work for a profit.
- You do not change any of the words or punctuation of the Scriptures.

## Source

Official USFM from [ugvhumwatan.org](https://ugvhumwatan.org/en/download/usfm.html), last updated 3 December 2026. The chapter JSON is a mechanical conversion of those files. No words or punctuation of the Scriptures were changed.
