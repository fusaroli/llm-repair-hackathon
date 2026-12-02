#!/usr/bin/env python3
"""Public-safety check for the course website; runs before every render (pre-render in _quarto.yml).

Fails the render if the site sources contain any of:
  - data files (.csv, .tsv, .txt, .xlsx, .json) anywhere in the site folder;
  - item ids from the course data (devA-C01, heldout-C08, exp-C01, calib-1, ...);
  - the corpus speaker code MOT (the site uses CAR for caregivers);
  - dialogue lines (CHI: / CAR:) on a page whose front matter does not declare `invented-examples: true`;
  - names of participants, children in the corpus, or the CHOP redaction list;
  - phrases from real corpus examples.
The name and phrase lists live outside the site (../organizer/keys/), so they are never published.
If they are missing (e.g. a clone of the site repository on its own), those checks are skipped with a warning.
"""
import pathlib, re, sys, csv

SITE = pathlib.Path(__file__).resolve().parent
KEYS = SITE.parent / "organizer" / "keys"
ORG = SITE.parent / "organizer"
SKIP_DIRS = {"_site", ".quarto", ".git"}
ALLOWED_NAMES = {"Riccardo", "Fusaroli"}  # the organiser
# names that may appear in a given file (e.g. a participant who is a co-author of a cited paper)
# the three guest speakers are named in the public slides and credited next to the slides link
SPEAKERS = {"Jessica", "Clarke", "Rasmussen", "Kasper", "Fyhn", "Yngwie", "Asbjørn", "Nielsen"}
ALLOWED_IN = {"09-Readings.qmd": {"Nielsen"}, "index.qmd": SPEAKERS}

def site_files():
    for p in SITE.rglob("*"):
        if p.is_file() and not (set(p.relative_to(SITE).parts) & SKIP_DIRS):
            yield p

problems, warnings = [], []
def intermediate(p):
    # Quarto's render intermediates: foo.html next to foo.qmd, and foo_files/
    return (p.suffix == ".html" and p.with_suffix(".qmd").exists()) or any(part.endswith("_files") for part in p.relative_to(SITE).parts)

sources = [p for p in site_files() if p.suffix in {".qmd", ".md", ".yml", ".scss", ".css", ".html", ".py"}
           and p.name != "check_public.py" and not intermediate(p)]

# 1. data files
for p in site_files():
    if p.suffix.lower() in {".csv", ".tsv", ".txt", ".xlsx", ".xls", ".json", ".rds", ".rdata"}:
        problems.append(f"{p.relative_to(SITE)}: data file in the site folder")

# 2-4. ids, MOT, dialogue lines
ID = re.compile(r"\b(?:dev[A-EX]|heldout|exp|calib)-[A-Z]?\d")
for p in sources:
    text = p.read_text(encoding="utf-8")
    invented = bool(re.search(r"^invented-examples:\s*true\s*$", text.split("\n---", 1)[0] if text.startswith("---") else "", re.M))
    for i, line in enumerate(text.splitlines(), 1):
        if ID.search(line): problems.append(f"{p.name}:{i}: item id {ID.search(line).group(0)!r}")
        if re.search(r"\bMOT\b", line): problems.append(f"{p.name}:{i}: speaker code MOT")
        if re.search(r"\b(CHI|CAR)\b\s*\**\s*:", line) and not invented:
            problems.append(f"{p.name}:{i}: dialogue line on a page without 'invented-examples: true'")

# 5-8. names and phrases (lists kept outside the site)
names, regexes, phrases = set(), [], []
pt = ORG / "participants_and_teams.md"
if pt.exists():
    for row in pt.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*~*([^|~]+?)~*\s*\|\s*\S+@\S+\s*\|", row)
        if m:
            names.update(w for w in m.group(1).split() if len(w) >= 3)
else:
    warnings.append("participants list not found: name check skipped")
cp = KEYS / "child_pseudonyms_2_5yo.csv"
if cp.exists():
    with cp.open(encoding="utf-8") as f:
        names.update(r["child_id"].strip() for r in csv.DictReader(f) if len(r["child_id"].strip()) >= 3)
else:
    warnings.append("child name key not found: child-name check skipped")
cr = KEYS / "chop_names_to_redact.txt"
if cr.exists():
    regexes = [l.strip() for l in cr.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
bl = KEYS / "website_blocklist.txt"
if bl.exists():
    phrases = [l.strip().lower() for l in bl.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
else:
    warnings.append("phrase blocklist not found: phrase check skipped")
names -= ALLOWED_NAMES

for p in sources:
    text = p.read_text(encoding="utf-8")
    for i, line in enumerate(text.splitlines(), 1):
        for n in names - ALLOWED_IN.get(p.name, set()):
            if re.search(rf"\b{re.escape(n)}\b", line):
                problems.append(f"{p.name}:{i}: name {n!r}")
        for rx in regexes:
            try:
                if re.search(rx, line): problems.append(f"{p.name}:{i}: CHOP redaction pattern {rx!r}")
            except re.error:
                pass
        low = line.lower()
        for ph in phrases:
            if ph in low: problems.append(f"{p.name}:{i}: corpus phrase {ph!r}")

# 9. PDFs in the site (the public slides): same checks on their text. Images inside a PDF cannot be
# checked this way: the slide PDF is built by organizer/scripts/day2_deck/make_public_slides.py and
# was checked page by page when it was made.
import shutil, subprocess
pdfs = [p for p in site_files() if p.suffix.lower() == ".pdf"]
if pdfs and not shutil.which("pdftotext"):
    problems.append("pdftotext not found: cannot check the PDFs in the site")
for p in pdfs if shutil.which("pdftotext") else []:
    text = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True).stdout
    for i, line in enumerate(text.splitlines(), 1):
        where = f"{p.relative_to(SITE)}:line {i}"
        if ID.search(line): problems.append(f"{where}: item id {ID.search(line).group(0)!r}")
        if re.search(r"\bMOT\b", line): problems.append(f"{where}: speaker code MOT")
        for n in names - SPEAKERS:
            if re.search(rf"\b{re.escape(n)}\b", line): problems.append(f"{where}: name {n!r}")
        for rx in regexes:
            try:
                if re.search(rf"\b(?:{rx})\b", line): problems.append(f"{where}: CHOP redaction pattern {rx!r}")
            except re.error:
                pass
        low = line.lower()
        for ph in phrases:
            if ph in low: problems.append(f"{where}: corpus phrase {ph!r}")

for w in warnings: print("check_public: WARNING:", w, file=sys.stderr)
if problems:
    print("check_public: FAILED, fix these before rendering:", file=sys.stderr)
    for x in problems: print("  " + x, file=sys.stderr)
    sys.exit(1)
print(f"check_public: OK ({len(sources)} source files, {len(pdfs)} PDF, {len(names)} names, {len(regexes)} patterns, {len(phrases)} phrases)")
