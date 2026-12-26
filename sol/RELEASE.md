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

## Signed Sol SDK builds

This optional workflow requires the Sol 0.3.39 SDK commands `sol` and
`solpublish` (or a reviewed checkout providing them). It does not establish a
production publisher or publish a release. Keep the source install and
`python3 package_sol.py ../thoth` workflow for unsigned use.

**Build.** Start from a clean, reviewed checkout. Review the public catalog,
queue and licenses before distribution. Use Python 3.11+, Go and the SDK on
the target Linux or macOS computer. Set `PIN` to the independently verified
public Sol channel fingerprint for Thoth. No private key belongs here.
The SDK requires an ELF or Mach-O executable. The bundled launcher replaces
its own process with the existing Python reader. The host still needs Python
3.11+ with SQLite FTS5 and Poppler for PDFs. Upgrading downloads no runtime
dependencies or library content.

```bash
python3 test_signed_package.py
python3 package_sol.py ../thoth-out --publisher "${PIN:?}"
```

The test creates and discards a local signing key. The build writes one
unsigned, canonical `thoth-OS-ARCH.tar` in a new directory. Verify each target
on its own host before including it. The app ID, actions, scopes, paired UI
and private `appdata/thoth` layout match the portable reader. Never add
`library-root`, downloads, study state or a profile to this archive.

**Sign and verify.** For example, for a first Linux amd64 release, run these
steps separately with trusted SDK tools. Read the version from the reviewed
`sol/app.json`. Keep the signing key in protected storage outside the checkout,
staging and upload trees. Pass only the record and archive to the verifier.
For multiple targets, repeat `--artifact` in the same record. For later
versions, bump the manifest and replace `--first` with
`--previous /protected/latest-verified.bin` in both jobs. Never reset the
sequence or assume rollback compatibility after changing data formats.

```bash
cd ../thoth-out
args=(--app thoth --repository apv022/thoth --version 1.1.0 --publisher "${PIN:?}"
      --artifact linux-amd64=thoth-linux-amd64.tar --first)
solpublish sign "${args[@]}" --key "${CHANNEL_KEY_FILE:?}" --out sol-channel.bin
# On the independent verifier, recreate the same args and run
solpublish verify "${args[@]}" --record sol-channel.bin
```

Publish only after separate authorization and rights review. Use the exact
verified tar filenames and `sol-channel.bin` on the matching `vX.Y.Z` GitHub
release and make corresponding source available. The Reader appearance CI
artifact is an unsigned source build. Never use its digest as a publisher pin.

**Host operator.** On a fresh profile, independently confirm the publisher,
repository and target digest and use the exact `sol app bootstrap thoth
apv022/thoth FINGERPRINT SHA256` command from verification. Check the reader
with `sol open thoth`. Use `sol update --apps --check` before `sol update --apps`
on the host. Both commands cover all eligible apps. To stop trusting the
source run `sol app revoke-updates thoth INSTALLED_VERSION`. After a compatible
upgrade, `sol do sol.apps.rollback --id thoth` returns to the retained release.
Wait for the Python host to restart before reopening. A binary rollback cannot
restore a database. Back up and test restoration of appdata before upgrading.

Do not bootstrap over an existing local or direct installation. Keep its
existing library and update method unless you have separately planned and
tested a migration. A managed host can continue to use the current checkout's
`python3 thoth.py update` to acquire editions without overwriting its signed
reader. Use `--app-only` to avoid any book acquisition.
