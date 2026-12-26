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

**Owner release checklist (Linux amd64).** The manual [Verified Thoth release](../.github/workflows/sol-release.yml)
rebuilds from master and takes only a public record. It never needs the signing key.

1. Protect master, workflow edits and repository variable administration.
   Create the `thoth-release` environment with required review and master-only
   deployment rules. Set repository variables `THOTH_PUBLISHER` to Thoth’s
   independently verified public fingerprint and `THOTH_PREVIOUS_SHA256` to the
   protected ledger digest of the previous signed record. Use literal `first`
   only for an empty release history. Retain an independent ledger and a
   protected backup of the approved channel key. Never reset an existing channel.
2. Review rights, platform tests and source. Choose **one** signing method.
   Before signing, check the master SHA and compare the tar digest with an
   independent build. Build on Linux amd64 with Go 1.27.5 and the Sol SDK at
   `b43c3b95e4664198ef3bd154842953b7fa28aba3`. Both methods use the same publisher.

   - **Offline** — use the local signing example below. No Actions signing secret is required.
   - **Protected Actions** — store the approved Sol channel key file as single-line
     base64 only in the `thoth-release` environment secret `SOL_CHANNEL_KEY_B64`.
     Never supply a key as a workflow input or repository variable. As owner,
     dispatch [Protected Thoth signing](../.github/workflows/sol-sign.yml) on
     master with the full source SHA. Leave Compatible empty unless the data
     format was reviewed as unchanged from that exact previous signed version.
     Before approving the signing job, compare the build summary digest against
     the independent build and confirm the workflow, publisher and history.
     Only the isolated SDK signing step receives the credential. Download the
     public `sol-channel.bin` from `thoth-record-RUN_ID`. This run cannot publish.
     Verify the record independently using the rebuild below. Pass
     `--compatible VERSION` for an approved no-data-change claim. Retain the
     exact record for release review, as signing again can change its digest.

3. As the repository owner, dispatch **Verified Thoth release** on master
   with that full SHA and `base64 -w0 sol-channel.bin`. Leave Publish off.
   Leave Compatible blank unless the signed record explicitly attests no
   data change from the exact stated version. Check the verified archive
   digest, record digest and bootstrap command against the independent results.
   Verify provenance for both downloaded files with
   `gh attestation verify FILE --repo apv022/thoth --source-digest FULL_MASTER_SHA --source-ref refs/heads/master --signer-workflow apv022/thoth/.github/workflows/sol-release.yml --deny-self-hosted-runners`.
4. Only after release approval, set the **environment** variable
   `THOTH_RELEASE_APPROVAL` to `FULL_MASTER_SHA:SHA256_OF_SOL_CHANNEL_BIN`.
   Dispatch again with the same inputs and Publish on. Review the environment
   prompt. Publication requires both master push checks green, unchanged
   source and history, and an unused tag. It uploads exactly the verified tar
   and signed record, then checks Latest, the tag and both downloaded digests.
5. Clear the one-release approval. After success, archive the signed record
   and advance the protected previous digest. On failure inspect any existing
   tag, draft or release before retrying. Never overwrite a release, reset
   history or publish an unsigned substitute.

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
The protected workflow accepts only Linux amd64. For later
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

From the reviewed checkout, verify the independently rebuilt tar and candidate
record without any network or private key. This example is for a first release.
For later versions pass the prior record with `--previous` and its independently
pinned SHA-256 in place of `first`.

```bash
python3 sol/verify_release.py --publisher "${PIN:?}" --expected-previous first \
  --record ../thoth-out/sol-channel.bin --output ../thoth-verified
sha256sum ../thoth-verified/*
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
