# Bibliotheca Solis · Web edition

Search from a browser without an account, relay, API key or installed reader. Catalog operators maintain their own indexes. Search and file requests go from the browser to the selected providers. The Python process serves the UI on loopback and makes no outbound calls.

## Run

Use Python 3.11 or newer with the standard library. Extract the ZIP, change to the extracted directory and run the following commands.

```sh
sha256sum -c SHA256SUMS
python3 -B -S solis_web.py --port 8788
```

Open <http://127.0.0.1:8788/>. Stop with Ctrl+C. On macOS use `shasum -a 256 -c SHA256SUMS`. From a checkout, build a fresh archive with `python3 package_web.py /tmp/bibliotheca-solis-web.zip`. The output must be a new path. A copy of this small source package, including the AGPL license, is available in the running app at `/source.zip`. Keep credentials, configuration and private files outside the source tree. Restart after replacing source files.

## Check the live catalog

* Search for **Prose Fiction**. Open **Prose Fiction: An Introduction to the Semiotics of Narrative** by Ignasi Ribó. The [publisher](https://www.openbookpublishers.com/books/10.11647/obp.0187) identifies it as a textbook under CC BY 4.0. The [Zenodo deposit](https://zenodo.org/records/19847998) offers the PDF. A click opens the provider's file directly.
* Enable **Show covers**, then search **Jane Austen**. Open an Internet Archive edition to see supported formats and its source. The provider may supply a scan or a title leaf. A typeset jacket means no image was shown.
* Expand **Sources** to choose additional catalogs. For a public-domain HathiTrust lookup select only that source and enter **HT 004127601**. Check **References** for the 1817 edition of *Pride and prejudice*. Full view and borrowing do not imply downloadable files.
* The featured [Atalanta fugiens](https://www.e-rara.ch/cgj/doi/10.3931/e-rara-7300) is a single editorial selection. Its citation and title-page thumbnail are local. It is separate from live search coverage. The provider PDF link opens only on click.

Availability and ordering can change. Results arrive independently. The counts are for returned pages, after normalization and deduplication. Source outages are shown alongside successful results. Use **More from sources** to request another page from the listed catalogs. The limit is three pages per search. OpenAlex, HathiTrust and custom peers are single-page. There is no automatic pagination.

## Serve at library.apv.cool

Use a dedicated origin. Run the web process as an unprivileged service on the same machine as a TLS reverse proxy. The public command above needs no writable profile or secrets. Never publish the Sol socket, the private reader, a checkout directory or a profile as a web root. No DNS or certificate changes are performed by these commands.

Supervise the command as an unprivileged user in the extracted directory. Keep the process bound to 127.0.0.1.

Example Caddy site block for an operator who already controls the name. Point DNS at the proxy and enable the site only when ready for public traffic. Caddy will attempt public certificate issuance when this production block is enabled.

```caddyfile
library.apv.cool {
	@write not method GET HEAD
	respond @write 405
	reverse_proxy 127.0.0.1:8788 {
		header_up Host 127.0.0.1:8788
		header_up -Cookie
		header_up -Authorization
		transport http {
			dial_timeout 3s
			response_header_timeout 12s
		}
	}
}
```

Keep proxy access logging off, preserve the app's security headers and cap request rates and concurrent clients at your edge. The loopback service accepts up to 32 simultaneous connections with a 10-second socket timeout. It has no upload, URL fetch, arbitrary path or book-serving route in the default configuration. Use a separate origin for any personal deployment.

## Privacy and networking

Opening the site, typing and changing filters send no requests to catalog providers. Explicit submission and named search shortcuts send the query, Origin, network address and ordinary browser metadata to selected catalogs. Internet Archive and Zenodo are selected initially. Configure other catalogs in **Sources**. Providers can log their requests. Search uses HTTPS, CORS, omitted credentials, no referrer and no followed redirects. Queries do not enter the page URL or the public Python server. The app does not set cookies or send analytics.

* **Internet Archive** uses Advanced Search for open texts. It requires a Public Domain Mark with a publication year through 1930, CC0 1.0, CC BY 4.0 or CC BY-SA 4.0. It excludes restricted and lending collections. Opening an edition checks the item's metadata, current rights, privacy flags, safe names, sizes and media formats. Only matching PDF, EPUB and TXT links are constructed.
* **Zenodo** uses public records search for open publications. It accepts direct PDF, EPUB and TXT offers from the matching record and file path under CC0 1.0, CC BY 4.0 or CC BY-SA 4.0. Other publication records remain references. No deposit or account tools are used.
* **Open Library** supplies work references and borrowing information. **DOAJ**, **Crossref** and **OpenAlex** supply article and research references. **HathiTrust** accepts ISBN, OCLC or HT identifiers and requires both pd and full view. No arbitrary link from a provider payload is followed.
* Selecting **Show covers** enables only visible thumbnails from the chosen providers. Requests may reveal viewed titles to Internet Archive, Open Library and Archive image servers. Official thumbnails are browser images with an eight-second display deadline, native browser cache behavior and size checks after decoding. Three visible images load at a time. A browser without credentialless isolation may fall back to typography on a non-CORS image. Custom peers use separate hash-checked PNG limits.
* Direct file links open the provider site without an opener or referrer. Provider navigation can use that site's cookies and follow its redirects. Ordinary external links rely on the provider's delivery and integrity. Only custom peer offers with a supplied digest and size use browser verification. No file or transfer passes through the search server.
* Search runs up to four requests concurrently, with a 10-second deadline for built-in searches. A fresh submission, changing sources, switching views or **Stop search** cancels active work. Built-in responses are capped at 256 KiB decoded, queries at 128 characters and per-source pages at 6–16 records. Each tab spaces built-in requests by at least 1.1 seconds, or 2.2 seconds for Zenodo. Rate-limit responses cause a pause without retries. The in-memory cache retains up to eight query pages and four item file listings for 30 seconds. Browser history and provider logs are outside the app's control.

## Personal use and offline lookup

Run `python3 -B -S solis_web.py --local-cache` on your own machine. Enable **Keep results for 24 hours**. After each completed search the app saves metadata automatically in this browser for this origin. **Cached** searches those records without contacting providers. Use the same address and port and keep the local web process running. Offline lookup does not require an internet connection.

The limit is 12 searches, up to 64 rows each and 512 KiB of JSON total. Older pages leave first. A repeat replaces the same query and source selection. Expired pages are pruned when the app runs or next opens. **Clear cache** removes the saved records. Switching off caching also disables future saves. Titles and a digest of the query and selected origins can reveal reading interests on a shared machine. No raw query history, files, artwork, access links or credentials are saved. A provider must be available to retrieve a file. Public launch omits the cache controls and storage code.

## Operator catalogs

Pass `--peers /path/to/peers.json` to offer one to four reviewed HTTPS endpoints, initially unchecked. See the [adapter guide](ADAPTERS.md). For a dedicated metadata profile, use `python3 bibliography.py --profile /path/to/public serve --public-catalogs`. Only explicit sharing flags expose selected pages or node records. Profile text search goes to the chosen local server. Keep profiles containing any personal material off public origins.

Sol keeps its existing owner-only library and reader. The paired gateway limits live connections to its own origin. Save an operator's metadata page in the browser and import it through Sol's existing selected-page UI. This transfer is separate from the private browser cache. See [peer configuration](PEERS.md) and the [coverage matrix](SOURCE_COVERAGE.md). Optional signed discovery uses extra dependencies only when invoked by an operator.

## Credits

The [AGPL v3 license](LICENSE) covers the code. The separate title-page image `atalanta-1617.jpg` is the unchanged [IIIF thumbnail](https://www.e-rara.ch/i3f/v21/1905980/full/304/0/default.jpg) identified in the [e-rara manifest](https://www.e-rara.ch/i3f/v20/1905969/manifest). Michael Maier, *Atalanta fugiens*, Oppenheim, 1617. Stiftung der Werke von C.G. Jung, Zürich. [DOI 10.3931/e-rara-7300](https://doi.org/10.3931/e-rara-7300) · [Public Domain Mark 1.0](https://creativecommons.org/publicdomain/mark/1.0/). The holding institution requests credit and notice of reuse when publishing. No book PDF is bundled.
