# Reading room review · 1 January 2027

Open [Study guides](studies/index.md) for the reading itself. The [collection workflow](COLLECTION.md) explains how to add another edition or check one of the arguments. This is a source review. It requires no change to an owner’s Sol installation. No books accompany it.

## What changed

The baseline is [master at 4d132b3](https://github.com/apv022/thoth/tree/4d132b3ebd65643b6ed339849cfe4ad019e924c3), checked against the remote heads. The separate review branch for federated search had 11 commits absent from master. None were integrated or changed. The reader keeps its existing Sol identity, version and installation paths. For a preview without installing or downloading books, run `python3 reader.py` from the source directory and open [the local guides](http://127.0.0.1:8787/guides.html).

| Measure | Baseline | Review |
| --- | ---: | ---: |
| Work groups, same grouping rule on both sides | 1,236 | 1,355 |
| Edition records | 1,492 | 1,627 |
| Eligible for acquisition | 1,492 | 1,626 |
| Held as a reference in the catalog | 0 | 1 |
| EPUB records | 1,395 | 1,473 |
| PDF records, including the hold | 97 | 154 |
| Top-level shelves | 8 | 11 |
| Distinct topic names | 252 | 328 |
| Distinct shelf and topic pairs | 259 | 347 |
| Language codes, separating bilingual records | 31 | 33 |
| Acquisition leads in the queue | 49 | 50 |
| Public draft graphs | 2 | 2 |
| Markdown files under studies | 0 | 50 |

**How to count a work.** The [group list](sources/works.json) puts 419 edition IDs into 147 groups. Other IDs count as one each. Multiple volumes, translations, editions and some abridgments share a work. Separate adaptations and collections may have their own groups. These are editorial decisions to help a reader move between texts. Some groups include substantial revisions. For example, [James’s preface, pp. iii–iv](https://www.gutenberg.org/cache/epub/55262/pg55262-images.html) calls his shorter course an abridgment of the *Principles* while noting extensive revision. The Finnish [*Suuri oppi*, part IV](https://www.gutenberg.org/cache/epub/51906/pg51906-images.html) belongs with [the Chinese *Great Learning* with commentary](https://www.gutenberg.org/ebooks/7375) despite different author headings. Guerber’s [Dutch retelling](https://www.gutenberg.org/cache/epub/31954/pg31954-images.html) adds Frithiof to the sequence in [*Myths of Northern Lands*](https://www.gutenberg.org/cache/epub/73021/pg73021-images.html). Both stay accessible within one group.

The 135 acquisitions represent 125 groups, six already present. Those six add witnesses or translations of the Qur’an, the Upanishads, *Sefer Yetzirah*, the *Chymical Wedding*, Augustine’s *Confessions* and Ibn Ṭufayl’s *Ḥayy ibn Yaqẓān*. All older edition IDs, recorded file digests and shelf memberships survive. There are no duplicate IDs, digests, eligible download URLs or identical title, author, language, translator and edition combinations.

| Top-level shelf | Baseline editions | Review editions |
| --- | ---: | ---: |
| Philosophy | 282 | 308 |
| Esotericism | 271 | 280 |
| Economics & politics | 255 | 255 |
| Paganism & folklore | 225 | 225 |
| Religion | 163 | 193 |
| Psychology | 142 | 154 |
| Mysticism | 139 | 142 |
| Newton & science | 129 | 129 |
| Mathematics | 0 | 29 |
| Natural science | 0 | 40 |
| Language & ideas | 0 | 14 |

An edition can be on several shelves. The four [reading paths](studies/index.md#read-the-collection) give each addition one starting exercise, with 25 in mathematics, 37 in science, 39 in the history of ideas and psychology, and 34 in religious traditions. Eight [bibliographies](studies/index.md#editions-and-further-reading) add 160 further-reading entries with external access information. A record may cover a series, another translation or a related edition. These entries and the acquisition queue are excluded from the acquisition totals.

## Sources and limits

- **95 Gutenberg additions.** 78 EPUBs and 17 typeset PDFs. Of the EPUBs, 36 have a specific illustration requirement. Ten have a title-page credit absent from the package and therefore require exact bytes. [Editorial records](sources/editions.json) keep the imprint, contributors, RDF digest and file measurements. All 1,500 Gutenberg IDs in the catalog were checked against the [public RDF feed](https://www.gutenberg.org/cache/epub/feeds/), using the 15 November 2026 snapshot, SHA-256 `d7c7f28d5fdd8033f1f1c1e0da4b22a2eeac21eadf7a3f28080a8ee40b9c1050`. Only a small selection of books was requested.
- **17 other historical scans.** [Scan records](sources/scans.json) identify the witness, file and evidence. A work’s age alone did not decide its eligibility. Where the archive record carries a status mark, its scope matters. Image quality, reading order, OCR and missing leaves vary.
- **23 additional PDFs.** [The exact source records](sources/licensed.json) cover 12 CC BY 4.0, five CC BY-SA 4.0, one CC BY-SA 3.0, two GNU FDL 1.2 or later, two Public Domain Mark 1.0 and one US public-domain designation. A mark describes a status. Some figures and covers have separate terms. The reader retains the unmodified files. Consult [publication and rights](PUBLICATION.md) before any reuse. The review uses a US baseline for public-domain assessments. It does not clear the whole collection for redistribution or establish local rights everywhere.
- **Nine legacy metadata changes.** Two *Suraj Prakash* copies are undated. Scott’s *Hermetica* III is notes. Westcott’s *Sepher Yetzirah* is the 1893 second edition. Brönnle’s *Ḥayy* is abridged. The 1920 *Dream Psychology* combines two translations. The two *Vedānta Sūtras* entries now distinguish part from series number. The ninth is the hold below.
- **One acquisition hold.** In the [Kalisch scan](https://archive.org/details/sepheryezirahboo0000revd), PDF p. 5 gives the January 1974 twelfth reprint and p. 63 contains additional material. The 1877 title leaf does not establish rights to every page. The [hold record](sources/held.json) preserves the ID, source, past digest and explanation. New fetches and exports exclude the file. Existing owner copies and citations remain usable.
- **Link-only reading.** [Sikh and Indic sources](studies/references-indic.md) distinguish the Gurmukhi reading copy, manuscripts, historical selections, modern English translations and scholarship. [Jung and psychology](studies/references-psych.md) separate early editions from revisions and current research. Where a guide relies on an abstract or a later scholar’s account it identifies that limit. No claim is made to have read every book or collated entire manuscripts.

## Reading and preservation

The 50 Markdown files comprise **26 new studies**, four edition paths, eight bibliographies, eight chapters of prior questions, two source indexes, one [concordance](studies/concordance.md) and the main index. The following checks are worth trying.

1. In [Newton’s Moon calculation](studies/newton.md), compare the dates proposed for the two texts of the Tablet with the date of the first *Principia*. Draw the third-law pair on separate bodies. Then change the distance exponent and see which lunar estimate fails. The scanned volumes use different PDF counters.
2. In [the study of the two worlds](studies/microcosm.md), try Leonardo’s equilateral stance in paper. Check the tidal form factor for two coasts, then read Fludd on shared matter and Pipa on the seeker. Consider which claims could be settled by measuring a length.
3. In [the Freud comparison](studies/compilations.md), twelve-word matches shift from Eder to Brill between chapters III and IV. The method and the three file digests make the comparison repeatable.
4. In [the limestone and population study](studies/equilibrium.md), derive the thresholds from the figure caption, then compare a separate lecture diagram. Keep the discrepancy visible. There is no claim of a formal erratum or a measured forest threshold.

**Wireframe inventory.** The baseline contained no separately tracked static analysis wireframes. Two public JSON draft graphs supplied material for the interactive study tools. Authorship of individual annotations could not be established from the checkout. Both graphs were kept byte for byte and rendered into ordinary Markdown without importing either into personal study. The reading copies preserve 58 questions, 197 anchored claims, 92 source records and 309 directed links. The two original files remain in [seeds](seeds/README.md). The [study workspace](STUDY.md), editable board, reader and tour images remain. No personal wireframes, imports or notebooks were inventoried, converted or deleted.

The draft check matched nine of fourteen Gutenberg plain-text digests and all four pinned paper files. Eleven cited fragments in five regenerated texts moved by two lines at the checked passages. The concordance preserves both sets of locators. Metadata for 34 PubMed IDs was checked separately. Copy fidelity does not certify each draft interpretation.

## Verification

Checks used a fresh source checkout and disposable storage outside Git. The 203 downloaded editions comprised all 135 additions and 68 earlier editions, 136 EPUBs and 67 PDFs in all. They occupied 996,186,192 bytes, of which 770,638,748 were additions. The index contained 27,727 sections and pages, including 21,795 in the additions. The other 1,424 catalog records were outside this sample. Seventeen earlier Gutenberg EPUBs had regenerated. They passed the edition and rights checks and retained both digests. All 135 new files matched their recorded SHA-256. Repeating the selected sync with network acquisition disabled returned 203 cache hits.

- `python3 audit.py --baseline 4d132b3 --feed "$FEED" --library "$TEST_LIBRARY"` checks the catalog and feed, additions, preserved records, index, file hashes, Markdown destinations and passage targets. `python3 seed_markdown.py` checks reading-copy parity. The feed and test library are local inputs. Basic checks work without them.
- `python3 build.py` and `python3 verify.py` ran twice in a separate source tree containing just the sample. Never run a partial rebuild over the full working manifest.
- `python3 test_library_sync.py` covers interrupted fetches, pacing and cache reuse. `python3 -m unittest test_study test_research test_guides test_build_privacy` covers study, graph and privacy behavior. The synthetic checks include mixed personal libraries and legacy references to the held scan.
- `python3 test_reader_themes.py`, `python3 test_portable.py`, `python3 test_sol.py` and `python3 test_signed_package.py` exercise the reader, portable setup, socket actions and packaging. Signing tests use temporary keys only. See [CI](.github/workflows/reader-appearance.yml) for dependencies. The socket test also needs a populated sample.
- All 50 pages were checked at widths of 320, 390 and 1,080 pixels. The 990 internal links resolve. All 56 distinct supported Gutenberg fragments across 24 books matched both the HTML and the cached EPUBs. All 141 distinct matching PDF page targets in 36 files are in range. Correct bounds alone cannot establish that a page supports a claim.
- The guides cite 672 distinct external URLs excluding fragments. Checks combined source files, feed and article metadata, close readings and live requests. Of 296 ordinary HTTP checks, 31 gave a non-200 response or transport error and one returned a client challenge. These included publisher restrictions, redirects to access checks and timeouts. Several were checked through indexed passages or other institutional records. Access to all external pages remains unverified.

**Installation test.** Linux, Python 3.12, Poppler 26.05, Chromium 156 and Sol at `b43c3b95e4664198ef3bd154842953b7fa28aba3`. A temporary host and a second authenticated Sol node used direct loopback transport. Tests entered through the installed host app and the paired hosted-app route at desktop and phone widths. They checked all edition shortcuts, illustrated EPUB passages, Gurmukhi ang 695, the two Newton volumes, full-text search, edition switching and an app-only update with highlights, saved positions and study state retained. No external book or guide requests were needed during reading.

A paired PDF preview timed out once under concurrent load. Repeated runs loaded the page. During an app replacement, one readiness probe returned 502 and the next succeeded. The optional Sol navigation endpoint can return 404 on the peer. Some inline styling in historical EPUBs is limited by Sol’s content policy. The checks did not use an owner’s computer, personal library, physical phone or cross-network pairing. No version bump, public release or merge was performed.
