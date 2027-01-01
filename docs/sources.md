# Sources and what each rule rests on

## Verification levels (shown next to every citation)
| Level | Meaning |
|---|---|
| verse | Checked against the verse itself (for example Muhurta Chintamani, Vivaha Prakarana 25–26 for Yoni) |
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
| Brihat Jataka | N. Chidambaram Iyer's English translation (1885) | B.V. Raman's books (in copyright until 2058) |
| Saravali, Jataka Parijata | Old Sanskrit editions, checked book by book | Modern Hindi tikas |

The corpus is not shipped in this repository. It lives in the data folder (`JYOTISH_DATA_DIR`, default `~/.cache/jyotish-vidya`), and the owner adds texts with `jyotish corpus add`.

The assistant and transit forecasts deliberately omit illness, injury, longevity and children from interpretations and search keys. The disclaimer can mention health to explain the limits of the service. The assistant excludes owner-added verses with barred terms from retrieval.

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
