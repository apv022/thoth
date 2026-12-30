# Bibliotheca Solis · Library of the Sun

This review build evolves Thoth in place. The installed ID, executable, routes, action names, appdata and localStorage keys stay compatible. The [Bibliotheca Solis mark](sol/icon.svg) uses the geometry of Lapis Philosophorum. The catalog covers your local books and a limited cache of imported open records. A result does not imply that a digital file exists or that its text or artwork can be redistributed.

Try [Discover across independent catalogs](PEERS.md) with `python3 demo_peers.py`. Remote search stays off unless peers are configured and selected. Use **Show covers** for opt-in viewport artwork and edition details for the provider or fallback status.
To save only the provider pages you need, follow the [selective offline indexing guide](PEERS.md#index-only-the-provider-pages-you-use).

For authorized operator snapshots, offline provider formats and unsupported sources, see [Catalog sources](SOURCE_COVERAGE.md).

## Try it without a Sol installation

From the checkout, with Python 3.11+ and SQLite FTS5, run these commands in one shell.

```sh
demo="$(mktemp -d)"
python3 bibliography.py --profile "$demo" import samples/open-catalog.json
python3 bibliography.py --profile "$demo" import samples/open-catalog.json
python3 bibliography.py --profile "$demo" search Japji
python3 bibliography.py --profile "$demo" serve
```

The two imports add two records and then zero. Visit the printed loopback address in a browser. Search **ਜਪੁਜੀ**, **Japji**, **Nanak Jap** or **First Impressions**. Select the title for details and copy the address to link to an edition. Select a readable cover in Read now to open the original two-section CC0 reading sample. Advance to the second section and return via Recent. No account, key, extension, CDN or relay is required.

The hosted reader builds a disposable sample in a temporary directory. Its HTTP allowlist serves the shared UI, sample chapters, open metadata and sample passage search. It cannot serve arbitrary files, private libraries, setup, cover edits or study actions. The public profile must contain only reviewed public metadata. Each client keeps progress in its own browser. A hosted reader needs a connection to its host. The server can see queries and client IPs. The built-in handler omits access logs. For a future internet deployment, use a dedicated origin, TLS reverse proxy, request and concurrency limits, and a logging policy. The included loopback service is for evaluation.

## Sol mode

In a source-installed Sol profile, omit `--profile` to target the open metadata database in the same `SOL_DIR/appdata/thoth` used by the existing host. The default profile follows the platform convention in install_sol.py. Use a disposable SOL_DIR during development. Open Bibliotheca Solis from Apps and reload after imports. Sol owner verification still guards access. Existing thoth.search and thoth.edition include discovery records, with zero sections and a null file for metadata-only results. The thoth.read action still requires a real local edition. The standalone developer reader uses its local library root for the sidecar. Never expose reader.py or the Sol socket as a public server.

The local catalog and page index are unchanged. The reading shelf stays private to the current browser origin. The web UI combines the private catalog with the sidecar at display time and retains local reading IDs. Matching identifier, title, language and format prefer a readable local copy. No open record is inserted into the file-serving allowlist. The UI uses the existing full-text passage index for Inside books and FTS5 for open metadata. Search can continue while relays are offline. Source links leave the site only on deliberate navigation.

## Provenance and backups

The fixture uses structured [Wikidata CC0 metadata](https://www.wikidata.org/wiki/Wikidata:Licensing) for [Pride and Prejudice](https://www.wikidata.org/wiki/Q170583) and [Japji Sahib](https://www.wikidata.org/wiki/Q972330). These are work records. The date for Japji Sahib is deliberately left unknown. The Gurmukhi rendering and transliteration variants are curated search aliases supplied under CC0. They preserve the original script without relying on automatic transliteration. No files or artwork from those sources are included.

Use the sample as the v1 JSON contract. Optional isbn and doi fields identify editions. A batch must be valid CC0 metadata, contain at most 500 records, and fit within 4 MiB. Each canonical row is limited to 4 KiB with at most ten aliases. The same overall bounds apply to the stored open catalog. Imports validate types, normalize Unicode and identifiers, check ISBN digits and reject arbitrary extra fields. An HTTPS source is a citation supplied by the contributor, never fetched by the importer. Verify provenance and the asserted license independently.

The importer matches normalized ISBN-13, DOI and a conservative title, author, language, edition, date and format fingerprint. Ambiguous or contradictory identifiers abort a file import. Repeated claims keep the first entry. An exact signed copy can add proof to an unsigned record. The importer does not combine fields from differently signed claims. There is no fuzzy work clustering or automated correction of conflicting records.

```sh
python3 bibliography.py --profile "$demo" export "$demo/backup.json"
restored="$(mktemp -d)"
python3 bibliography.py --profile "$restored" import "$demo/backup.json"
python3 bibliography.py --profile "$restored" search ਜਪੁਜੀ
```

Export creates a new file and never overwrites a backup. Signed records retain their original events and are reverified on import. Only the open catalog is portable here. Back up the private book library, study data and browser state separately.

## Optional Nostr discovery

Install the pinned relay dependencies in a separate virtual environment. The Sol host and anonymous web reader need neither one. Only the operator CLI contacts relays. Reading, local searches and unsigned imports need no identity. Signed backups require the verifier.

```sh
python3 -m venv "$demo/env"
"$demo/env/bin/pip" install -r requirements-discovery.txt
"$demo/env/bin/python" bibliography.py --profile "$demo" discover \
  --relay "$RELAY_A" --relay "$RELAY_B" --trust "$PUBLISHER_HEX"
```

Choose distinct operators yourself. No relay is built in. Supply one to four WSS endpoints and one to sixteen pinned 64-character hex author keys. Plain WS is limited to loopback. A relay can see your IP, chosen authors and topic. Only the explicit `--send-search` option includes a search term in the subscription. Support for NIP-50 varies and results are still validated locally. A second relay can complete the request if one fails.

Publication requires an imported open metadata ID from the search command, a per-invocation SOLIS_SECRET supplied by your own secret manager, and explicit confirmation. Review the row in the export first. This command publishes a potentially permanent public event. Never enter a secret in the browser, commit it or paste it into a command line.

```sh
"$demo/env/bin/python" bibliography.py --profile "$demo" publish "$EDITION_ID" \
  --confirm-cc0 --relay "$RELAY_A" --relay "$RELAY_B"
```

The signer reads one validated sidecar record. It cannot enumerate reader books, attach files, publish a bulk list, or include highlights, bookmarks or covers. The v1 application convention uses Nostr kind 30078, a t tag of bibliotheca-solis-v1, a d tag of that topic plus a colon and the edition fingerprint, and JSON content containing schema and record. The Rust-backed nostr-sdk verifies event IDs and signatures. The receiver checks the schema, tag binding, timestamp and pinned author. A signature proves attribution only. Offline file import is a separate deliberate trust decision. The UI displays the signing key and event ID when present.

Each operation has a ten-second profile cooldown, a 32-event request limit per relay and hard limits of 64 received frames, 16 KiB per message and an eight-second receive window. This is bounded discovery with a first-seen cache. It does not implement a live global index, update reconciliation or deletion propagation. NIP-94 file descriptors are deferred pending a separate per-file authorization policy. There is no external file ingestion, relay deployment or mandatory registry.

## Reproduce the checks

Install Poppler and Node Playwright as in the Reader appearance workflow. Point THOTH_TEST_CHROMIUM at Chromium or Chrome. Set THOTH_TEST_SCREENSHOTS to an output directory for browser captures.

```sh
"$demo/env/bin/python" -m unittest -v test_bibliography
python3 test_reader_themes.py
python3 test_portable.py
python3 test_library_sync.py
python3 -m unittest test_study test_research
```

The two WebSocket simulators keep independent in-memory stores on loopback. They exercise real signatures, altered content, invalid signatures, unknown authors, duplicate records, explicit search disclosure, disconnected local lookup and fresh-profile restore. The browser tests exercise the hosted HTTP server and staged Sol Unix socket via a disposable authenticated bridge. No real library, signing identity or public relay is used.
