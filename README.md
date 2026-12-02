# Course website: Qualitative coding schemes meet language models

Quarto book for the 2026 PhD hackathon on LLM annotation of conversational repair (Aarhus University), in the style of the Advanced Cognitive Modeling notes (plain cosmo, chapters in parts).

- `index.qmd`: the keyline and how the notes are organised
- Part I: `01-TheCourse.qmd`
- Part II, one insight per chapter: `02-FuzzyConstructs`, `03-ImplicitKnowledge`, `04-TestingTogether`, `05-ImprovingTogether`, `06-LLMInTheLoop`
- Part III, materials: `07-Codebook`, `08-PromptLadder`, `09-Readings`, `10-RunningItAgain`

## Build

```
quarto render          # runs check_public.py first; the build fails if anything private is found
quarto preview         # local preview
```

Needs R with ggplot2 (figures in chapters 4 and 5) and Python 3 (the check).

## What may be published

Aggregate numbers, invented dialogue examples, and the course's own materials. Never transcripts, item ids, expert annotations, participant or child names. `check_public.py` enforces this. Its name and phrase lists live in `../organizer/keys/`, outside the site, so they are never published. In a clone without that folder those checks are skipped with a warning, so render from the course folder.

Pages with dialogue examples must declare `invented-examples: true` in their front matter, which means every example on the page is invented.

`slides/repair-hackathon-slides-public.pdf` is the public version of the course deck, built by `organizer/scripts/day2_deck/make_public_slides.py` (roster and real-transcript slides removed, corpus dialogue in the guest talks' images replaced with invented lines by `public_media.py`, notes dropped; the three speakers are named). `check_public.py` scans its text on every render; its images were checked page by page when it was built, so rebuild it with that script, never by exporting the master deck.

Slide images in `images/` are exported from the public PDF (the four LLM-in-the-loop slides: one team's design, the map, more loops, failures and safeguards) with `pdftoppm`, and contain no corpus material. Re-export them whenever those slides change (last: 2 Dec, after the audit patch `organizer/scripts/day2_deck/patch_02dec_audit.py`).

## Publish (GitHub Pages)

Live at https://fusaroli.github.io/llm-repair-hackathon/ (repo `fusaroli/llm-repair-hackathon`, published 2 Dec 2026). The site is served from the `gh-pages` branch; `main` holds the sources. To update after a change:

```
cd website
git add . && git commit -m "..." && git push
quarto publish gh-pages --no-prompt     # renders (runs check_public.py) and pushes _site to gh-pages
```
