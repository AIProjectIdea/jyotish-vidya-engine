# Sources and what each rule rests on

## Verification levels (shown next to every citation)
| Level | Meaning |
|---|---|
| verse | Checked against the printed page. Built-in rules require an edition, page and proof URL. |
| chapter | Checked to the chapter (for example Phaladeepika Adhyaya 26 for Gochar, Adhyaya 6 for yogas) |
| unchecked | A classical source is named but not yet checked line by line: **a scholar should review it** |
| tradition | A later or popular tradition, said plainly (Manglik, Kaal Sarp, Rahu Kaal, Budhaditya as commonly read) |
| method | A calculation convention (Lahiri, whole-sign houses, mean node) |

## Matching tables
- Varna, Vashya, Tara, Yoni, Graha Maitri, Gana, Bhakoot and Nadi follow the Muhurta Chintamani tables as published by onlinejyotish.com.
- AstroYogi's Vashya table gives different points for some cross-group pairs. Ours follows Muhurta Chintamani, and the tests pin the table so a change is deliberate.
- Gana is not symmetric: a Deva bride with a Rakshasa groom scores 0, and the reverse scores 1.
- Bhakoot and Nadi cancellations are noted with their rule ids. They do not change the score.

## Classical texts: what may go into the corpus
The Sanskrit verses are ancient. **Translations and commentaries are new works with their own copyright** (Copyright Act 1957, s.22: the author's life plus 60 years). An upload to Archive.org is not a licence. The corpus tool refuses anything not marked `public-domain`, `cc0`, `cc-by`, `cc-by-sa` or `own-work`.

| Text | Safe | Not safe |
|---|---|---|
| BPHS | Sanskrit from an old printed edition (for example the 1899 edition on Wikimedia Commons) | R. Santhanam's English translation (still sold) |
| Phaladeepika | Sanskrit from an edition whose editor died more than 60 years ago | V. Subrahmanya Sastri's translation (copyright registered; translator's death year unknown) |
| Brihat Jataka | An edition with documented clearance in India and the US | B.V. Raman's books (in copyright until 2058) |
| Saravali, Jataka Parijata | Old Sanskrit editions, checked book by book | Modern Hindi tikas |

The corpus is not shipped in this repository. It lives in the data folder (`JYOTISH_DATA_DIR`, default `~/.cache/jyotish-vidya`), and the owner adds texts with `jyotish corpus add`.

The assistant and transit forecasts deliberately omit illness, injury, longevity and children from interpretations and search keys. The disclaimer can mention health to explain the limits of the service. The assistant excludes owner-added verses with barred terms from retrieval.

## Page-based import

Use UTF-8 text with a marker on its own line for each printed page. A page break can fall inside a verse.

```text
[page 7]
Chapter 2
1. First line
[page 8]
continues here.
NOTES.
Translator's comment.
2. Next verse.
```

Use `numbering = "start"` for this format. For Sanskrit with numbers after the text, use `numbering = "end"` and delimiters such as `॥१॥`, `।।२।।` or `||3-4||`. Use a separate line for chapter headings and for `NOTES.`. Review OCR errors and numbered footnotes before importing. In start mode, a number inside notes at or below the last verse stays in the note and triggers a warning. Check higher numbers manually because they start new verses. A chapter reference followed by lowercase prose stays in the body. Long passages have numbered parts.

Copy the field layout in [the 1885 edition template](../sources/brihat-jataka-1885.toml). Supply the actual work, edition, licence, HTTPS proof URL, and separate India and US clearance decisions and reasons. Both status fields must be `"cleared"`. The importer validates these declarations locally. It cannot establish legal clearance. Add `sha256` as a quoted lowercase hex digest of the exact text file bytes, including line endings. Compute it with

```sh
python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('book.txt').read_bytes()).hexdigest())"
jyotish corpus add book.txt --source source.toml
jyotish corpus list
```

Inspect the returned warnings and excluded count. Stored JSONL includes the source record, printed page range and OCR status. After comparing the complete cited passage with the printed page or range, record the exact ID, range and reviewer. For example, run `jyotish corpus check work-edition:2.1 --page 7-8 --by "A. Reader"`. A CLI change becomes visible in a running server after restart. Older imports and notes remain unchecked. A check lapses when the passage or page changes.

Optional local Ollama embeddings are cached under the data directory. A pending import can use lexical retrieval immediately. After an interrupted model response, the next attempt reuses completed batches. A dimension mismatch invalidates the cache.

### Brihat Jataka, Foster Press, Madras, 1885

[Wellcome Collection](https://wellcomecollection.org/works/afmgm695) lists this translation under a Public Domain Mark. The translator's death date and India and US clearance remain unverified; the Public Domain Mark alone does not establish clearance for import. The repository template does not include verified file hashes, and no completed scan review or import is recorded in this repository. Run `python scripts/fetch_brihat_jataka.py` with network access to stage a new `brihat-jataka-1885` directory under the data directory. The script reads the PDF from the IIIF sequence and reconstructs lines from each canvas’s ALTO OCR. It writes the PDF, marked OCR and a source TOML with separate hashes for the scan, marked OCR before corrections and final text. Printed labels repeat and have gaps. Each marker includes the one-based scan position, such as `[page 2 (scan 34)]`, or just `[page scan 33]` when there is no printed number. Use the full quoted value, such as `--page "2 (scan 34)"`, when checking a verse. Blank OCR and unlabelled canvases without OCR are skipped. Inspect these against the scan during review. It does not mark any verse checked.

Staging reads only ALTO PrintSpace lines, ordered by vertical then horizontal position. It removes known OCR variants of the running title, chapter abbreviation and matching page number at the top of each scan. A page break can then continue the previous verse without adding header text.

Compare headings and numbers against the scan before importing. For each confirmed heading or number error, append a `[[corrections]]` table to the template with `page` (including scan position), `old`, `new` and `reason`. Include enough surrounding text for exactly one match on that page. Stage again into a fresh directory with `--output`. The correction log stays in the manifest.

After review, copy `raw_sha256` and `sha256` from the staged manifest to the top of the template before any tables. Pin `scan_sha256` in Git only if two downloads match. Keep `scan.pdf` beside the manifest for scan hash verification. Run the import commands from that directory. The OCR and scan stay outside Git.

## Questions about a displayed result

Match answers cite the pair of inputs in bride/groom order and the score from the
same table as the result card. Nadi and Bhakoot exceptions leave the points unchanged.
The calculator does not evaluate Gana cancellation. It reports Mars from Venus but
uses only Lagna and Moon for Manglik status. A one-sided result falls outside the
two-Manglik balance rule. The answer gives no marriage verdict.

Panchang facts use the selected civil date and local time, including the end date
for a limb crossing midnight. Location labels come from the built-in coordinate
list when coordinates match; otherwise they show the coordinates.
The times come from the calculation. The linked rules explain the method or tradition.
