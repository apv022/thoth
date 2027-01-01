# Thoth

<img src="sol/icon.svg" width="64" height="64" alt="Thoth ibis logo">

A multilingual, offline EPUB and PDF reading room. Install it on a computer running
[Sol](https://github.com/apv022/sol), browse a source-reviewed collection, search the downloaded
text, and read from your own paired devices. Private imports stay on the host.

This checkout includes the [study guides](studies/index.md), reader code, [source logs](sources/),
[edition catalog](catalog.json) and [acquisition queue](queue.tsv). Books stay outside Git. In a first-time normal Sol install,
the library lives under the host's private Sol appdata (usually
`~/.local/share/sol/appdata/thoth/managed/`). A separate standalone developer collection uses
`library/local/books`. See [publication and rights](PUBLICATION.md) before redistributing files.
There is no account, CDN or public service required to read cached books.

**Start with one question.** [What falls when the Moon goes round?](studies/newton.md)
compares Newton's translation of the Emerald Tablet with a calculation anyone can
repeat. Or [read a hymn at ang 695](studies/sikh.md),
[inspect the change of translator inside a Freud edition](studies/compilations.md)
or [draw a pentagon](studies/geometry.md).
The [reading paths](studies/index.md#read-the-collection) give a passage or exercise for
each addition. [Collection workflow](COLLECTION.md) · [Review and limits](REVIEW.md)

**Source preview.** Start with a shelf to narrow the library, then filter by language or format. These views use the standalone reader with 50 synthetic catalog entries and typographic covers. No books were downloaded.

<p align="center">
<a href="docs/tour/thoth-desktop.webp"><img src="docs/tour/thoth-desktop.webp" alt="Reading room with a shelf of fictional science titles" width="75%"></a>
<a href="docs/tour/thoth-mobile.webp"><img src="docs/tour/thoth-mobile.webp" alt="Reading room at phone width" width="21%"></a>
</p>

## Install on a Sol host

The guides and selection options below describe this checkout. They require its source on the host. There is no new signed release.

On the computer where books should live, install and start Sol. You need Git, Python 3.11+
with SQLite FTS5, and Poppler (`pdftotext` and `pdftoppm`) for PDFs. On Ubuntu,
`sudo apt install git python3 poppler-utils` provides the runtime tools. No GitHub CLI or token is
required. Run this as the same OS user who owns the running Sol node:

```sh
git clone https://github.com/apv022/thoth.git
cd thoth
python3 thoth.py install --app-only
```

Check `sol apps` on the host. If the host has a desktop browser, `sol open thoth` opens the
local app. From a separate device paired to the same Sol identity, choose **Apps → Thoth**
and its host location. Paired access needs a Sol version supporting `paired_ui` and a reachable
host; it does not download the whole library onto the phone or publish a public service.

For a first read, choose **Get books**, find one EPUB and check the rights in your jurisdiction before downloading it. Open the cached edition and search for a phrase with **Search inside books**. You can also [import your own book](#private-imports). The command above stages the reader without downloading the collection.

### Choose a study or one book

Open **Study guides** in the sidebar or phone drawer. Search by word, title or source.
Use **Save Markdown** to take a guide away. The index and guides work offline
even before you have books. The portable setup screen also links to the guides.
For a local look from a fresh source checkout, run `python3 reader.py` and
open [Study guides](http://127.0.0.1:8787/guides.html). This uses the separate
standalone library and leaves Sol appdata alone. External records require a connection.

Use **Read locally** beside a citation to open the host’s matching edition. A direct
PDF page or verified EPUB passage is a temporary lookup. Following it leaves your
saved section alone until you turn a page or change sections. A general citation
opens the book at your usual place. Open the title to compare other cached volumes
and translations. A common work title does not imply common pagination.

If an edition is missing, check the source and terms first. From this checkout on the
Sol host, use its exact ID from a reading path. Repeat `--edition` to acquire a pair.
The following example selects Thompson’s illustrated *On Growth and Form* and
Best’s *Introducing Mathematical Biology*.

```sh
python3 thoth.py update --edition 55264 --edition best-mathematical-biology
```

This also works for a first `install`. Unknown or held IDs stop selection before any
book is requested. `--shelf` instead matches a substring of a category or topic.
For example, `python3 thoth.py update --shelf 'Projective geometry' --workers 1`
gets Lehmer’s illustrated text. **Get books** retains its individual Gutenberg EPUB
workflow. Use the host command for reviewed PDFs.

### Optional full collection

Run the following from the same checkout only if you want the full catalog. The first acquisition can transfer several GiB. Check local rights first. You can read as books arrive. Later runs acquire missing or changed editions.

```sh
git pull --ff-only && python3 thoth.py update
```

To refresh just the reader, use `python3 thoth.py update --app-only`.
For a focused shelf, use `python3 thoth.py update --shelf Sikh` or `python3 thoth.py update --shelf Psychology`; this retains other cached books. See [Psychology reading paths and modern references](PSYCHOLOGY.md).
You can open the reading room while acquisition runs. If you stop it, rerun the update to resume.

A default pool of four network workers stages downloads in parallel, with a minimum one-second interval between requests to each source family, one transactional verifier/writer, and no new requests after HTTP 429 or a 503 with Retry-After. Interrupted updates safely resume. Use `--workers 1` for serial mode. The same private library is reused. Every managed file is checked against its recorded checksum; only missing, corrupted or changed source revisions are fetched. Pinned scanned PDFs must match their reviewed SHA-256 exactly. Regenerated Gutenberg EPUBs must retain the previously reviewed ID, explicit U.S. public-domain statement, title, author, translator and language; the downloaded checksum and source catalog checksum are recorded separately. Existing archives, user-imported books and good cached editions are not removed. A prior direct-install library path is retained; prior portable `v1.0.0`/selected caches are adopted in place.


### Sikh collection

The **Sikh** selection includes the 1,430-ang Gurmukhi reading PDF, 1899 Gurmukhi
and 1927 Devanagari witnesses, the six volumes of Macauliffe’s 1909 *The Sikh
Religion*, Cunningham’s 1849 history and Trumpp’s contested partial translation.
The 2008 reading PDF has spot-checked numbering. It contains the original text
without an English translation. Macauliffe includes historical translations and
biographies. For a comparison with Manmohan Singh and modern scholarship, follow
[the Pipa study](studies/sikh.md) and [edition notes](studies/references-indic.md).

Read Bhai Vir Singh’s *Tarel Tupke* (1921, gaps and repeated pages) beside his
1925 play. Compare the manuscript of *Sri Nanak Prakash* with two *Suraj Prakash*
witnesses and Jvala Singh’s historical study. The dates of composition do not date
the copies. Check the images for damaged leaves and page numbers. OCR is uneven.
Complete modern English translations remain reading links pending edition and
permission checks.

To install or update only this shelf:

```sh
python3 thoth.py update --shelf Sikh
```

The source ledger preserves the archive links; additional leads are in [the queue](queue.tsv). Copyright for the historical scans was reviewed using the original publication dates and creator dates, not the date supplied by an uploader. The Canadian term extension on 30 December 2022 did not revive already expired protection ([CIPO guide](https://ised-isde.canada.ca/site/canadian-intellectual-property-office/en/guide-copyright?wbdisable=true)). Exact modern translations, modern commentary and later re-editions require their own review.


### Book covers

Thoth loads covers as you browse. It uses a local EPUB’s declared cover image or a thumbnail of the first PDF page. Missing, unsupported and remote artwork gets a typeset cover using the edition title and author. Thoth never queries an online cover service. The original book, catalog, index, reading positions and highlights are unchanged.

Open the title in the reader for a larger cover and the edition ID. **Use typography** keeps the typeset design for that edition across clients. **Refresh from book** clears that choice and rebuilds local artwork. From the checkout, replace `EDITION_ID` with the local ID and run `python3 thoth.py cover EDITION_ID type` or `python3 thoth.py cover EDITION_ID refresh`. Reload open shelves after CLI changes.

The private `.thoth-covers/` directory beside the local catalog holds these choices and up to 256 recently used entries with at most 32 MiB of image data. Updated files are detected automatically. Poppler renders PDFs. If Pillow is installed, Thoth downsizes embedded PNG, JPEG or WebP images up to 8 MiB and 20 megapixels. Without Pillow it serves embedded raster files up to 2 MiB directly. Only use and share editions and artwork you have rights to.

### Reading room navigation

Choose **Enter fullscreen** beside Actions to hide the library and read with compact page controls. Use **Exit fullscreen** or Escape to return. Where native fullscreen is unavailable, the reader fills the available app window. To focus on indexed PDF text, expand **Page text** before entering fullscreen.

Thoth uses a black desktop category sidebar, per-category cached edition counts, a slide-in left mobile sidebar (open with the floating menu button or rightward edge swipe; close with the close button, backdrop, leftward swipe or Escape) and recent books saved only in the current browser. Selecting a shelf scopes metadata and full-text search before the result limit is applied. The app and reading pages always use dark mode, irrespective of the device preference. In the reader, arrow buttons, unmodified keyboard arrows, and horizontal mobile swipes move between PDF pages or EPUB spine sections (not artificial EPUB pages). Vertical scrolling, text selection and pinch/zoom remain available. The original PDF remains accessible for exact colors and native viewer tools. Your existing highlights, reading positions, private library and book files are preserved when upgrading.

### Jung and Hermetic alchemy editions

The **Jung** shelf contains the early English *Psychology of the Unconscious* (1916 Hinkle), *Collected Papers on Analytical Psychology* (1920 second edition reprint edited by Long), *The Theory of Psychoanalysis* (1915), *Psychological Types* (1923 Baynes PDF and 1921 original German EPUB), and *The Psychology of Dementia Praecox* (1909 Peterson and Brill PDF). James Oppenheim's 1925 *The Psychology of Jung* is a historical introduction, not a work by Jung. These historical editions were checked against their actual imprint or original public library metadata. Jung died in 1961; the named translators/editors' copyrights also expired in Canada before the 2022 term extension. Later revised texts, modern translations, and the posthumous *Red Book* are not automatic downloads; see [the acquisition queue](queue.tsv).

The restored **Alchemy** shelf includes Cornell's 1920 *Splendor Solis* (J.K., attributed Julius Kohn; original 22 monochrome allegorical plates, seven treatises and notes). It is an illustrated scan, not a modern color edition. The original Cornell scan explicitly identifies the restrictions as none known in the U.S.; [Wellcome's manuscript catalogue](https://wellcomecollection.org/works/qwhc3byd) establishes anonymous 1920 publication, and [its catalogued Kohn record](https://wellcomecollection.org/works/w6wyf6p8) gives death in 1934. The scan is pinned by SHA-256.

To acquire just Jung:

```sh
python3 thoth.py update --shelf Jung
```

A normal `python3 thoth.py update` also downloads any missing catalogued Hermetic works, preserving cached and private books.

### Private imports

```sh
python3 thoth.py import /path/to/book.pdf /path/to/book.epub
python3 thoth.py import-bundle /path/to/private-books.zip
```

Books are copied and indexed locally, deduplicated by SHA-256, and marked private. A `thoth-private-import-v1` bundle is validated against its manifest (all sizes and SHA-256 digests, no unexpected paths) before importing; original Markdown/text sources are preserved privately in `import-sources/`. They never enter the tracked source catalog or Git. Use only material you have the right to keep/read. Personal metadata is private. To add a genuinely redistributable source to the shared catalog, use the documented edition-review process below; after a reviewed metadata update, `thoth.py update` acquires only new or changed editions. Do not commit your private imports.

### One book at a time

A portable Sol app may instead be installed without bulk acquisition. Its Get books page searches the reviewed EPUB metadata and permits an explicit individual source download after checking local rights. No GitHub CLI or library ZIP is needed for this path. The complete historical ZIP import is still optional if you have both pinned archives and no current private library to replace.

## Read and search

Open Thoth in Sol on the host or an eligible paired device. Search and reading of cached books
work offline on the host; paired devices still need their connection to it. External source links
need internet access. The reader does not redistribute book files through a public endpoint.

- Browse by category, tradition or topic, language and format. An edition can appear on several shelves. The default order puts EPUBs first.
- Type to filter catalog details. Enable **Search inside books** and press Enter to include matching passages. A result opens at the first matching section or PDF page returned. Search uses token phrases or literal substrings for Chinese and Japanese. Very common searches are capped at 4,000 matching sections or 1,500 substring matches. A narrower phrase can surface more books.
- Use the section menu or links inside an EPUB. The reader remembers your section. Select a passage and choose **Highlight selection**. **Highlights** lists saved passages for this edition. These use browser local storage and the CSS Highlight API. Use a current Chromium browser, Firefox or Safari. Clearing site data removes saved passages.
- Open the title disclosure for credits, rights and SHA-256. **Export citation** saves CSL JSON. Related scans can have different dates, translations and pagination. Cite the edition you consulted. PDFs use the browser's own viewer and annotation tools. Search coverage depends on their text layers.
- The reader always uses a dark page theme. Dark EPUB pages recolor text and background without filtering images or changing saved highlights. Dark PDF previews use Poppler's optional `pdftoppm` on the Thoth host. They render text PDFs and scans page by page, with page controls, zoom and indexed text where available. Images in dark PDF previews are also recolored; use **Open original PDF** for exact colors, the native viewer's full tools and annotations. The original is never changed. No CDN, internet request or new Python package is used.
- User-owned books and OCR sources remain outside the Git checkout. The [reading list](READING-LIST.md) includes bibliographic leads that may require rights checks.

### Older standalone archives (optional)

If you already have both verified `Thoth-reader.zip` and `Thoth-pages.zip` archives, extract them
into a permanent directory, merging their Thoth folders. The first contains the reader, EPUBs and
index; the second contains PDFs. Use Python 3.11+ and SQLite FTS5. From that directory:

```sh
python3 reader.py
```

Open [the loopback reading room](http://127.0.0.1:8787/) on that computer. No Sol installation is
required for this old standalone collection. The source-only repository does not ship those
historical archives, so a new install should use `thoth.py install` above.

## Rebuild from a Git checkout (for catalog maintainers)

Use Python 3.11+, curl and Poppler's `pdfinfo` and `pdftotext`. Allow several GB of free space. From this directory run the following commands in order.

```sh
mkdir -p library/local
curl -fL https://www.gutenberg.org/cache/epub/feeds/rdf-files.tar.bz2 -o library/local/feed.tar.bz2
python3 rights.py library/local/feed.tar.bz2
python3 fetch.py
python3 build.py
python3 verify.py
python3 reader.py
```

The feed and fetch steps require a network connection. **Use a clean, separate
checkout for rebuilds.** `build.py` replaces the catalog and queue with what it
can verify locally, including when that directory is incomplete. Keep the source
manifest for comparison. Use the [collection workflow](COLLECTION.md) to review
digests, imprints, illustration counts, public study copies and missing IDs.
An ordinary reader update never requires a source rebuild.

## Sources and scope

The rights baseline is the United States. Check the law where you use the files. Each numeric Gutenberg ID identifies one digital edition, including its translation. The coordinator checks the [Gutenberg RDF feed](https://www.gutenberg.org/cache/epub/feeds/) for an explicit US public-domain statement and requires a matching ID and rights statement in each EPUB package. EPUB files retain the original Gutenberg notices. The mirror fetcher starts at most one request per second with four workers, stops scheduling on HTTP 429 and leaves failures for later review. Scans and typeset PDFs use a serial download with checksum pinning.

- [Gutenberg records](sources/editions.json) add reviewed imprints, credits and checks for illustrations to the selection logs. [Historical PDFs](sources/scans.json) and [other reviewed PDFs](sources/licensed.json) retain their own evidence, notices and checksum pins. [Held records](sources/held.json) retain the ID and digest for existing copies. They cannot be fetched.
- The manifest uses the digital issue date for Gutenberg files and the printed edition date for scans. Empty creator or translator fields mean no corresponding credit was identified. Some traditional works have no single author. Metadata reflects the sources and may contain historical terminology. Publicly authored accounts and published folktales reflect particular tellers, editors and translators. Do not infer community endorsement from copyright status.
- The queue includes unresolved access, attribution, cultural sharing and licensing questions. Keep uncertain titles as references. See [how to add an edition or study](COLLECTION.md).

## Packaging

Run `python3 bundle.py ../exports` after verification in the Git checkout. Choose a fresh output directory. This produces two ZIPs with SHA-256 sidecars, checks every ZIP member and enforces the [GitHub release asset limit](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) of less than 2 GiB per asset. Keep both archives outside the repository. [GitHub's regular Git file limit](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) is 100 MiB. The collection runs entirely locally once extracted.

## Install a rebuilt or archived collection in Sol

The normal install is `thoth.py install` above. For a separately rebuilt library, or both older
verified archives already extracted to one permanent directory, run these commands in that
collection's Thoth directory with Python 3.11+ and the Sol CLI on PATH.

```sh
python3 install_sol.py
sol apps
```

Open **Thoth** in Sol. The installer stages the UI, manifest and Python socket host and calls `sol app install`. It records the absolute local library path. Keep the extracted folder and Python interpreter in place. Rerun the installer after moving the library or updating Thoth. Sol manages the process. No standalone reader process is needed. The manifest declares paired UI support so the owner’s paired Sol devices can open the app on its host (on Sol versions supporting `paired_ui`). Requests still require the daemon’s verified `Sol-Self: 1` header. No public service, feed, folder, network or sharing permissions are requested. Highlights and reading positions are private to the browser origin. Installing does not copy books or synchronize them to other devices.

The four book-reading actions support Sol dry runs and JSON output. Search accepts optional query, language code, category, full-text flag and offset, with 25 results per page. Section numbers start at one. Run `sol do thoth.search --help` for generated options.

```sh
sol do thoth.search --query Plato --json
sol do thoth.edition --id 33504 --json
sol do thoth.read --id 3300 --section 3 --json
sol do thoth.cite --id 3300 --json
```

Run `python3 test_sol.py` on a Unix host to exercise the app's socket and caller checks against the downloaded library. The test uses a disposable app directory without modifying a Sol profile.

### Sol-managed reader updates

The [signed package guide](sol/RELEASE.md#signed-sol-sdk-builds) describes the optional Linux and macOS release path. Source installations keep using the commands above. There is no bundled publisher key or automatic enrollment. With a verified signed installation, use `sol update --apps --check` and then `sol update --apps` on the host. A checkout's `python3 thoth.py update` still refreshes books but leaves the managed reader in place.

### Portable Sol installation

See [the release guide](sol/RELEASE.md) for direct installation with Sol and first-run library import. To build your own portable directory and tarball run `python3 package_sol.py ../thoth` with a fresh destination, then `sol app install ../thoth`. The current app version is 1.1.1; data remains the separately pinned v1.0.0 ZIP format. Rebuilding the library changes the ZIP checksums; to use a rebuilt collection install directly from its checkout with `python3 install_sol.py`. No GitHub CLI is needed at runtime. The historical release filenames and checksums are not proof that release assets are currently available.

Build application-only packages with `python3 package_sol.py /path/to/new/thoth`; do not publish personal or unverified book files.

## Verification and limitations

Run `python3 audit.py` for read-only catalog and study checks.
Run `python3 test_library_sync.py` to check incremental acquisition, cache reuse, concurrency,
source rate limits and private imports with disposable fixtures. CI also exercises reader appearance,
paired-proxy CSP and EPUB/PDF rendering. This is not a guarantee that every source is reachable,
that every historical scan has a usable OCR text layer, or that a particular physical Android device
has working paired-app access. Inspect the book's edition notice and checksum before citing it.

## License

Thoth's application code is licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0). The authentic G26 ibis glyph outline is derived from Noto Sans Egyptian Hieroglyphs (SIL OFL 1.1); see [glyph notice and license](sol/ICON-LICENSE.txt). The book texts, scans, translations, source metadata, and any third-party materials retain their own rights and attribution; this software license does not relicense them. The catalog's U.S. public-domain statements do not establish worldwide redistribution rights. Keep the original source and notices attached, and review [publication and rights](PUBLICATION.md) before distributing edition files.

## Collection selection

The default acquisition catalog excludes works primarily devoted to Vodou/Voodoo, Vodun, Juju, Obeah, related ritual magic, general African history, African Christianity (including Ethiopian Christianity), and Rastafari. Ancient Egyptian religion and esotericism remain included, as do unrelated regional folktales and economics, philosophy and other books irrespective of author identity. The Ethiopian Christianity entry *Vida de Takla Haymanot* (Gutenberg 28692) was removed from the default catalog and source selection; no other title/tag matches were found. General U.S. Black social history, abolition histories and slavery autobiographies are outside this collection's reading scope. Twelve such works (including *Up from Slavery*, Gutenberg 2376) were removed from the default selection. Selection is by subject, not an author's background; works principally devoted to political economy or labor remain, as do unrelated philosophical and interdisciplinary titles. This is a catalog selection policy, not an instruction to delete or alter any user's existing or private books.

## Personal study

Choose **Personal study** for the existing Study · Wireframes workspace.
The [earlier public questions](studies/index.md#earlier-questions) are readable
as Markdown without importing anything. The original public graphs remain in
[seeds](seeds/README.md). Draw on the personal
canvas or queue a bounded research pass. Thoth owns the graph, layout, drafts,
jobs and history in the host's private appdata. A separate repository is optional.
Browser annotations and bookmarks stay in that browser.

```sh
git pull --ff-only && python3 thoth.py update --app-only
# Optional one-time local seed
python3 thoth.py study import ~/Downloads/Thoth-study-seed.json --drafts
```

See [Study and research workflow](STUDY.md) for sketching, private storage,
scoped agent actions, review, evidence validation and standalone export.
