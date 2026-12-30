# Discover across independent catalogs

Run `python3 demo_peers.py` from the checkout. Open the printed loopback URL, select **Discover**, check Synthetic East and Synthetic West and submit an empty search. Explore Science, then Astronomy or Botany. Filters apply to the returned page. Try **Atlas** to simulate one unavailable peer. Stop the command to close all three loopback servers. The 50 synthetic editions, one duplicate and two peer services are fixtures. No outside catalog, credentials or third-party service are needed.

## Enable a peer deliberately

The default configuration has no remote peers. Supply a JSON file containing one to four distinct, independently reviewed names and origins.

```json
[{"name":"Example catalog","origin":"https://catalog.example"}]
```

This reserved example is not a live service. For hosted mode, run `python3 bibliography.py --profile "$demo" serve --peers /path/to/peers.json` with a dedicated public profile. In a source-installed Sol host, set the process environment variable SOLIS_PEERS to the absolute file path before startup. The tested paired Sol gateway policy blocks external connections. Use hosted Discover for cross-origin search. The app reports the restriction and preserves local browsing. Do not relax security controls to work around a blocked peer.

Only list operators you trust with reader search terms and whose metadata and access links you may display. Names and addresses in this file are public to users of the corresponding frontend. Use canonical HTTPS DNS origins without credentials, path or query. Explicit loopback test origins of the form http://127.0.0.1:PORT are also supported. Never deploy a test list to a shared frontend. No network address is inferred from a response or signature. The server never fetches peer URLs.

Readers select peers individually. Entering Discover starts with a blank query. Only form submission sends a request. Browser requests reveal the user's IP, Origin, query and normal browser metadata to selected operators, who may log them. No reader history, cookies, referrer, local filters or identity are sent. Changing selection cancels pending requests and clears the cache. Returning to Library restores the local query. The last displayed results remain in the page while browsing. The in-memory response cache holds up to eight peer/query pages for 30 seconds. There is no browser persistence of peer results, durable query history or search database. Existing local shelf, 500-row operator and CC0 indexes, local lazy cover cache and opt-in Nostr catalog exchange stay separate.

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

Required fields are shown above except access. Use a year or undated, a language code, a short format token and one category and subject per record. DOI and checksum-valid ISBN are optional. Input is treated as text. Counts describe the distinct editions in the returned pages only. A provider can advertise journal, map, book or other bibliographic media without authorizing file access. Results render progressively, sorted by exact identifier or title, title prefix, substring, number of sources and title. Normalized title, author, edition, language, year and format must agree to merge. Conflicting ISBNs or DOIs stay separate. The first configured matching source supplies the edition action. All corroborating names are shown. There is no cross-provider total or persistent link for ephemeral results.

Optional access actions use a plain absolute path on the same configured HTTPS origin. Supported kinds are reference, lend and download. Download requires media txt, epub or pdf, a matching extension and a provider rights statement. For example, `{"kind":"download","path":"/open/sky.txt","media":"txt","rights":"Author grants distribution under CC0"}`. A rights statement is a claim. Verify permissions before configuring a source. Links open directly at that provider only after a click. The provider decides delivery, redirects and authentication. Remote covers are never requested. Typographic jackets avoid extra network traffic and tracking.

Search runs at most four requests per submission with a shared 3.5-second deadline. Redirects, malformed responses and oversized pages fail that peer. Successful peers stay visible. No background retries, harvested endpoints, file proxies or crawling. This is a small custom protocol, not an OPDS compliance claim.

## Signed discovery without automatic connections

Use the optional dependencies in requirements-discovery.txt. A provider may supply a Nostr kind 30078 event with exactly `[["d","bibliotheca-peer-v1"],["t","bibliotheca-peer-v1"]]` and JSON content describing one name and HTTPS origin. Obtain the expected hex signing key through an independent trusted channel. Inspect a supplied event offline with `python3 peer_catalog.py event.json --trust HEX_PUBKEY`. The inspector checks the signature, event ID, pinned author, tags, timestamp within seven days and origin. It prints a candidate only. Review it before adding it to the list. A valid signature does not attest to licensing or service quality. Existing optional NIP-50 relay queries for signed CC0 editions are documented in [Bibliotheca](BIBLIOTHECA.md). No automatic Sol discovery, live relay subscription or compulsory Nostr identity is added.

## Measured footprint

The loopback test ran two independent HTTP listeners and an empty hosted profile, with 280 ms injected delay on West. One desktop and one touch Chromium run measured submit-to-DOM times of 84/390 ms and 72/310 ms respectively for first/final pages. The server's Linux VmHWM was 19,856 KiB. Chromium JS heap after forced collection rose by 663,736 bytes on desktop and 681,588 bytes on mobile. These are retained JS deltas, not total browser RAM. The configuration occupied 128 bytes. No profile database, localStorage or sessionStorage was created by peer search.

Each sample search sent two 19-byte bodies and received 4,646 and 4,757 bytes. At the same mix, 100,000 uncached two-peer searches would transfer roughly 0.94 GB of response bodies directly from peers to browsers. This excludes HTTP/TLS overhead and initial app delivery. Bibliotheca pays no central indexing or transfer bill for those results. Hosting, traffic and independent catalog operation depend on where they run. No paid infrastructure was provisioned. Loopback timings are illustrative, not internet latency percentiles.

Run `python3 -m unittest test_peers` with the existing discovery and Playwright test dependencies and `node test_peer_bounds.cjs` for validation, timeout and response bounds. See [source coverage](SOURCE_COVERAGE.md) for unsupported historical collections.
