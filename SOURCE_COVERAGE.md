# Catalog sources

The historical inventory below records reported Anna’s Archive source families. A name in the inventory does not establish current service coverage, redistribution rights or reachability. The [web frontend](WEB.md) has separate live adapters. Local snapshots are optional.

## Browser interfaces

| Source | Live route and scope | File availability |
| --- | --- | --- |
| [Internet Archive](https://archive.org/developers/search.html) | Advanced Search for open text items, then [item metadata](https://archive.org/developers/md-read.html) on opening | Listed PDF, EPUB and TXT where access and license checks pass |
| [Zenodo](https://developers.zenodo.org/#records) | Guest search of published open works, [metadata and license policy](https://about.zenodo.org/policies/) | Same-record PDF, EPUB or TXT with an accepted open license |
| [Open Library](https://openlibrary.org/dev/docs/api/search) | Work facts, [direct cover images](https://openlibrary.org/dev/docs/api/covers) and borrowing flags | Reference or lending information |
| [DOAJ](https://doaj.org/api/v4/docs) | Article search, [CC0 metadata](https://doaj.org/terms/) | Article reference |
| [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/) | Public bibliographic works queries | DOI reference |
| [OpenAlex](https://help.openalex.org/api/authentication/) | First public results page, subject to the shared keyless IP quota | Work reference |
| [HathiTrust](https://www.hathitrust.org/member-libraries/resources-for-librarians/data-resources/bibliographic-api/) | Single identifier lookup, pd and full view only | Holding reference |
| [e-rara](https://www.e-rara.ch/wiki/apiinfo) | One local citation and IIIF thumbnail for the featured 1617 edition | PDF link published by the holding institution. No collection search |
| Operator endpoints | Up to four reviewed origins in [the v1 protocol](ADAPTERS.md) | Per-record provider offer |

Internet Archive and Zenodo are checked initially. The others require selection. Check the UI for unavailable sources. The app never claims full provider counts. A listing can change between search and navigation. The metadata license does not grant rights to a book, cover or file.

FMHY’s public reading directory lists Z-Library and Library Genesis alongside other reading tools and public-domain resources. It is a directory. No verified reusable search endpoint was identified there for either service. Its listings do not register providers. An independent catalog operator can expose its own records through the same versioned protocol.

[Open Library’s official bulk metadata page](https://openlibrary.org/developers/dumps) also lists torrent distribution. That is an operator transport option, outside normal browser search. This app does not ingest those dumps or participate in swarms.

## Try an operator snapshot

The synthetic [sample](samples/node.json) is reusable for local testing. These commands create a disposable profile. The second import adds zero records.

```sh
profile="$(mktemp -d)"
python3 bibliography.py sources
python3 bibliography.py --profile "$profile" index node samples/node.json --operator demo --authorized
python3 bibliography.py --profile "$profile" index node samples/node.json --operator demo --authorized
python3 bibliography.py --profile "$profile" search Sparrow
python3 bibliography.py --profile "$profile" serve --share-node-metadata
```

Open the printed loopback address and search for Sparrow. Select the cover or title to see the operator, citation, availability claim and rights. No book is needed. For source-installed Sol, use the intended appdata profile instead. Reload the catalog after indexing. Node records participate in Sol search and edition details but never enter its reader file allowlist.

Only use metadata you may index. The operator label is supplied locally and does not verify identity. Confirm provenance and permissions out of band. The hosted mode excludes all node records unless explicitly started with `--share-node-metadata`, which exposes **every node record in the selected profile**. Use a dedicated public profile and verify display and redistribution rights first.

## Historical inventory and offline parsers

| Reported family | Registry key | Supported metadata or alternative |
| --- | --- | --- |
| Library Genesis Russian fork | libgen-rs | Unsupported. Use authorized library catalogs or Open Library. |
| Library Genesis second fork | libgen-li | Unsupported. Use authorized edition snapshots. |
| LibGen scientific journal collections | sci-mag | Unsupported. Use Crossref DOI records. |
| Sci-Hub | sci-hub | Unsupported. Use Crossref and authorized institutional metadata. |
| Z-Library | z-library | Unsupported. Use Open Library or publisher snapshots. |
| Z-Library Chinese collection | z-library-chinese | Unsupported. Use authorized multilingual catalogs. |
| Internet Archive and controlled digital lending | ia | Open text metadata subset. No controlled digital lending integration. |
| DuXiu and Chaoxing | duxiu-chaoxing | Unsupported. Use authorized library records with original titles and aliases. |
| Direct uploads | direct-uploads | No file uploads. Operators may provide authorized node metadata. |
| MagzDB | magzdb | Unsupported. Use publisher periodical records or Crossref. |
| Nexus and STC | nexus-stc | Unsupported. Use DOI records or authorized institutional catalogs. |
| HathiTrust | hathitrust | HathiFiles public-domain full-view holdings metadata subset. |
| Open Library | openlibrary | Work-level search metadata. No inferred edition ISBN or access. |
| WorldCat and OCLC | oclc | Disabled. Requires [OCLC authorization](https://www.oclc.org/developer/api/oclc-apis/worldcat-search-api.en.html) and applicable reuse rights. |
| Google Books | google-books | Disabled. No API credentials or blanket storage rights assumed. Review [Books terms](https://developers.google.com/books/terms) and [branding](https://developers.google.com/books/branding) before any integration. |
| Unspecified metadata providers | other-metadata | Unsupported by default. Use independently authorized node records only. |
| Additional scholarly alternative | crossref | Selected bibliographic facts from works responses. No abstracts or full text. |
| Independent catalogs | node | Operator-provided bibliographic snapshots. No service subscription or reader identity required. |

## Accepted inputs

Replace `node` and the filename in the example with the corresponding provider key and an already authorized small local response. These are **offline parsers**, with no API keys, requests, pagination or bulk collection. Observe each provider’s current terms, attribution rules and rate limits when obtaining permitted snapshots independently. These parsers use synthetic regression fixtures. The web adapters above are separate.

* **node** uses `bibliotheca-solis/node/1` and a records array. Supply title, author, edition, language, date, format and a public HTTPS bibliographic citation without credentials, query or fragment. Use the [edition contract](BIBLIOTHECA.md) for optional aliases, ISBN and DOI. Availability may be unknown (default), open or authorized. These are claims about external access, never local readability. A citation alone never creates a file action. Keep tokens, private notes and personal data out of metadata.
* **openlibrary** accepts [Search API](https://openlibrary.org/dev/docs/api/search) docs with a work key, title and optional author_name and first_publish_year. An aggregate work does not assert the language or rights of a particular edition.
* **ia** accepts [Advanced Search](https://archive.org/advancedsearch.php) response.docs. Require identifier, title, texts mediatype, explicit false access-restricted-item and a Creative Commons public domain mark, CC0 1.0, BY 4.0 or BY-SA 4.0 license URL. Missing proof rejects the batch. Rights labels are unverified provider claims.
* **hathitrust** accepts headerless [HathiFiles](https://www.hathitrust.org/member-libraries/resources-for-librarians/data-resources/hathifiles/) TSV extracts with access allow, rights pd and numeric bibliographic key. Repeated holdings of one bibliographic record collapse. Verify jurisdiction separately.
* **crossref** accepts [REST works](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) message.items with DOI and title. It uses first author and issued year where available. [Metadata licensing](https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-metadata-license-information) does not grant rights to articles.

## Direct provider access

[The provider fixture](samples/provider.json) shows three synthetic editions. The reserved host provider.example has no live service. Browser tests intercept it with an original CC0 text and synthetic landing pages. To inspect these controls locally, use a fresh disposable profile.

```sh
demo="$(mktemp -d)"
python3 bibliography.py --profile "$demo" index node samples/provider.json --operator demo --authorized --allow-provider provider.example
python3 bibliography.py --profile "$demo" serve --share-node-metadata
```

For real catalogs, verify provider authorization, file rights and public URLs independently before approving an exact host. Repeat `--allow-provider HOST` for additional providers. No host approval is taken from the snapshot. Only plain HTTPS paths are accepted. Credentials, query strings, nonstandard ports, fragments and traversal are rejected. Use stable, public, provider-controlled endpoints. Never include signed URLs, private tokens or links to unauthorized copies.

| Optional access kind | What the reader sees | Required evidence |
| --- | --- | --- |
| download | Download TXT, PDF or EPUB | Approved URL with matching extension, media of txt, pdf or epub, nonempty rights statement, and availability set to authorized or open |
| lend | Check borrowing options | Approved provider lending page. No assumption of borrower eligibility |
| reference | View provider record | Approved bibliographic landing page. No file offer |

The supported provider response adapters generate reference actions from identifiers on fixed provider domains. They never infer a download from a rights flag. Operator snapshots without access fields remain informational. Use a separate public profile when sharing, as provider URLs are visible to every reader of that profile.

The browser opens the external site directly after a click, without sending a referrer or retaining an opener. Bibliotheca neither probes the endpoint nor transfers file bytes. The destination controls redirects, authentication, whether the file opens or saves, and any subsequent data collection. Provider claims and availability can change. Test every approved endpoint yourself before offering it to readers.

## Limits and backup

Each snapshot is limited to 4 MiB and 500 rows. Each profile has a separate 500-record node index in node-index.sqlite3 and a 500-record public CC0 sidecar. Neither cap describes the local reading library. Imports are atomic and additive. Matching identifiers and fingerprints use the existing edition checks. The first record retains its attribution and availability on duplicate import. Conflicting identity fields abort the batch. Separate catalogs can still describe the same work. This is not a global union catalog.

Keep original authorized snapshots, operator names and provider keys for offline replay into a fresh profile. Rebuild in a new profile for corrections or withdrawals. No background sync runs. The public export and Nostr signing paths read only the CC0 database. Node permissions never convert into a CC0 declaration. No metadata licenses confer file or artwork rights.
