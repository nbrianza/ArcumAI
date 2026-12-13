# Changelog

All notable changes to ArcumAI are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [Unreleased]

### Added

- GitHub Actions workflow (`.github/workflows/tests.yml`): pytest suite and Outlook add-in compile on every push and PR
- `requirements-dev.txt` (pytest); `INGEST_TIMEOUT_SEC` env var for admin-triggered ingestion
- Server answers plugin heartbeats with `heartbeat/ack`; the plugin uses it to detect a silent server (#20)
- Web login brute-force protection: after `LOGIN_MAX_ATTEMPTS` (default 6) failures per IP or per username within `LOGIN_WINDOW` (default 60 s) further attempts are blocked and logged (#37)
- `doc/ENV_VARIABLES.md` documents `RATE_LIMIT_*`, `WS_AUTH_*`, `WS_RECEIVE_TIMEOUT`, `WS_API_KEY`, `TESSERACT_CMD` and `POPPLER_PATH` (#40)
- Optional TLS (`SSL_CERTFILE`, `SSL_KEYFILE`, or `TLS_TERMINATED_UPSTREAM` behind a reverse proxy) and a startup WARNING when the server listens on a non-loopback address without TLS; setup guide in `doc/TLS_SETUP.md` (#38)

### Changed

- Numeric env vars are range-checked at startup and fail fast with a clear message (#27)
- Admin ingestion: one run at a time, below-normal priority, timeout reported instead of raised (#29)
- Plugin persists server-pushed config in `%APPDATA%\ArcumAI\Outlook\server-config.json` (#25)
- Plugin MAPI property URIs moved to `Core/MapiProperties.cs` (#31); `OutlookDataProvider` created per call (#30)
- Loopback email queue is bounded per user by `LOOPBACK_MAX_QUEUED_PER_USER` (default 10 waiting emails): an email above the limit is not queued and the sender gets a reply saying ArcumAI is busy and the email was not processed (#54)

### Removed

- `LOOPBACK_TIMEOUT` env var: it was documented but never applied; removed. Use `VSTO_LOOPBACK_TIMEOUT_MS` for the loopback email timeout (#53)

### Security

- Server and add-in logs no longer contain client content: email subjects and bodies, optimized prompts, chat and Outlook search queries, attachment and upload file names, and exception text that can quote them are replaced by request ids, sizes, counts and a sanitized file extension. Support correlates one email across `server.log` (`req=...`) and `plugin.log` (`ID: ...`) by its request id. The web chat log line no longer shows the start of the question, and the fallback ReAct agent no longer prints tool arguments to the console. A development-only switch (`LOG_CLIENT_CONTENT=true` together with `ARCUMAI_ENV=dev` on the server, `LogClientContent=true` in the local add-in configuration) logs the details again, with a startup WARNING. Log files written before this change (`logs/`, `plugin.log`, `plugin.log.old`) may still contain client data and should be purged by the operator (#39)
- Ingestion and watcher logs (`ingestion.log`, `watcher.log`, console and the admin ingestion output panel) no longer contain archive file or folder names or exception text that can quote them: a file is shown as `id=<first 12 hex of its content MD5> ext=<extension>` (`id=unavailable` if unreadable), successful watcher transfers show only the extension, and tracebacks appear only with `LOG_CLIENT_CONTENT` on. Failed files are still moved to the error folder; `doc/ENV_VARIABLES.md` shows how to find a file by its id. Existing `ingestion.log` and `watcher.log` files may still contain file names and should be purged by the operator (#52)
- `/documents` (archive downloads and chat Sources links) now requires login and enforces ownership: ADMIN reads every document, other users only documents under `data_archivio/<username>/` (case-insensitive); files at the archive root or under an unknown folder are ADMIN-only. Denials are logged with reason and IP only. Non-admin users lose access to documents outside their own folder (#36)
- The session cookie is marked `Secure` when TLS is enabled (`SSL_CERTFILE` and `SSL_KEYFILE`, or `TLS_TERMINATED_UPSTREAM=true`), so browsers never send it over plain HTTP; users must then always use the `https://` address (#50)
- RAG answers (web chat and Outlook loopback) for non-admin users use only chunks of documents under their own folder, with the same ownership rule as `/documents`; ADMIN retrieval is unchanged. The role is re-read from the user store when the RAG engine is built. No re-indexing needed for documents ingested from `input_utente/<username>/` (#45)
- Plugin: refuses to connect in cleartext to a non-loopback server (one `[ERROR] Connection refused` log line, no retry); set `UseSecureConnection` to true or use a `wss://` address in `config.json` and restart Outlook. Installations that used `ws://` to a remote server stop connecting until TLS is configured (#47)
- Plugin: a mail addressed to ArcumAI (in To, CC or BCC) is no longer sent through the mail server while the add-in is disconnected; the whole send is cancelled, the mail stays open and the user is notified, with one `WARNING` log line without mail data (#60)
- Plugin: a mail addressed to ArcumAI is no longer sent through the mail server when an error occurs in the send handler while the add-in is connected; the send is cancelled, the mail stays open and the user is notified, with one `ERROR` log line without mail data. If the error happens while the ArcumAI address is being removed, the open mail may already lack that address: check the recipients before sending again (#68)

### Fixed

- **Outlook add-in did not compile on `main`** — unescaped quotes in the config README string (`PluginConfigLoader.cs`)
- `requirements.txt` was UTF-16 and missing Presidio/spaCy NER packages and models (fresh installs ran without PII masking)
- Corrupted conversation files no longer crash history loading (#26)
- Rate limiter cleanup guarded by a lock (#28)
- Plugin: large multi-frame WebSocket messages corrupted accented characters at 8 KB boundaries
- Plugin: every JSON-RPC request gets a response, with proper error codes for invalid params/unknown methods (#22)
- Plugin: attachment size re-checked on disk and capped by encoded payload size before loading (#21)
- Plugin: loopback timeouts re-armed after reconnect, so unanswered requests no longer stay pending forever (#24)
- Plugin: each COM object released independently (#23); removed no-op catch/rethrow (#32)
- Web login throttle evicts failure records older than `LOGIN_WINDOW`; a stale record is gone by the first login attempt at or after 2 x `LOGIN_WINDOW` (#44)
- Login page: fields stay dark and readable when Chrome or Edge autofills saved credentials (#43)
- Plugin: localhost detection no longer accepts host names that merely contain `localhost` or `127.0.0.1`; `[::1]` is now recognised (#38)
- Plugin: a `wss://` ServerUrl (any letter case) is accepted as secure even when `UseSecureConnection` is false; the `ws://`/`wss://` prefix check is case-insensitive (#48)
- Outlook bridge authentication throttle no longer keeps an entry for every connecting IP; a failure record is gone by the first bridge connection at or after 2 x `WS_AUTH_WINDOW` (#51)
- Admin page re-ingestion keeps the document in its original archive folder (owner Sources links keep working) and no longer creates `_<timestamp>` copies; the document list shows one row per path, failed re-ingestions are put back in their folder and reported, and unsafe paths are rejected (#46)
- Web login and Outlook bridge authentication throttles measure time with a monotonic clock, so setting the system clock backwards or forwards neither extends nor shortens a block and no longer keeps failure records longer than 2 x the window (#59)
- Hybrid RAG search returns each chunk at most once (the BM25 index was built with raw database metadata, so the same chunk appeared twice and took the place of another relevant one); RAG answers no longer fail on an archive with fewer chunks than `RETRIEVER_TOP_K`; a BM25 error at query time is logged with its exception class only and the answer uses vector retrieval alone; the BM25 load warning shows only the exception class. New option `ingest.py --rebuild-bm25` rebuilds the keyword index from the database without processing the inbox. Existing installations: run once `.venv\Scripts\python ingest.py --rebuild-bm25` (check `$LASTEXITCODE`), then restart the server; until then duplicates remain (#71)
- A stale `ingestion.lock` left by a killed or crashed run no longer blocks ingestion: the lock is now held by the operating system for the whole run, so a lock file with no running owner is taken over with one WARNING log line, and a really running ingestion is still refused at any age. Ingest all on the Admin page no longer shows `Ingestion complete.` when the run is refused because one is already in progress, times out, cannot be started or crashes, and a failed lock removal logs the exception class only. Non-Windows keeps the old behaviour with no recovery. Upgrade: a run started by the old version holds no such lock and would look stale, so before upgrading stop the server and the watcher and check that no ingestion is left with `Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*ingest.py*" } | Select-Object ProcessId`; an empty result means it is safe to upgrade. A virtual environment install can list two processes for one run (#78)
- Ingest all on the Admin page no longer shows `Ingestion complete.` when the ingestion process exits with an error code, for example when it is killed or fails at startup; it shows `Ingestion did not finish. See the Ingestion Log box for details.` and the exit code in the Ingestion Log box (#78, #81)
- The Admin page and its actions (Refresh, Delete selected, Re-ingest selected, Ingest all) now read the role from the users file at page load and before every action, instead of the role cached at login: a removed user is sent to the login page and a demoted administrator gets Access denied, without a new login. A missing or unreadable users file also denies access (#85, Admin page part)

---

## [1.2.0] — 2026-06-11

### Added

**Conversation history**
- `src/conversations.py` — `ConversationStore` class persists per-user chat sessions as JSON files
- Sidebar conversation panel with session list, load, and delete
- Auto-title from first user message; newest-first ordering

**Admin panel** (`src/ui/admin.py`)
- User management: create, update password, delete users
- Trigger manual document ingestion from the UI
- System status display

**Automated test suite** — 134 tests across 3 tiers
- Tier 1 (fast, no deps): auth, rate limiter, NER masking, loopback queue, pending results
- Tier 2 (mocked): prompt optimizer, file readers, config constants, conversation store
- Tier 3 (integration): WebSocket bridge manager, ingest pipeline
- `tests/TEST_CASES.md` — full catalogue of all test cases

**Outlook plugin — client config push**
- Server pushes VSTO configuration (attachment limits, loopback email address, timeout) to the plugin during the `client/identify` handshake, eliminating hardcoded values in the C# client

**Optional WebSocket shared-secret authentication** (`WS_API_KEY` env var)
- Plugins send a `X-Api-Key` header; server rejects connections with an invalid key

### Changed

- `src/ui/footer.py` — file upload now validates content via magic bytes, not just extension; rejects files whose bytes don't match the declared type
- `src/ai/ner_masking.py` — PII placeholders now use UUID-based tokens (`__PII_xxxxxxxx__`) to prevent collisions with naturally occurring `<TYPE_N>` patterns in text
- `src/ai/prompt_optimizer.py` — rejects emails exceeding 100 000 characters before sending to Gemini; raises `ValueError` with a clear message
- `src/config.py` — Tesseract and Poppler paths read from `TESSERACT_CMD` / `POPPLER_PATH` env vars; emits a startup warning when OCR is disabled instead of silently failing
- `src/bridge/manager.py` — pending MCP futures cancelled immediately on disconnect (no more hung tool calls after reconnect); orphaned futures cancelled on WebSocket request timeout
- `src/bridge/pending_results.py` — temp file cleanup failures now logged instead of silently swallowed
- `src/ui/rate_limiter.py` — stale user entries evicted periodically to prevent unbounded memory growth
- `src/auth.py` — per-IP brute-force protection added to the WebSocket auth endpoint

### Fixed (Security)

- **STORAGE_SECRET fail-fast** — server refuses to start in production without `STORAGE_SECRET`; predictable default removed. Dev mode (`ARCUMAI_ENV=dev`) generates an ephemeral random secret and logs a warning.
- **Path traversal in admin ingestion** — `find_relative_path` and the admin file picker now reject filenames containing `..` or glob metacharacters
- **Path traversal in `find_relative_path`** — results validated to be inside `ARCHIVE_DIR` before serving
- **Log injection** — `user_id` sanitized at all bridge entry points (`\n`, `\r`, `\x1b` escaped)
- **C# payload logging** — attachment content redacted from debug logs in `VirtualLoopbackHandler`
- **C# `UseSecureConnection` flag** — enforced in WebSocket URL construction; `wss://` used when flag is set
- **Bare `except` clauses** — replaced with typed exceptions throughout; `on_message_sent` callback failures now logged
- **WebSocket inactivity timeout** — receive loop now times out after `WS_RECEIVE_TIMEOUT` seconds (default 120 s) to free zombie connections
- **Disconnect race condition** — timeout tasks cancelled on clean disconnect to prevent false timeout emails after reconnect
- **Payload size limit** — C# plugin enforces max payload size before sending to backend
- **Email address matching** — loose `StartsWith` fallback removed from loopback address check; exact match only

---

## [1.1.0] — 2026-03-09

### Added
- Token-based context management in `UserSession`
- Web UI refresh with improved layout and mode indicators

### Fixed
- 28 bugs and security issues identified in internal code review (Python + C#)
- `watcher.py` subprocess call updated from `main.py` to `ingest.py` after rename

---

## [1.0.0] — 2026-02-xx

Initial open-source release.

- Hybrid RAG pipeline (ChromaDB + BM25)
- Ollama local LLM with Gemini cloud fallback
- NER-based PII masking for cloud calls
- Outlook VSTO add-in with virtual loopback
- NiceGUI web interface with bcrypt authentication
- Multi-format document ingestion (PDF, DOCX, MSG, EML, XLSX, TXT)
- Hardware profiles (HIGH_RESOURCE / LOW_RESOURCE)
