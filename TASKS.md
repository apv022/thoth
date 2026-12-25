# Thoth tasks

## Backlog

- [ ] **Anchor-backed SolDrive books folder** — design and verify an optional migration from app-private books to `SolDrive/Thoth/Books`; keep the folder on Anchor and make it Online only on other paired devices before copying any content. Keep mutable search indexes, download/cache metadata and private reader state outside the synced folder. Avoid duplicate copies and verify hashes, scoped Raygent access, retention, rollback and no automatic phone/laptop downloads before switching a real library. Do not migrate existing user data automatically.

- [ ] **Raygent integration for on-demand audiobooks** — defer until Ares and Freeman Market have shipped. Provide a local-first Listen action for the reader and a narrow Raygent action for finding a title and queuing a chapter. Evaluate a local TTS engine (for example Kokoro on Anchor); stream and cache chapter-sized audio by text/voice/speed, retain reading/listening position across paired devices, and support cancellation. Preserve private library boundaries, offline reading and source/edition rights; do not publish audiobook renditions without the relevant permissions. Prove the workflow with disposable public-domain/synthetic material before shipping.

This is a future feature, not an active development task. The reader and its existing incremental library update remain the current workflow.
