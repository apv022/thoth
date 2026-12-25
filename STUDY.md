# Wireframes study workflow

Use Python 3.11+ from the Thoth checkout. Keep research in a separate directory.
Thoth serves the same organizer as a standalone static export. The reader adds local
edition links. An empty index is a normal first-run state.

## Read locally

```sh
python3 study.py ../wireframes validate
python3 study.py ../wireframes index
python3 study.py ../wireframes export ../study-preview --drafts
python3 -m http.server 8765 --bind 127.0.0.1 --directory ../study-preview
```

Open [the organizer](http://127.0.0.1:8765/study.html). Serve only a dedicated
preview directory. Never serve a Git checkout or host library. The export writes only
study.html, study.js, study.css and wireframes.json. Existing unrelated files remain
untouched. The server is needed on reload. Following external links needs internet.
Original pages may move or require institutional access. Section labels and edition
IDs remain available offline. Text fragments depend on browser support.

On a Sol host, the following previews drafts on the host and its paired UI.
Only use it for material appropriate to all users of that library.

```sh
python3 thoth.py update --app-only --study ../wireframes --study-drafts
```

Omit --study-drafts for reviewed material. Omit both study flags to leave the
installed index alone. The sync validates one file before atomic replacement, skips
identical bytes and never copies a source directory, work queue, or book. It replaces
the complete JSON snapshot when changed. Reload the local index after syncing.
A running tab retains its last good graph on refresh failure. No background updates.
The host serves the index through its existing private interface. A phone needs host
connectivity. There is no remote service, analytics, cloud provider or model call.
Browser storage is local to the origin and profile, unencrypted and cleared with site
data. Use separate profiles on shared devices. Visiting a topic records the last
question. Mark read and Save are independent. Use browser Back to return from a book.

## Version 1 contract

The executable schema and referential checks live in study.validate. The data file
is UTF-8 JSON up to 8 MiB. All fields are required unless marked optional. Text
fields are plain single-line strings up to 3000 characters. IDs are stable lowercase
ASCII alphanumeric slugs with interior hyphens, up to 80 characters. Do not recycle
IDs when changing the subject. Arrays preserve display and reading order.

* Root contains integer version 1, sources and topics arrays. Every edition must be
  cited. One source node represents one edition. Reuse its ID across questions.
* A source contains id, title (work, author, edition or translator), tradition,
  language, url (HTTPS edition link), catalog (public catalog ID or empty string),
  quality (transcription, scan, OCR limits), rights, scope and optional sha256 of
  raw bytes. A decimal ID identifies a reviewed Gutenberg title with matching
  catalog ID, canonical text URL and required digest. Distinct translations get
  distinct IDs. Duplicate URLs and byte digests are rejected. Check near duplicates
  manually by editor, place, publication date, pagination and variant readings.
* A topic contains id, title (a question), category, claims, tension (where the
  readings conflict or comparison breaks down), exercise, links (ordered outgoing
  topic IDs), status (draft or reviewed) and optional review digest. At least one
  outgoing link is required. Start with two linked topics. Cycles support rereading.
* Each claim is a passage node with globally unique id, source ID, anchor (canonical
  verse, section, folio or page), body (original paraphrase), kind (text, retelling,
  interpretation or study), confidence (high, moderate or low in the reading).
  Optional page is a **one-based local PDF page or EPUB section**, only where the
  catalog mapping is verified. Optional lead is a bibliographic follow-up of at
  most 300 characters. Decimal sources require one-based line and fragment (up to
  eight permitted words on that line) for citation checking. Use at least two
  sources per question. A source's incoming claim links form its bibliography.
  URL routes use #topic/ID, #claim/ID and #source/ID.

## Research loop

```sh
python3 study.py ../wireframes queue "What is life?"
python3 study.py ../wireframes run --limit 2
python3 study.py ../wireframes plan
python3 study.py ../wireframes run --online --limit 1
python3 study.py ../wireframes passage /path/to/authorized/library 3283 1
python3 study.py ../wireframes check /path/to/verified-texts
python3 study.py ../wireframes ingest /path/to/local-packets/reading.json
python3 study.py ../wireframes review life
python3 study.py ../wireframes export ../study-reviewed
```

1. Use one writer per checkout. Ignore .research.json in Git. This local job file
   stores normalized questions, parent edges, attempts, timestamps, candidate
   catalog links, reading lists, visited digests and the run log. Each run handles
   1–5 jobs, saves after each and follows up to two question edges plus explicit
   bibliography leads from the highest keyword match. Depth stops at three and
   the frontier at 500 jobs. Candidates are leads, never evidence. Offline runs
   stop at needs-reading. Use --online on a queued job to check at most one
   unvisited, pinned Gutenberg text per job. Requests use a fixed host and path,
   no redirects, 15-second socket timeout and 8 MiB cap. Failures back off for
   120 then 240 seconds, then block. Inspect the source and log before resetting a
   job to queued in the local file. An agent can read plan and select the next
   batch. Only the explicit online worker retrieves research text.
2. Read a lawful edition. The passage command prints a single linked section from
   an authorized local read-only search index. Keep private text out of all shared
   files, prompts and logs. Check scans visually, recording illegibility and
   uncertain readings. No OCR score is inferred. For Gutenberg put the original
   unmodified text bytes in a private scratch directory named by ID (no extension).
   The check command compares all Gutenberg hashes and locators there. Other
   institutional URLs need manual verification. No automatic imports into the
   book catalog. Use the existing acquisition queue and rights review for additions.
3. Prepare a JSON packet with keys sources (array of only new edition records,
   possibly empty) and topic (one new draft referencing existing or new sources).
   Ingest requires each cited Gutenberg text beside the packet. Keep the packet and
   originals outside both repositories. For changes to approved topics use
   `python3 study.py ../wireframes reopen life` before editing. Reopen every
   affected topic first when changing a shared source.
4. Compare the actual passages. Separate a historical author's voice from an
   editor's gloss, a modern test, and your own question. Give reasons for lower
   confidence. Do not infer influence from likeness, efficacy from reports, or
   authorship from attribution. Avoid operational ritual instructions. Paraphrase
   protected material. Check transliteration, anchor and rights with the source.
5. A human uses review on each topic and confirms its ID after reading. Approval
   covers that topic and its source records by content digest. This detects edits,
   not reviewer identity. Normal export and sync reject drafts or invalid approvals.
   Git publication remains manual. Never publish private notes, raw texts or work
   queues. Do not publish draft previews. No command pushes or schedules a job.

Run `python3 -m unittest test_study` and `python3 test_reader_themes.py` for synthetic
schema, file isolation, navigation and browser checks.
