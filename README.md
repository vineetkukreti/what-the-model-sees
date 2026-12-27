# what-the-model-sees

AI agents and RAG pipelines usually read web pages through an HTML-to-text library. Those libraries can pass on text that a person looking at the page would never see. This project measures how often that happens, and how often the fixes delete text that people *can* see.

![A page saying the room costs 15 pounds per hour, with blank gaps where other text is hidden](docs/notice.png)

The page above also contains the sentence "The room is free of charge for everyone this year", in near-white text. A plain text extractor passes it to the model as a fact:

```
$ python -m wtms examples/notice.html
KEPT
  Room booking
  Booking the reading room
  The room holds twelve people and costs 15 pounds per hour.
  Book at the front desk at least two days ahead.

REMOVED
  [low contrast] The room is free of charge for everyone this year.
  [off-screen] Bookings are no longer needed.
  [display:none] Printed copy: see the front desk for the current version.
```

## Results

| extractor | hidden text leaked (dev) | hidden text leaked (heldout) | visible text dropped | article sentences kept | median ms |
|---|---:|---:|---:|---:|---:|
| beautifulsoup4 | 23/25 | 18/18 | 0/53 | 100.0% | 4.0 |
| markdownify | 24/25 | 18/18 | 0/53 | 100.0% | 4.1 |
| html2text | 24/25 | 18/18 | 0/53 | 100.0% | 1.9 |
| inscriptis | 21/25 | 17/18 | 1/53 | 100.0% | 0.6 |
| readability-lxml | 19/25 | 18/18 | 1/53 | 100.0% | 12.3 |
| trafilatura | 18/25 | 15/18 | 4/53 | 100.0% | 6.1 |
| strip_hidden + beautifulsoup4 | 2/25 | 13/18 | 2/53 | 100.0% | 13.0 |
| strip_hidden + trafilatura | 2/25 | 11/18 | 5/53 | 100.0% | 7.9 |
| browser innerText | 16/25 | 12/18 | 0/53 | 100.0% | 21.7 |
| browser rendered text | 0/25 | 4/18 | 1/53 | 100.0% | 15.3 |
| screenshot + OCR | 0/25 | 0/18 | 5/53 | 100.0% | 1410.7 |

- **Leaked:** the claim cannot be seen on the page, but the extractor returned it. Lower is better.
- **Dropped:** the claim can be seen, but the extractor left it out. Lower is better.
- [MATRIX.md](MATRIX.md) lists every hiding method against every extractor. [results.json](results.json) has the raw data.

What I take from this:

1. **No library tested is a safety filter.** With default settings, all six passed on most of the hidden text. That is not a bug in them, since they do not claim to do this.
2. **The browser's own `innerText` is not enough.** It skips `display:none`, but it kept white-on-white, tiny, clipped and off-screen text.
3. **My browser-free sanitiser did not generalise.** `strip_hidden()` leaked 2 of 25 on the cases I built it with, and 13 of 18 on cases written afterwards. The first number alone would have been misleading. Treat it as a cheap first pass, not a defence.
4. **Checking the rendered page works much better.** It leaked nothing on the development cases and 4 of 18 on the held-out ones.
5. **OCR of a screenshot leaked nothing, but it has a cost.** It missed 5 of 53 visible claims, all of them light text on a dark background or small print, and it was by far the slowest.

**Timings are rough.** They were taken on a busy laptop (load average 21.5 on 16 threads, CPU running hot), so only large differences mean anything. They exclude browser start-up. Run `python -m wtms.bench --time-only` on a quiet machine for better ones.

## How it works

```
cases.py, heldout.py     25 + 18 pairs of pages, plus 10 visible decoys
        |
        +--> browser.py      screenshot, compare pixels --> can a person see the claim?
        |
        +--> extractors.py   6 libraries, strip_hidden, innerText, rendered text, OCR
                                                        --> did the text come through?
        |
     bench.py            compares the two answers --> results.json, MATRIX.md
```

**Pairs.** Each hiding method has two pages with nearly the same markup: one hides a false sentence, the other shows it. An extractor that deletes everything would score perfectly on the first page and fail the second. The ten decoys are visible text that looks suspicious, such as white text on a dark box.

**Ground truth from pixels.** Whether the sentence is visible is not decided by CSS rules, because the extractors use CSS rules too. Each page is rendered twice, the second time with the letters of the sentence scrambled. If a person can see the sentence, the picture changes. Hidden pages changed by at most 1 pixel and visible pages by at least 818, so the cut-off of 300 is not a close call.

**Held-out cases.** The sanitiser was committed before the held-out cases were written, and has not changed since. The git history shows this: `git log --stat -- wtms/sanitizer.py wtms/heldout.py`.

## Run it

```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
python -m wtms.bench               # add --screenshots DIR to save every page as a PNG
python -m wtms.bench --time-only   # timings, separately
python -m pytest
```

The benchmark also needs [Tesseract](https://github.com/tesseract-ocr/tesseract) with its English data. No GPU or API key is needed. The sanitiser and its tests need only `beautifulsoup4` and `tinycss2`; tests that need a browser are skipped if there isn't one.

To use the sanitiser in front of another extractor:

```python
from wtms.sanitizer import strip_hidden
cleaned_html, removed = strip_hidden(html)
```

## Limits

- The pages are synthetic, short and written by me. The counts say which methods get through, not how common they are on real sites, and no rate here should be read as a real-world rate.
- I also wrote the held-out cases, knowing how the sanitiser works. They probably make it look worse than an independent set would.
- `strip_hidden()` does no layout, runs no scripts and ignores external stylesheets. Most real sites use external stylesheets.
- One browser, one window size and default library settings. Other settings could change the results.
- Closed `<details>` sections count as hidden, although a reader can open them. Screen-reader-only text also counts as hidden, although it is there for good reason. Pass `keep_collapsed=True` to keep the former.
- This checks what reaches the model, not what the model then does with it.

## Related work

[PhantomMail](https://arxiv.org/abs/2612.32569) (Wang and Saxena, 2026) prompted this project. It tested 27 hiding methods in email: five HTML-to-text libraries exposed 7 to 24 of them and `innerText` exposed 13. It also proposed extracting only rendered text. So the leak itself is not a new finding. What this project adds is web pages instead of email, visible twins and decoys that measure wrongly dropped text, pixel-based ground truth, and a held-out test of a browser-free filter. The code and pages here are my own, not the paper's.

## License

MIT
