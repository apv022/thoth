# Add a catalog

## Use an existing index

If you control an endpoint, implement [the v1 query contract](PEERS.md#query-protocol-v1) at `POST /v1/search`. Put its name and exact HTTPS origin in an operator-owned JSON array. Use a reserved example only as a template.

```json
[{"name":"University catalog","origin":"https://catalog.example"}]
```

Run `python3 solis_web.py --peers /path/to/peers.json`. Select the catalog in **Sources** and submit a query. Browsers send a text/plain JSON body such as `{"q":"astronomy","limit":32}`. Return CORS-readable application/json. Rate-limit callers and bound work on the indexer's side. Empty queries can request a sample in peer-only mode. A minimal synthetic response looks like this.

```json
{"schema":"bibliotheca-search/1","records":[
  {"title":"A Sky in Motion","author":"Mira Example","edition":"First","date":"2001",
   "format":"book","language":"en","category":"Science","subject":"Astronomy",
   "access":{"kind":"reference","path":"/catalog/sky"}}
]}
```

* Supply title, author, edition, four-digit year or undated, language, format, category and subject. Use source script and NFC. Optional ISBN and DOI must validate. Keep collection provenance and the identity of the reporting operator distinct.
* A record without an access offer is metadata. Use `reference` for a source page, `lend` for a borrowing page or `download` for a provider-offered file. A download requires `media`, a matching .txt, .pdf or .epub path, and a rights statement. Paths must stay on the configured origin. For checked browser transfers include `bytes` and lowercase SHA-256. A digest verifies consistency with the listing.
* Optional cover fields are `path`, `sha256` and `rights`. Use a same-origin `/covers/NAME.png` up to 128 KiB and 480 × 720. See [thumbnail checks](PEERS.md#optional-thumbnails-and-checked-downloads). Artwork rights are independent of reading rights.
* Providers can offer rights-cleared torrent metadata on their own reference pages. V1 has no magnet or torrent action, swarm client or file relay. Adding a new action requires a versioned schema and dedicated validation and tests.
* Review the operator, origins and access terms before registration. Optionally inspect an existing signed kind 30078 announcement offline with `python3 peer_catalog.py event.json --trust HEX_PUBKEY` after installing requirements-discovery.txt. The verified name and origin still need explicit approval in the file. See [signed discovery](PEERS.md#signed-discovery-without-automatic-connections).

## Integrate an official API

1. Verify provider documentation, public read access, CORS, attribution, quotas and which fields indicate file access. Record scope and gaps in [SOURCE_COVERAGE.md](SOURCE_COVERAGE.md). Use the generic protocol above when the provider already implements it.
2. Add the fixed origin and label to `PUBLIC` in `solis_web.py`. This drives the standalone allowlist. Implement a literal query builder, a bounded page and a normalizer in `public.js`. Avoid raw provider query languages, arbitrary endpoints, secrets, abstracts and raw HTML. A catalog should start unchecked unless the disclosure and default search are deliberately updated.
3. Build canonical links from validated identifiers. Return a metadata record with a stable key, source, provider, subjects, formats and availability. An open-access flag alone does not identify a downloadable file. Respect restricted or withdrawn items, licensing, file type and provenance. For optional images use documented thumbnail routes, lazy opt-in and the smallest origin list. Preserve the Sol gateway policy.
4. Reuse cancellation, deduplication and error isolation in `peers.js`. Keep to four concurrent requests, bounded response bodies, short deadlines, rate limits, no automatic retries and eight in-memory pages for 30 seconds. Official pages are capped at 256 KiB. The v1 protocol uses 32 rows and 96 KiB. Additional built-in response types require tests. Never add arbitrary URL forwarding.
5. Keep [private caching](WEB.md#personal-use-and-offline-lookup) limited to bibliographic facts. Optional offline parsers belong in `catalog_sources.py`. Add public package files to `package_web.py` by exact name. Keep a separate versioned schema for incompatible changes.

## Use a snapshot

These commands use the bundled synthetic example and never contact its reserved example domain.

```sh
profile="$(mktemp -d)"
python3 bibliography.py --profile "$profile" index node samples/provider.json --operator demo --authorized --allow-provider provider.example
python3 bibliography.py --profile "$profile" search Sparrow
python3 bibliography.py --profile "$profile" serve --share-node-metadata
```

Use a dedicated public profile for sharing. To index only one peer result, use **Save a metadata page** and then `python3 bibliography.py --profile "$profile" select --peers /path/to/peers.json --peer "University catalog" --authorized page.json`. A new page replaces that provider's selection. The [selected-page workflow](PEERS.md#index-only-the-provider-pages-you-use) covers paired Sol import, backup and withdrawal. No background mirroring runs.

## Checks

In the repository checkout use Python 3.11+, the optional packages in requirements-discovery.txt, Node with Playwright, Chromium and Poppler. Set THOTH_TEST_CHROMIUM to your browser executable. Run the following against disposable fixtures.

```sh
python3 -m unittest -v test_public_web test_bibliography test_catalog_sources test_peers test_selected test_peer_art
node test_peer_bounds.cjs
python3 test_reader_themes.py
python3 demo_peers.py
```

Try both independent synthetic catalogs, partial failure, cancellation, malformed data, covers, direct file and wrong-digest cases, offline cache and selected-page replay. Run `python3 package_web.py /tmp/bibliotheca-solis-web.zip`, extract the ZIP and use [the launch and live checks](WEB.md). The ZIP includes the web sources and safe JSON samples. Full integration tests, the paired host and the two-peer demo live in the repository.
