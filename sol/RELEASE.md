## Thoth for Sol

The reader and data are separate. **Current source installation:** from the current Git checkout, run `python3 thoth.py install`; it starts the reader and fills the private Sol host library from reviewed sources (no gh). Subsequent `python3 thoth.py update` preserves local books and reuses verified checksums. Use `--app-only` if you prefer the per-book catalog. To keep a user-owned book locally, run `python3 thoth.py import /path/to/book.pdf`. The legacy archive procedures below apply only to existing verified archives.

 On the computer hosting Sol, install Python 3.11+ with SQLite FTS5. For a verified historical release package, obtain `thoth.tar.gz` and check it against `SHA256SUMS`. Do not assume the historical draft has been published. To install the current source instead, clone the master checkout to the host and run `python3 thoth.py install` from its root. This stages the current private paired-UI app and does not require gh. The package tarball procedure below is only for a package you already possess and have verified. Run in an empty folder containing it.

```sh
tar xzf thoth.tar.gz
sol app install ./thoth
sol open thoth
```

In Thoth, choose **Import both ZIPs from Downloads** with both archives in the host user's Downloads folder. Keep the filenames unchanged. The current setup does not need GitHub CLI. If a private library is already active, use the CLI update instead of replacing it. Thoth checks both digests before activating its private copy. Allow 5 GB of free space.

Once imported, open the app on the owner’s Sol devices via **Apps** (or `sol open thoth` locally), on Sol versions supporting private paired app discovery. An owner’s paired UI is not public sharing. This app does not copy books to other devices; it serves them from the host.

For installation from Sol's **Apps** screen, the channel operator first needs to host the signed record and app tarball on a Tor-enabled Sol node. This makes the app package and its catalog publicly retrievable. The library ZIPs stay private. Only do this if public distribution of the app is intended.

```sh
sol channel import sol-channel.bin --name thoth --blob thoth.tar.gz
sol channel list
```

Follow the resulting channel link in Sol and install Thoth on a Linux or macOS host with Python 3.11+. Use either the channel or a local install. Sol does not replace a local installation with a channel package.

For standalone use extract both ZIPs into the same folder and run `python3 reader.py` in Thoth. The reader ZIP includes 1,291 EPUBs and the search index. The pages ZIP includes 52 PDFs. Check the edition rights for your jurisdiction.
