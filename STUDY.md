# Thoth Study

For reading, start with [Study guides](studies/index.md). They are ordinary Markdown and ship with the reader. The [earlier questions](studies/index.md#earlier-questions) reproduce both public drafts without opening any private workspace. Use [the concordance](studies/concordance.md) for line numbers that moved. See [the workflow](COLLECTION.md) for a new guide or correction.

Thoth owns the JSON research graph, draft questions, jobs, checkpoint records,
revision history, review decisions and canvas. Sol keeps them on the hosting
computer in `$SOL_DIR/appdata/thoth/study/study.sqlite`, separate from both the app
shell and books. No companion repository, account or model provider is needed.

## Start or upgrade

Run in the Thoth checkout as the owner of the Sol node. Use install in place
of update on a new host. These commands leave the book collection alone.

```sh
git pull --ff-only && python3 thoth.py update --app-only
sol open thoth
```

Choose **Personal study** in the sidebar or phone drawer to open Study · Wireframes. Start with the
generated research maps, open your personal canvas, or create a question under **Research passes**. A phone needs a connection
to its host. The host can work without internet. External sources need connectivity.

A previous library's wireframes.json is read on first use if present. The original
file stays in place. Legacy standalone job files are separate working files. To
add an optional local seed, supply a JSON file or directory containing it.

```sh
python3 thoth.py study import ~/Downloads/Thoth-study-seed.json --drafts
# Equivalent combined app update and local import
python3 thoth.py update --app-only --study ~/Downloads/Thoth-study-seed.json --study-drafts
```

Reload the local index. Use only trusted local files. Omit the draft flags for
reviewed graphs. Identical imports are skipped. The merge accepts new records
and extensions to untouched drafts that preserve every existing reading, link,
title and category and append to the comparison and exercise. Other mismatches
reject the whole import. Resolve by editing a copy outside Thoth, giving distinct
records fresh IDs and updating references, then validate and import again.
No import deletes a record, clears a pass or moves the library.

## View a generated research map

Open any topic and choose **View wireframe**, or choose **Research maps** in the
sidebar. The topic, its readings, cited editions and actually linked questions
are laid out automatically. Select a box for the complete finding, anchor,
source, or linked map. Related edges represent only the stored question links;
the direction is explicit. Contrasts and uncertainties remain in each topic's
comparison text rather than invented support or contradiction arrows.

Pan the dotted canvas by scrolling, swiping or dragging empty space with a mouse.
The map starts at a readable width-based zoom, centered across the canvas; related questions are grouped in rows below the evidence cluster. Use Fit all for an overview, Reset view to recover the readable entry scale, Actual size, +/−, pinch or Ctrl+wheel. Keyboard users can focus the diagram, move with the arrow keys, and press Home to fit. Selecting a box opens a centered detail dialog with full text and source controls; close it with Escape, Close, or a click outside to return to the same position and scale. Large topics are paginated in
sets of twelve readings or related questions. **Export visible design** downloads
only generated boxes and links in the portable `name/boxes/links` JSON design
format. The original study index, including citations, remains canonical.
Generated maps work in the standalone viewer too, with no additional dependencies.

## Draw a personal wireframe

* Open **Personal canvas** and choose **Edit**. Double-click or double-tap blank space to
  create a box. Drag the body to move it. Drag its gold handle onto another box
  for a directed link. Select the originating box to edit the link label.
* Drag empty space to pan. Pinch, use + and −, or use Ctrl/Command and the mouse
  wheel to zoom. Fit recenters the layout. Scroll outside the drawing area.
* For keyboard operation use Add, the box selector, the title and notes fields,
  then the destination selector and Link. Unlink and Delete require confirmation.
  Undo and Redo cover the current editing session. The canvas supports 300 boxes
  and 600 links up to 1 MiB. Wait for Saved before navigating away.
* Saves check a separate canvas revision. A conflict stops writes. Download
  your layout before reloading to reconcile manually. The download includes
  personal notes. Keep it private.
* From a topic choose **Add topic to personal canvas**; from its Citation choose **Add reading to personal canvas**. A typed reference opens
  the original. Editing the card never changes a source or a reading.
* **Draft from box** makes an explicit snapshot of the title, reference and up
  to 12 outgoing labels, destination titles and references. Inspect it before
  queuing. A worker sees this snapshot only on claiming the pass. It cannot
  read the rest of the board, change positions or read personal notes. New
  findings appear on the research side and can be added as linked boxes.

Canvas notes live on the host. Topic annotations, saved topics, last visit and
read flags remain in the current browser profile and can be cleared with site
data. Neither category of notes is included in the research export. Anyone
using the same browser profile can access its local notes. Host data is visible
to the owner through Sol's private paired UI. There is no automatic graph push.

## Ask and review

1. Search for a topic, create a linked draft under Continue research or start
   independently from Research passes. Queue 2–5 readings for a new question
   or 1–5 for an existing one. One open job per question is allowed.
2. Queuing records a request. An authorized worker must claim it. The app
   never starts a paid job, sends a book to a provider or schedules a crawler.
   Use Reload local index to see progress. Each pass shows times, worker ID,
   checkpoints, changes and evidence. Resume returns failed or interrupted
   work to the queue with staged results and checkpoints intact. The old
   worker revision becomes invalid.
3. Completion appends findings and records prior topic content. The new
   comparison and exercise replace the prior wording in the draft. Check
   quotations, page or verse, edition, rights, uncertainty and each URL
   manually. Mark reviewed only after inspection. Reopen returns it to draft.
   Approval is tied to the topic and edition digests. It is not a signature.
   The UI shows the latest 200 activity records. The database keeps the log.
4. Revisit a proposed link, create a new linked question and repeat deliberately.
   No automatic recursion or network retrieval follows a citation.

## Worker protocol

The host CLI uses the current user's Sol profile. Run `python3 thoth.py study state`
for owner data including revision, question IDs, graph and history. Keep that
output private. To create or queue from the CLI pass a JSON object with the
current state revision. The examples below assume an empty store.

```sh
python3 thoth.py study create '{"revision":0,"title":"What counts as evidence?","category":"Inquiry","parent":""}'
# Substitute the returned question ID and current revision.
python3 thoth.py study queue '{"revision":1,"topic":"q-REPLACE","limit":3}'
python3 thoth.py study pending
```

Local workers call `python3 thoth.py study VERB - < request.json`. Use the same
identity and transport for the entire claim. For a separately authorized Sol
agent, the owner can instead grant only the following scopes. The credential
is managed by Sol. Never paste it into a packet, page, repository or command log.

```sh
sol agent new studyworker --person self --days 1 \
  --scope thoth.study_pending --scope thoth.study_claim \
  --scope thoth.study_checkpoint --scope thoth.study_ingest \
  --scope thoth.study_complete --scope thoth.study_fail
sol do thoth.study_pending --as-agent studyworker --json
sol do thoth.study_claim --args - --as-agent studyworker --json < claim.json
sol do thoth.study_checkpoint --args - --as-agent studyworker --json < checkpoint.json
sol do thoth.study_ingest --args - --as-agent studyworker --json < ingest.json
sol do thoth.study_complete --args - --as-agent studyworker --json < complete.json
# When finished
sol agent revoke studyworker
```

Every worker request after pending includes `job` (the returned id) and
`revision` (the current **job** revision). Use the new revision returned by
each successful write. A new job starts at 1. Supply JSON on stdin, up to
65536 bytes. No action accepts a local path or a network command.

| Verb | Additional input and behavior |
| --- | --- |
| pending | Empty object. Returns up to 50 queued summaries. |
| claim | Returns the question, current evidence, source metadata, checkpoints and any staged result. |
| checkpoint | progress string, up to 1000 characters. At most 50 per job. |
| ingest | result object under 60000 encoded bytes. Validates and stages without changing the live graph. |
| complete | Revalidates and applies the staged delta atomically as draft. |
| fail | reason string up to 500 characters. An owner may resume the job. |

For example, a checkpoint packet has this shape.

```json
{"job":"p-REPLACE","revision":2,"progress":"Compared the section headings. Checking the cited edition next."}
```

The ingest envelope contains job, revision and result. The result has exactly
five keys. Use sources for new edition records only, claims for new, uniquely
identified passage readings, links for up to eight existing topic IDs, and
tension and exercise for the revised comparison and study task. The owner
chooses the topic, including the parent. The worker cannot set review status,
overwrite a source, supply shell commands, import a directory or edit notes.
Concurrent stale requests fail. After an uncertain response inspect owner state
before repeating a write. Sol can log action activity. Sensitive result,
progress and reason fields are marked secret in the manifest. Never include
credentials, private text or personal details in work packets.

## Evidence and export

Use reviewed local editions and rights-cleared institutional sources. The
existing Thoth read and search actions have separate scopes. Granting the
study scopes does not grant book access. A local owner can explicitly verify
a pinned Gutenberg edition against the digest and line fragments in the
graph, one request per minute, with no redirects and an 8 MiB cap.

```sh
python3 thoth.py study verify-online 3283
python3 thoth.py study export ~/study-preview --drafts
python3 -m http.server 8765 --bind 127.0.0.1 --directory ~/study-preview
```

Open [the standalone organizer](http://127.0.0.1:8765/study.html). Use a fresh
directory. Omit --drafts for a reviewed export. Only the research graph and
viewer files are written. Serve only the preview directory. For a full private
backup, stop Sol and copy the complete private study directory to secure storage.
The JSON export excludes open questions, jobs, private layout and history.
The older study.py commands still work on isolated, explicit export directories.
Their scratch queue is independent of the host. Never put those files in Git.
No command verifies the truth of a claim or grants redistribution rights.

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
  topic IDs), status (draft or reviewed) and optional review digest. The first topic can
  have an empty links array. Cycles support rereading.
* Each claim is a passage node with globally unique id, source ID, anchor (canonical
  verse, section, folio or page), body (original paraphrase), kind (text, retelling,
  interpretation or study), confidence (high, moderate or low in the reading).
  Optional page is a **one-based local PDF page or EPUB section**, only where the
  catalog mapping is verified. Optional lead is a bibliographic follow-up of at
  most 300 characters. Decimal sources require one-based line and fragment (up to
  eight permitted words on that line) for citation checking. Use at least two
  sources per question. A source's incoming claim links form its bibliography.
  URL routes use #topic/ID, #claim/ID and #source/ID.
