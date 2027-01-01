# Adding a reading path

Begin with one question and one passage that could make you change your mind. Keep the selection small enough to check the actual pages.

## Choose the edition

1. Search [the catalog](catalog.json), [work groups](sources/works.json), [queue](queue.tsv), [reading paths](studies/index.md#read-the-collection) and [further reading](studies/index.md#editions-and-further-reading). Try variant scripts and names. Compare volume, language, translator, revision, imprint, source identifier, URL and digest. Explain what a parallel edition adds. Link related volumes under a common work name. Give each edition at most one group. A single edition needs no group record.
2. Open the institution’s record and the actual file. Inspect title and copyright leaves, preface, contents, translator’s note, representative passages, figures, end matter, missing pages and OCR. Distinguish composition from imprint, reprint and digital issue. Keep the relevant page numbers. Check [rights](PUBLICATION.md) for this exact file, including auxiliary material. Keep uncertain copies out of the fetch lists. Add a publisher, library or DOI link with a clear access note in the appropriate `studies/references-*.md`. Use `sources/gaps.tsv` for unresolved acquisition leads.
3. Use a disposable checkout for new sources. Keep copies under its ignored `library/local/` or outside Git, separate from all personal imports. Use the existing source checks and download pacing. Respect 429 and Retry-After and rerun only after the source allows it. Never change an old digest to make a mismatch pass. Recheck the changed file before admitting it.

## Record a source

- **Gutenberg EPUB** — add the numeric ID and topic to a lane TSV, then the ID and title to [titles.tsv](sources/titles.tsv). Check the RDF record with [rights.py](rights.py) and both the package and text. In [editions.json](sources/editions.json) record the reviewed date, raw RDF digest, contributors, printed edition, byte count and section count. Include image count and EPUB generation when the argument requires plates. A missing package credit needs a title-page locator, evidence and a pin to the exact file. Keep original metadata conflicts visible.
- **PDF** — use [scans.json](sources/scans.json) for reviewed historical sources and [licensed.json](sources/licensed.json) for other explicitly admitted copies. Follow an existing row with the matching rights basis. Record source and file URLs separately, print date, evidence, rights and SHA-256. Check native pages against rendered pages. For a typeset Gutenberg PDF keep the numeric lane ID and use `math<ID>` for the existing catalog convention. Avoid two formats of the same edition. A PDF license applies only to an exact reviewed record.
- **Previous item under review** — keep ID, original digest and shelf membership in [held.json](sources/held.json) and the public catalog. Record the reason, remove the download URL and move the lead to the queue. Leave all owner files and annotations alone.

Use the [rebuild procedure](README.md#rebuild-from-a-git-checkout-for-catalog-maintainers) only in an isolated source tree. For a small batch, stage the selected files in a scratch build, verify it there and review only the intended ledger and catalog additions against the complete baseline. A partial build rewrites its manifest to match the subset. Never substitute that manifest for the working catalog.

## Write the study

Use one `#` title, `##` or `###` subheadings, paragraphs, simple lists, emphasis, inline code and ordinary Markdown links. Put a direct link in [the index](studies/index.md). Only these pages ship with the reader. Do not use raw HTML, private notes, remote images or embedded scripts. Add a distinct starting prompt to an edition path, matching its exact public source URL and code.

    - [Author, *Title*](https://example.org/edition) · `edition-id` · Start at §3. Which observation could distinguish the two readings?

Name the translator, date and edition near the first claim. Cite each passage, equation or estimate at the point of use. Distinguish printed pages from PDF counters, and use chapter or verse as well as a link. A link to the exact catalog PDF with `#page=N` can open that page locally. A Gutenberg HTML fragment opens a passage only if the reader finds it uniquely in the cached spine. Record the access date and what you actually inspected, especially abstracts or metadata.

Separate textual readings, historical contact, proposed influence, analogy, deductions, measurements and belief. Test an alternative, specify assumptions and units, and offer a small observation or exercise. Link back to another question. In a public draft correction, retain the original and add a dated concordance. Do not overwrite either public graph or import a private one as a source.

## Check before review

Run from the complete source checkout, setting `BASE` to the commit before the changes. The optional file checks use a separate test library containing all proposed additions. They read only cataloged, eligible IDs. They check the bounds of cited PDF pages and look for a unique match to each supported Gutenberg fragment in the available EPUBs. They never download a book.

```sh
python3 seed_markdown.py
python3 audit.py --baseline "$BASE"
python3 audit.py --baseline "$BASE" --feed "$FEED" --library "$TEST_LIBRARY"
python3 test_library_sync.py
python3 -m unittest test_guides test_build_privacy test_study test_research
git diff --check
```

Run [reader checks](.github/workflows/reader-appearance.yml) and open a real citation through the installed host and a paired device. Inspect transitions between reading, search, saved positions and Personal study. Test a second update with no source requests. Reopen external sources separately. A link checker cannot tell whether a passage supports the claim. Review the staged diff for privacy and rights before considering publication.
