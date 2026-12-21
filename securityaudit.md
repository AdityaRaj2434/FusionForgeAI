# Fusion Forge Revival — Security Audit (30-point)

Date: 2026-12-21
Scope: this repository — original code (`main.py`,
`assistant.py`, byte-identical to the zip), the revival design
(launcher/adapter, OpenRouter free route, local embeddings, pickle quarantine),
and project hygiene files.
Method: plain-text reading of `main.py`/`assistant.py`/`requirements.txt`,
directory/manifest inspection. No `.pkl` was loaded; no original code was
executed for this audit.

**Overall verdict: FAIL for any public/network deployment. Acceptable only as a
local-only, loopback-bound demo run by Aditya himself (see `decision.md`
ADR-007).** The original code was an academic demo and it shows: unauthenticated
arbitrary code execution, a pickle-load path, no auth, no rate limiting. The
revival mitigates some of this at runtime (adapter), but mitigations that live
outside `main.py` evaporate if `main.py` is run directly.

Status key: **PASS** = control present and evidenced · **WARN** = partial /
mitigated with residual risk · **FAIL** = control absent or unsafe ·
**N/A** = not applicable to this local revival.

| # | Check | Status | Evidence / notes |
|---|---|---|---|
| 1 | No hardcoded secrets in source | PASS | `main.py` reads `GROQ_API_KEY` and `SERPAPI_KEY` via `os.getenv` after `load_dotenv()`; no key literals found in `main.py`/`assistant.py`. `GOOGLE_API_KEY` is never read explicitly (implied by `langchain-google-genai`). |
| 2 | No `.env` / secret files in the delivered zip | PASS | Zip contained no `.env`; keys were env-only. Nothing to rotate from the zip itself (but see External Actions). |
| 3 | Secrets kept out of version control | WARN | `.gitignore` now covers `.env*` (except `.env.example`), `*.pkl`, `original/`, `quarantine/`. WARN because this protects future commits only; no repo exists yet and nothing has been pushed — keep it that way until Aditya approves. |
| 4 | `.env.example` contains names only, no values | PASS | Written with empty values; proposed adapter variables flagged as proposed, not wired. |
| 5 | Pickle deserialization of untrusted data | FAIL (original) / WARN (revival runtime) | `main.py` does `pickle.load` on `transcript_cache_{video_id}.pkl` if present — classic RCE sink. Revival: 11 caches quarantined, none in working copy, adapter blocks `pickle.load` and masks cache existence. Residual: running `main.py` without the launcher restores the sink in full. |
| 6 | Quarantined artifacts never executed/loaded | PASS | `quarantine/pkl/` holds the 11 files; revival copy has zero `.pkl`; audit used listing only. No tooling loads them. |
| 7 | Arbitrary code execution feature | FAIL | `execute_python_code` runs user-supplied code via `subprocess.Popen([python, "-c", code])`, 100 s timeout, same OS user, full filesystem/network access. By design for a local interpreter demo; instant RCE if reachable by anyone else. `shell=False` is the only mitigating detail. |
| 8 | Code-execution sandboxing (container, restricted user, seccomp, resource limits) | FAIL | None. Timeout only; no CPU/memory/output caps, no network isolation, no read-only FS. Required before any non-local use — or remove the feature. |
| 9 | Authentication | FAIL | No login of any kind in `main.py`; Streamlit app is open to whoever can reach the port. Acceptable only on loopback. |
| 10 | Authorisation / per-user isolation | FAIL | No users, no roles; `st.session_state` holds vectors/docs per session but there is no identity boundary. Shared `temp_docs/` and `temp_audio*` paths also collide across sessions. |
| 11 | Rate limiting / abuse controls | FAIL | None. Chat, summarisation, translation retries, and code execution can be invoked unboundedly — cost/DoS exposure the moment it is network-reachable (free-route quota exhaustion locally). |
| 12 | HTML injection (`unsafe_allow_html`) | WARN | Multiple `st.markdown(..., unsafe_allow_html=True)` calls, but the HTML strings inspected are static (headings/team/contact blocks). Risk rises if LLM/user content is ever interpolated into those blocks; LLM output rendered via `response_holder.markdown(response)` can still emit raw HTML/markdown tricks. Not a clean PASS. |
| 13 | File-upload validation (type, size, content) | FAIL | Sidebar uploader accepts documents, CSV uploader accepts `csv`; `vector_embedding` writes uploads to `temp_docs/` under the **original filename** (`os.path.join(temp_dir, uploaded_file.name)`) with no size cap, no extension allowlist enforcement in code, no content sniffing, no path-traversal sanitisation of `uploaded_file.name`. Malicious PDF/TXT parsing follows immediately. |
| 14 | Path traversal via uploaded filenames / video IDs | WARN | Upload name joined unsanitised (see #13); `video_id` parsed from user URL and interpolated into `transcript_cache_{video_id}.pkl`. Streamlit/YouTube ID shapes limit this in practice, and the adapter masks cache existence, but the code itself does not sanitise. |
| 15 | Temporary-file safety | WARN | Predictable names (`temp_docs/`, `temp_audio.wav`, `temp_audio_segment.wav`) in the working directory, cleaned up on the happy path only; failures can leave uploaded documents/audio on disk. `.gitignore` covers them; disk hygiene is manual. |
| 16 | SSRF / arbitrary URL fetch | WARN | YouTube URL is user-supplied and passed to transcript API and (in original) `yt_dlp` download. No allowlist validation beyond `v=` parsing. Locally this is Aditya fetching his own links; publicly it is an SSRF/abuse vector. Revival degrades the `yt_dlp` path. |
| 17 | Network egress — LLM provider | WARN | Original: prompts/transcripts/documents Q&A context → Groq. Revival: same content → OpenRouter free route via helper subprocess. Necessary for function, but user content leaves the machine; free-route data policies apply. No key for either is stored in this repo. |
| 18 | Network egress — Google Translate / speech | WARN | `deep_translator.GoogleTranslator` sends transcript/summary text to Google Translate; original `recognize_google` sends audio to Google. Revival degrades speech path; translation fallback to original text exists on failure. Privacy note only for local use. |
| 19 | Network egress — SerpAPI / YouTube | WARN | Original sends search queries + `SERPAPI_KEY` to SerpAPI and video IDs to YouTube. Revival stubs SerpAPI (no key, no real-time data — feature honestly off) and keeps transcript fetch. |
| 20 | Dependency completeness | FAIL (original) / WARN (revival) | Original `requirements.txt` omits `phidata` (`phi.*`, imported by `assistant.py`) and `pypdf` (needed by `PyPDFLoader`) — the original could not run from its own requirements. Revival installs a small set + adapter shims; exact revival pins are owned by the launcher work and must be recorded before calling setup reproducible. |
| 21 | Dependency currency / known-vulnerable pins | FAIL | Original pins are 2025-era and old (`torch==2.0.1`, `transformers==4.35.0`, `groq==0.5.0`, `youtube-dl==2021.12.17`, `httpx==0.24.1`, …). Revival avoids installing most of them (ADR-005), which is the mitigation; anything actually installed must be current and minimal. Do not `pip install -r` the original file. |
| 22 | Supply-chain integrity (hashes, lockfile, trusted index) | WARN | Original requirements are version-pinned but hashless. Revival: keep installs minimal, from PyPI only, and record exact versions; no install scripts from the zip were run. |
| 23 | Dead-model / dead-API handling | PASS (revival design) | All four dead models (`llama-3.3-70b-versatile`, `llama3-70b-8192`, `llama-3.2-90b-vision-preview`, `models/embedding-001`) are translated/stubbed in the adapter (ADR-002/003); no silent calls to shut-down endpoints with real keys. |
| 24 | Error handling / information leakage | WARN | Broad `except Exception` returning `str(e)` to the UI (interpreter, summariser, visualisations) can leak paths/provider errors. Fine locally; would need sanitising publicly. SerpAPI failure is swallowed to `None` (good). |
| 25 | Prompt-injection / untrusted-content handling | WARN | Uploaded documents and YouTube transcripts are fed to the LLM unsanitised; a crafted document/transcript can steer answers. Inherent to the feature set; local single-user use contains impact. No tool-calling from LLM output was found, which limits blast radius. |
| 26 | Session / state confidentiality | WARN | Chat history, uploaded-doc vectors, and docs live in Streamlit session state in memory; no persistence layer, no encryption at rest for temp files. Acceptable locally; not multi-user safe. |
| 27 | Transport security / binding | WARN | Streamlit local-only per ADR-007; must bind loopback (`127.0.0.1`), never `0.0.0.0`, no tunnel. No TLS (unnecessary on loopback, mandatory if this ever changes). Binding must be verified at launch, not assumed. |
| 28 | Logging / audit trail | WARN | No structured logging of code executions, uploads, or egress calls. Locally tolerable; publicly a hard FAIL. Adapter should at minimum log route/stub decisions for honesty checks. |
| 29 | Privacy of third-party data in the project | WARN | `original/` snapshot and quarantined caches may contain transcripts of third-party videos; excluded from git via `.gitignore` and never published without approval. Team/acknowledgement text in `main.py` names real people (guide/institution) — already in Aditya's academic project; republication is his call. |
| 30 | Public-deployment readiness | FAIL | Explicitly not ready: #5, #7, #8, #9, #10, #11, #13, #21 must be fixed in source (breaking byte-identical rule, needs Aditya's sign-off) plus fresh audit before any deploy, tunnel, or public GitHub push. |

## Summary counts

- PASS: 5 (#1, #2, #4, #6, #23)
- WARN: 15 (#3, #12, #14–#19, #22, #24–#29)
- FAIL: 10 (#5 original, #7, #8, #9, #10, #11, #13, #20 original, #21, #30;
  #5 and #20 are FAIL for the original code with revival-runtime mitigation)
- N/A: 0

No fake passes: every PASS above is backed by direct evidence from reading the
code or the directory layout. Anything depending on the coordinator's
launcher/adapter implementation (pickle block, loopback binding, exact revival
pins) is marked WARN/design-level until verified at runtime.

## External Infrastructure Actions (Aditya's actions — not done by Eva)

1. **Supply your own keys for full fidelity (optional):** create a local `.env`
   (never committed) with `GROQ_API_KEY`, `GOOGLE_API_KEY`, and/or
   `SERPAPI_KEY` if you want real Groq (with live replacement models, e.g.
   `openai/gpt-oss-120b`), real Google embeddings, or real-time search instead
   of the free/stubbed revival routes. Eva will not create accounts or keys
   for you, and no key should ever be pasted into chat or committed.
2. **Rotate any keys ever shared:** if the Groq/Google/SerpAPI keys used during
   the original academic project were ever shared (screenshots, repos, zips,
   teammates), rotate/revoke them in each provider dashboard. The zip itself
   contained no keys, so this is precautionary, based on history only you know.
3. **Approve before anything public:** no deploy, tunnel, public link, or
   GitHub push of this project without your explicit approval for that act.
   Public use additionally requires the hardening pass listed in #30.
4. **Decide the fate of the quarantined caches:** keep `quarantine/pkl/`
   untouched, archive it elsewhere, or delete it — your call. They will not be
   loaded either way.
5. **Provider dashboards:** any billing alerts, usage caps, or key scoping on
   Groq/Google/SerpAPI/OpenRouter accounts are yours to set; the revival is
   designed to run at ₹0 without them.
