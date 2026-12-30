# Discover across independent catalogs

For the standalone public site see [Web edition](WEB.md). For the isolated test harness run `python3 demo_peers.py` from the checkout. Open the printed loopback URL, select **Discover**, check Synthetic East and Synthetic West and submit an empty search. Enable **Show covers** to see original illustrations. Open **Atlas of Distant Suns** or **The Night Meridian** for a direct download of a short, original CC0 text from East or West respectively. Explore Science, then Astronomy or Botany. Filters apply to the returned page. Try **Atlas** to simulate one unavailable peer. Stop the command to close all three loopback servers. The 50 synthetic editions, one duplicate and two peer services are fixtures. No outside catalog, credentials or third-party service are needed.

## Enable a peer deliberately

Custom peers start disabled. The standalone web edition separately offers built-in search APIs. Supply a JSON file containing one to four distinct, independently reviewed names and origins.

```json
[{"name":"Example catalog","origin":"https://catalog.example"}]
```

This reserved example is not a live service. For hosted mode, run `python3 bibliography.py --profile "$demo" serve --peers /path/to/peers.json` with a dedicated public profile. In a source-installed Sol host, set the process environment variable SOLIS_PEERS to the absolute file path before startup. The tested paired Sol gateway policy blocks external connections. Use hosted Discover for cross-origin search. The app reports the restriction and preserves local browsing. Do not relax security controls to work around a blocked peer.

Only list operators you trust with reader search terms and whose metadata and access links you may display. Names and addresses in this file are public to users of the corresponding frontend. Use canonical HTTPS DNS origins without credentials, path or query. Explicit loopback test origins of the form http://127.0.0.1:PORT are also supported. Never deploy a test list to a shared frontend. No network address is inferred from a response or signature. The server never fetches peer URLs.

Readers select peers individually. Entering Discover starts with a blank query. Only form submission sends a request. Browser requests reveal the user's IP, Origin, query and normal browser metadata to selected operators, who may log them. No reader history, cookies, referrer, local filters or identity are sent. Changing selection cancels pending requests and clears the cache. Returning to Library restores the local query. The last displayed results remain in the page while browsing. The in-memory response cache holds up to eight peer/query pages for 30 seconds. The standard frontend has no durable query history. Only the personal browser cache can save result metadata after opt-in. Existing local shelf, 500-row operator and CC0 indexes, local lazy cover cache and opt-in Nostr catalog exchange stay separate.

## Query protocol v1

Each chosen origin receives one direct browser POST to `/v1/search`. The UTF-8 text/plain body is JSON, for example `{"q":"sky","limit":32}`. Empty q requests a browse sample. Limit the query to 128 characters. Peers should use bounded parameterized searches against authorized metadata, rate-limit clients and send an appropriate Access-Control-Allow-Origin header for the frontend. The fixture uses a wildcard only for public synthetic data.

Return application/json with at most 32 metadata records and 96 KiB of decoded response data. A sample response follows.

```json
{"schema":"bibliotheca-search/1","records":[
  {"title":"A Sky in Motion","author":"Mira Example","edition":"Synthetic edition",
   "language":"en","date":"2001","format":"journal","category":"Science","subject":"Astronomy",
   "access":{"kind":"reference","path":"/catalog/sky"}}
]}
```

Required fields are shown above except access. Use a year or undated, a language code, a short format token and one category and subject per record. DOI and checksum-valid ISBN are optional. Input is treated as text. Counts describe the distinct editions in the returned pages only. A provider can advertise journal, map, book or other bibliographic media without authorizing file access. Results render progressively, sorted by exact identifier or title, title prefix, substring, number of sources and title. Normalized title, author, edition, language, year and format must agree to merge. Conflicting ISBNs or DOIs stay separate. The first matching download retains its own source and rights. Otherwise the first configured match supplies the action. All corroborating names are shown. There is no cross-provider total or persistent link for ephemeral results.

Optional access actions use a plain absolute path on the same configured HTTPS origin. Supported kinds are reference, lend and download. Download requires media txt, epub or pdf, a matching extension and a provider rights statement. For example, `{"kind":"download","path":"/open/sky.txt","media":"txt","rights":"Author grants distribution under CC0"}`. A rights statement is a claim. Verify permissions before configuring a source. An action without a digest opens the provider directly after a click. That provider controls delivery, redirects and authentication. The client does not verify files reached through ordinary navigation.

### Optional thumbnails and checked downloads

A peer may include a cover object in a record. For example, a provider can declare `{"path":"/covers/atlas.png","sha256":"<64 lowercase hex digits>","rights":"Original illustration · CC0"}`. Use a nonempty, separately authorized artwork statement and the SHA-256 of the PNG. The filename stem is limited to 80 ASCII letters, numbers, underscores or hyphens. Absolute URLs, outside hosts, query strings, path traversal and redirects are not accepted. Invalid hints leave the record searchable. Artwork is independent of the license of any book.

Only **Show covers** enables direct viewport requests from the browser to the already selected peer. A provider can infer which titles are visible. Changing peers or leaving Discover resets permission. Each cover requires a CORS-readable image/png response within four seconds, up to 128 KiB and 480 × 720 pixels. The browser checks the digest, PNG header and size before decoding. Up to three concurrent loads and 32 in-memory thumbnail responses for 30 seconds bound transfer and reuse. Failed, missing or disabled images leave a typeset jacket. Details identify local artwork, a provider illustration with attribution, or the fallback. Public catalog imports and offline page snapshots never include remote images or image URLs.

For checked downloads, add both `sha256` and `bytes` to a download action. Only the user's explicit click starts a CORS GET to that provider. The browser checks the advertised length, SHA-256, MIME type and basic file signature or UTF-8 encoding before saving. Limits are 8 MiB and 15 seconds. Accepted types are text/plain, application/pdf and application/epub+zip. A digest checks consistency with the provider's claim. It is no guarantee of safety, publisher identity or legal rights. Use HTTPS or the loopback demo for browser cryptography. Checked transfers and thumbnails omit credentials and referrers, refuse redirects, avoid HTTP caching and never pass through the Bibliotheca server. Loopback download fixtures require a digest. No file is saved by browsing alone.

The demo uses 24 original synthetic book jackets under samples/covers. Their numbered filenames correspond to the original row positions in demo_peers.records(). We dedicate these original illustrations and the two tiny demonstration texts to the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). They are test artwork for fictional editions, never substitutes for historical edition artwork.

Peer-only search runs up to four requests with a shared 3.5-second deadline. A mixed web query uses the [standalone deadline](WEB.md#privacy-and-networking). Redirects, malformed responses and oversized pages fail that peer. Successful peers stay visible. No background retries, harvested endpoints, file proxies or crawling. This is a small custom protocol, not an OPDS compliance claim.

## Signed discovery without automatic connections

Use the optional dependencies in requirements-discovery.txt. A provider may supply a Nostr kind 30078 event with exactly `[["d","bibliotheca-peer-v1"],["t","bibliotheca-peer-v1"]]` and JSON content describing one name and HTTPS origin. Obtain the expected hex signing key through an independent trusted channel. Inspect a supplied event offline with `python3 peer_catalog.py event.json --trust HEX_PUBKEY`. The inspector checks the signature, event ID, pinned author, tags, timestamp within seven days and origin. It prints a candidate only. Review it before adding it to the list. A valid signature does not attest to licensing or service quality. Existing optional NIP-50 relay queries for signed CC0 editions are documented in [Bibliotheca](BIBLIOTHECA.md). No automatic Sol discovery, live relay subscription or compulsory Nostr identity is added.

## Measured footprint

The illustrated loopback test used two independent HTTP listeners, a 128-byte peer list and an empty hosted profile. West included a deliberate 280 ms delay. One desktop and one touch Chromium run measured submit-to-DOM times of 110/314 ms and 98/353 ms respectively for first/final pages. Retained JS heap increased by 705,892 and 723,384 bytes respectively with images off, after forced collection. These are illustrative measurements on a shared instance, not internet latency percentiles or total browser memory. No profile database or browser storage was created by default.

Each blank search sent two 19-byte bodies and received 6,841 and 7,115 bytes of JSON. Image requests were zero until the user opted in. The first viewport fetched 16 PNGs on desktop and six on mobile. Headers and TLS overhead are additional. Independent peer operators still pay their own traffic and catalog costs. No paid infrastructure was provisioned.

Run `python3 -m unittest test_peers test_peer_art` with the existing discovery, Poppler and Playwright prerequisites and `node test_peer_bounds.cjs` for protocol and timeout checks. See [source coverage](SOURCE_COVERAGE.md) for unsupported historical collections.

## Index only the provider pages you use

Discover remains a read-only metasearch frontend. Run the existing demo, select both synthetic providers, submit an empty search and expand **Save a metadata page**. Choose one successful provider, review the count, confirm permission and save the JSON. The page contains the provider's bounded result before local filters, without the query, access actions, images or files. Repeat for another provider only if needed. A narrower new query gives a narrower replacement. The next section uses placeholder filenames.

### Standalone operator

Start with an operator-controlled peer list in the same format as above. Both the name and origin must match the page. The temporary demo list uses random ports, so preserve it while the demo runs. A real operator should pin known origins independently. Never grant trust based on a page's own claims. The snapshot is unsigned and the name and origin checks do not prove its authenticity.

```sh
profile="$(mktemp -d)"
python3 bibliography.py --profile "$profile" select --peers peers.json --peer "Example catalog" --authorized page.json
python3 bibliography.py --profile "$profile" selections
python3 bibliography.py --profile "$profile" search Astronomy
python3 bibliography.py --profile "$profile" serve --share-selected
```

Use a dedicated standalone profile. The last command exposes **all selected metadata** in that profile to its viewers. The default server hides selections, including when only --share-node-metadata is set. No browser can write to the standalone server. To keep live Discover available alongside the index, also pass --peers peers.json. Search the Library tab without contacting peers.

Refresh by rerunning the select command with a newly saved page for the same pinned provider, then reload the reader. Only that provider's previous page is replaced. A failed or empty response cannot clear it. To remove a selection, run `python3 bibliography.py --profile "$profile" unselect --peer "Example catalog"`. Removing a peer from the live search configuration does not remove saved metadata. Retain the original approved pages for backups.

### Sol owner

The source-installed CLI uses the app's private profile when --profile is omitted. To authorize UI imports separately, put an independently reviewed list of allowed name/origin pairs in `$SOL_APP_DATA/selected-peers.json` on the host and restart the app. The usual location is `$SOL_DIR/appdata/thoth/selected-peers.json`. No import control is enabled without this list. SOLIS_PEERS alone does not grant import permission.

On a paired device, open **Library → Index a catalog page**, select the matching provider, review the previous count and date if present, choose the saved JSON and confirm permission. The app submits that metadata to its own authenticated origin. The endpoint requires Sol-Self, rejects agent and app callers, and accepts only a pinned provider with explicit authorization. A page cannot register a provider. The Library and thoth.search action work after the provider goes offline. The CLI also supports removing a selection.

The [Sol app API](https://github.com/apv022/sol/blob/d4fded0eeb2a985fa8e53645dfa3acc42c5ee150/design/API.md#7-dial-live-streams-to-a-peers-app) scopes dial to an authenticated person's app, with same-app limits for the owner's devices. It provides no arbitrary HTTPS dialer. The [UI host](https://github.com/apv022/sol/blob/d4fded0eeb2a985fa8e53645dfa3acc42c5ee150/internal/apphost/ui.go#L24-L33) enforces same-origin connections. Live cross-origin searches belong in the standalone frontend. Paired import uses the ordinary owner UI and requests no new scope. No gateway, outbound relay, file acquisition or automatic polling was added.

### Limits and provenance

A selection is one bibliotheca-selected/1 JSON object with peer and records fields. The envelope limit is 96 KiB, with 1–32 records per origin and four origins per profile. The required fields are title, author, edition, date, language, format, category and subject. ISBN and DOI are optional. Unknown fields are rejected. The selected-catalogs.sqlite3 file contains only provider information, timestamps, records and their FTS5 index. SQLite overhead is additional. No reading files, CC0 metadata, operator node imports or progress are migrated.

The importer validates the full page and rolls back conflicting identities in a single transaction. Duplicate edition identities within a page are rejected. Shared edition fingerprints across sources appear once and retain provider attribution. Source counts describe the current saved pages. A saved page alone confers no right to read a file. It never enters Nostr publishing, CC0 export or the file allowlist.

Run `python3 -m unittest test_selected` with the existing browser-test prerequisites. It saves pages from two independent fixture listeners, stops them, and tests the CLI, standalone reader and staged paired app under the standard CSP.


## Future Sol networking permission for review

Sol currently has no general web-search permission suitable for these peers. A future capability could let the owner grant a particular installed app and paired device access to a named catalog origin for a limited time. Sol would present the origin and purpose before consent, pin an exact public HTTPS origin and support immediate revocation. Peer announcements would only propose candidates. Sol would need to validate resolved addresses on every connection, reject local or private destinations and redirects, isolate credentials, and expose only a bounded catalog operation with a fixed search path, response schema, timeout, concurrency and byte caps. Thumbnail access would be a separate permission limited to signed or hash-bound result references. External navigation would remain a distinct user action. No generic URL forwarding, query logs, new scopes or CSP changes are included in this review. Test revocation and caller isolation in Sol before relying on such a capability.
