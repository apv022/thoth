# Thoth

<img src="sol/icon.svg" width="64" height="64" alt="Thoth ibis logo">

A multilingual, offline reading room. The local collection lives in `library/local/books`. The Git checkout carries the reader, acquisition logs, [edition catalog](catalog.json), [acquisition queue](queue.tsv). The fetched EPUBs, PDFs and search database stay outside Git. The source repository does not contain book files or legacy OCR. See [publication and rights](PUBLICATION.md).

## Install on a Sol host (v1.0.2)

Clone the public source with `git clone https://github.com/apv022/thoth.git` and enter the `thoth` directory. Use Python 3.11+ with SQLite FTS5, Sol on the PATH, and Poppler (`pdftotext` and `pdftoppm`) for PDFs. On Ubuntu `sudo apt install python3 poppler-utils` provides the runtime tools. No GitHub CLI is required.

```sh
python3 thoth.py install
```

This stages the reader immediately, then acquires the reviewed source catalog into the host's private Sol appdata. The initial full acquisition is several GiB and may take a while; the reading room is usable progressively as books finish. Check rights for your jurisdiction before acquiring. No public Sol service is created. The source catalog is metadata, not redistributed books. Source outages, changed editions, checksum mismatches or rate limits remain pending rather than silently substituting content.

After updating the source checkout:

```sh
python3 thoth.py update
```

A default pool of four network workers stages downloads in parallel, with a minimum one-second interval between requests to each source family, one transactional verifier/writer, and no new requests after HTTP 429 or a 503 with Retry-After. Interrupted updates safely resume. Use `--workers 1` for serial mode. The same private library is reused. Every managed file is checked against its recorded checksum; only missing, corrupted or changed source revisions are fetched. Pinned scanned PDFs must match their reviewed SHA-256 exactly. Regenerated Gutenberg EPUBs must retain the previously reviewed ID, explicit U.S. public-domain statement, title, author, translator and language; the downloaded checksum and source catalog checksum are recorded separately. Existing archives, user-imported books and good cached editions are not removed. `--app-only` skips the bulk acquisition. `--shelf Sikh` limits acquisition to editions tagged with a matching category or tradition, while preserving every other cached and private book. A prior direct-install library path is retained; prior portable `v1.0.0`/selected caches are adopted in place.


### Sikh collection
The Sikh shelf includes all six volumes of Max Arthur Macauliffe's 1909 *The Sikh Religion* (historical English translations alongside biographies, not a complete English Guru Granth Sahib); a full original Gurmukhi reading PDF with all 1,430 numbered angs, plus 1899 Gurmukhi and 1927 Devanagari historical witnesses; a 1925 original Punjabi play by Bhai Vir Singh; two Suraj Prakash manuscript witnesses; Cunningham's 1849 history and Trumpp's partial 1877 translation (historically contested). The manuscript witnesses and aged printed scans have uneven OCR, damaged or obscured pages and historical pagination; use the separate, 2008 original-only typeset Guru Granth Sahib PDF for standard ang navigation. This latter file has 1,430 pages and spot-checked numbering; it is not a line-by-line scholarly collation. It includes Japji Sahib at the opening and no English translation. PDF images remain authoritative for the facsimiles. New scans carry checked edition evidence and pinned SHA-256 digests. The full modern English translation, a fully searchable validated Gurmukhi Unicode transcription, and several newer Bhai Vir Singh reprints remain rights/provenance review leads rather than automatic downloads.

To install or update only this shelf:

```sh
python3 thoth.py update --shelf Sikh
```

The source ledger preserves the archive links; additional leads are in [the queue](queue.tsv). Copyright for the historical scans was reviewed using the original publication dates and creator dates, not the date supplied by an uploader. The Canadian term extension on 30 December 2022 did not revive already expired protection ([CIPO guide](https://ised-isde.canada.ca/site/canadian-intellectual-property-office/en/guide-copyright?wbdisable=true)). Exact modern translations, modern commentary and later re-editions require their own review.

### Private imports

```sh
python3 thoth.py import /path/to/book.pdf /path/to/book.epub
python3 thoth.py import-bundle /path/to/private-books.zip
```

Books are copied and indexed locally, deduplicated by SHA-256, and marked private. A `thoth-private-import-v1` bundle is validated against its manifest (all sizes and SHA-256 digests, no unexpected paths) before importing; original Markdown/text sources are preserved privately in `import-sources/`. They never enter the tracked source catalog or Git. Use only material you have the right to keep/read. Personal metadata is private. To add a genuinely redistributable source to the shared catalog, use the documented edition-review process below; after a reviewed metadata update, `thoth.py update` acquires only new or changed editions. Do not commit your private imports.

### One book at a time

A portable Sol app may instead be installed without bulk acquisition. Its Get books page searches the reviewed EPUB metadata and permits an explicit individual source download after checking local rights. No GitHub CLI or library ZIP is needed for this path. The complete historical ZIP import is still optional if you have both pinned archives and no current private library to replace.

## Read the downloaded collection

Extract both `Thoth-reader.zip` and `Thoth-pages.zip` into the same folder, merging their Thoth directories. The first contains the reader, EPUBs and index. The second contains the PDFs. In the directory containing this README, use Python 3.11 or newer with SQLite FTS5.

```sh
python3 reader.py
```

Open [the reading room](http://127.0.0.1:8787/) in a recent browser. The server listens only on this computer. It uses no CDN or network services. Source links need an internet connection. You can also open the files in your preferred EPUB or PDF app.

- Browse by category, tradition or topic, language and format. An edition can appear on several shelves. The default order puts EPUBs first.
- Type to filter catalog details. Enable **Search inside books** and press Enter to include matching passages. A result opens at the first matching section or PDF page returned. Search uses token phrases or literal substrings for Chinese and Japanese. Very common searches are capped at 4,000 matching sections or 1,500 substring matches. A narrower phrase can surface more books.
- Use the section menu or links inside an EPUB. The reader remembers your section. Select a passage and choose **Highlight selection**. **Highlights** lists saved passages for this edition. These use browser local storage and the CSS Highlight API. Use a current Chromium browser, Firefox or Safari. Clearing site data removes saved passages.
- Open the title disclosure for credits, rights and SHA-256. **Export citation** saves CSL JSON. Related scans can have different dates, translations and pagination. Cite the edition you consulted. PDFs use the browser's own viewer and annotation tools. Search coverage depends on their text layers.
- **Page theme** in the reader offers System, Light and Dark. It is saved in this browser. Dark EPUB pages recolor text and background without filtering images or changing saved highlights. Dark PDF previews use Poppler's optional `pdftoppm` on the Thoth host. They render text PDFs and scans page by page, with page controls, zoom and indexed text where available. Images in dark PDF previews are also recolored; use **Open original PDF** for exact colors, the native viewer's full tools and annotations. The original is never changed. No CDN, internet request or new Python package is used.
- User-owned books and OCR sources remain outside the Git checkout. The [reading list](READING-LIST.md) includes bibliographic leads that may require rights checks.

## Rebuild from a Git checkout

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

The feed and fetch steps require network access. Run just `python3 build.py` to regenerate the index from local files and the saved eligibility list. Only rebuild from a complete local directory if you want to preserve the full manifest. The build rewrites the manifest and queue to reflect available files. Verification reads every file and checks the search database. Compare with the original Git manifest if you need a specific historical conversion. Gutenberg regenerates EPUBs periodically.

## Sources and scope

The rights baseline is the United States. Check the law where you use the files. Each numeric Gutenberg ID identifies one digital edition, including its translation. The coordinator checks the [Gutenberg RDF feed](https://www.gutenberg.org/cache/epub/feeds/) for an explicit US public-domain statement and requires a matching ID and rights statement in each EPUB package. EPUB files retain the original Gutenberg notices. The mirror fetcher starts at most one request per second with four workers, stops scheduling on HTTP 429 and leaves failures for later review. Scans and typeset PDFs use a serial download with checksum pinning.

- [Source logs](sources/) map each lane's Gutenberg IDs to traditions. Look up IDs at `https://www.gutenberg.org/ebooks/ID`. The follow-ups cover Chinese classics, Finnic oral poetry, Sufism, Theosophy, labor and syndicalism. [PDF evidence](sources/scans.json) records the scanned imprint or Gutenberg edition and rights basis, including the named translation when credited.
- The manifest uses the digital issue date for Gutenberg files and the printed edition date for scans. Empty creator or translator fields mean no corresponding credit was identified. Some traditional works have no single author. Metadata reflects the sources and may contain historical terminology. Publicly authored accounts and published folktales reflect particular tellers, editors and translators. Do not infer community endorsement from copyright status.
- The queue includes unresolved access, attribution, cultural sharing and licensing questions. Recheck these before adding material. Keep uncertain titles as links. To add an eligible Gutenberg edition, append its ID and tradition as tab-separated fields to a lane log, then repeat the acquisition steps. For a new PDF, review the exact edition and download permissions first, then record the evidence and checksum in the PDF log.

## Packaging

Run `python3 bundle.py ../exports` after verification in the Git checkout. Choose a fresh output directory. This produces two ZIPs with SHA-256 sidecars, checks every ZIP member and enforces the [GitHub release asset limit](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) of less than 2 GiB per asset. Keep both archives outside the repository. [GitHub's regular Git file limit](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) is 100 MiB. The collection runs entirely locally once extracted.

## Install in Sol

On the computer running Sol, extract both archives into one permanent directory. From the extracted Thoth folder run these commands with Python 3.11+ and the Sol CLI on your path.

```sh
python3 install_sol.py
sol apps
```

Open **Thoth** in Sol. The installer stages the UI, manifest and Python socket host and calls `sol app install`. It records the absolute local library path. Keep the extracted folder and Python interpreter in place. Rerun the installer after moving the library or updating Thoth. Sol manages the process. No standalone reader process is needed. The manifest declares paired UI support so the owner’s paired Sol devices can open the app on its host (on Sol versions supporting `paired_ui`). Requests still require the daemon’s verified `Sol-Self: 1` header. No public service, feed, folder, network or sharing permissions are requested. Highlights and reading positions are private to the browser origin. Installing does not copy books or synchronize them to other devices.

The four read-only actions support Sol dry runs and JSON output. Search accepts optional query, language code, category, full-text flag and offset, with 25 results per page. Section numbers start at one. Run `sol do thoth.search --help` for generated options.

```sh
sol do thoth.search --query Plato --json
sol do thoth.edition --id 33504 --json
sol do thoth.read --id 3300 --section 3 --json
sol do thoth.cite --id 3300 --json
```

Run `python3 test_sol.py` on a Unix host to exercise the app's socket and caller checks against the downloaded library. The test uses a disposable app directory without modifying a Sol profile.

### Portable Sol installation

See [the release guide](sol/RELEASE.md) for direct installation with Sol and first-run library import. To build your own portable directory and tarball run `python3 package_sol.py ../thoth` with a fresh destination, then `sol app install ../thoth`. The current app version is 1.0.2; data remains the separately pinned v1.0.0 ZIP format. Rebuilding the library changes the ZIP checksums; to use a rebuilt collection install directly from its checkout with `python3 install_sol.py`. No GitHub CLI is needed at runtime. The historical release filenames and checksums are not proof that release assets are currently available.

Build application-only packages with `python3 package_sol.py /path/to/new/thoth`; do not publish personal or unverified book files.

## License

Thoth's application code is licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0). The authentic G26 ibis glyph outline is derived from Noto Sans Egyptian Hieroglyphs (SIL OFL 1.1); see [glyph notice and license](sol/ICON-LICENSE.txt). The book texts, scans, translations, source metadata, and any third-party materials retain their own rights and attribution; this software license does not relicense them. The catalog's U.S. public-domain statements do not establish worldwide redistribution rights. Keep the original source and notices attached, and review [publication and rights](PUBLICATION.md) before distributing edition files.

## Collection selection

The default acquisition catalog excludes works primarily devoted to Vodou/Voodoo, Vodun, Juju, Obeah, related ritual magic, general African history, African Christianity (including Ethiopian Christianity), and Rastafari. Ancient Egyptian religion and esotericism remain included, as do unrelated regional folktales and unrelated Black American works. The Ethiopian Christianity entry *Vida de Takla Haymanot* (Gutenberg 28692) was removed from the default catalog and source selection; no other title/tag matches were found. This is a catalog selection policy, not an instruction to delete or alter any user's existing or private books.
