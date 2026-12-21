# FusionForge AI — Security Audit

Scope: this repository — original project code (`main.py`,
`assistant.py`, preserved as built), the compatibility layer
(launcher/adapter, optional free LLM route, local embeddings, pickle-cache
blocking),
and project hygiene files.
Method: plain-text reading of `main.py`/`assistant.py`/`requirements.txt`
and repository inspection. No `.pkl` file was loaded for this audit.

**Intended use: local running on the user's own machine (see `decision.md`
ADR-007).** FusionForge AI is an academic major project designed as a
single-user local application: it includes a Python interpreter feature,
local file uploads, and LLM API calls. The notes below record the
engineering considerations that apply to that design, and what a future
hosted version would add (authentication, sandboxing, rate limiting).

Note key: **In place** = control present · **Local-use design** = appropriate
for single-user local running · **Hosted-version item** = to add before any
hosted deployment.

| # | Check | Note | Details |
|---|---|---|---|
| 1 | No hardcoded secrets in source | In place | `main.py` reads `GROQ_API_KEY` and `SERPAPI_KEY` via `os.getenv` after `load_dotenv()`; no key literals found in `main.py`/`assistant.py`. `GOOGLE_API_KEY` is never read explicitly (implied by `langchain-google-genai`). |
| 2 | No `.env` / secret files in the repository | In place | No `.env` is committed; keys are environment-only. |
| 3 | Secrets kept out of version control | Local-use design | `.gitignore` covers `.env*` (except `.env.example`) and `*.pkl`. Ignore rules protect future commits; contributors must still never force-add secrets. |
| 4 | `.env.example` contains names only, no values | In place | Written with empty values for all variables. |
| 5 | Pickle deserialization of untrusted data | Local-use design | `main.py` does `pickle.load` on `transcript_cache_{video_id}.pkl` if present — Current setup: no caches in the repository, adapter blocks `pickle.load` and masks cache existence. Always launch via `launcher.py` so the adapter protections apply. |
| 6 | Pickle caches never executed/loaded | In place | The repository contains zero `.pkl` files and the adapter blocks loading them. |
| 7 | Arbitrary code execution feature | Hosted-version item | `execute_python_code` runs user-supplied code via `subprocess.Popen([python, "-c", code])`, 100 s timeout, same OS user, full filesystem/network access. By design for the local Python Interpreter feature; intended for the user's own machine. `shell=False` is used. |
| 8 | Code-execution sandboxing (container, restricted user, seccomp, resource limits) | Hosted-version item | Timeout-based limits; no CPU/memory/output caps, no network isolation, no read-only FS. A hosted version would add sandboxing around this feature. |
| 9 | Authentication | Hosted-version item | Single-user local application with no login; bind to loopback when running. |
| 10 | Authorisation / per-user isolation | Hosted-version item | Single-user design; `st.session_state` holds vectors/docs per session but there is no identity boundary. Shared `temp_docs/` and `temp_audio*` paths also collide across sessions. |
| 11 | Rate limiting / abuse controls | Hosted-version item | Local single-user app; a hosted version would add rate limiting for chat, summarisation, and code execution. |
| 12 | HTML injection (`unsafe_allow_html`) | Local-use design | Multiple `st.markdown(..., unsafe_allow_html=True)` calls, but the HTML strings inspected are static (headings/team/contact blocks). Risk rises if LLM/user content is ever interpolated into those blocks; LLM output rendered via `response_holder.markdown(response)` can still emit raw HTML/markdown tricks. Keep dynamic content out of those blocks. |
| 13 | File-upload validation (type, size, content) | Hosted-version item | Sidebar uploader accepts documents, CSV uploader accepts `csv`; `vector_embedding` writes uploads to `temp_docs/` under the **original filename** (`os.path.join(temp_dir, uploaded_file.name)`) with no size cap, no extension allowlist enforcement in code, no content sniffing, no path-traversal sanitisation of `uploaded_file.name`. A hosted version would add upload validation. |
| 14 | Path traversal via uploaded filenames / video IDs | Local-use design | Upload name joined unsanitised (see #13); `video_id` parsed from user URL and interpolated into `transcript_cache_{video_id}.pkl`. Streamlit/YouTube ID shapes limit this in practice, and the adapter masks cache existence, but the code itself does not sanitise. |
| 15 | Temporary-file safety | Local-use design | Predictable names (`temp_docs/`, `temp_audio.wav`, `temp_audio_segment.wav`) in the working directory, cleaned up on the happy path only; failures can leave uploaded documents/audio on disk. `.gitignore` covers them; disk hygiene is manual. |
| 16 | SSRF / arbitrary URL fetch | Local-use design | YouTube URL is user-supplied and passed to transcript API and (in original) `yt_dlp` download. No allowlist validation beyond `v=` parsing. The user supplies their own video links; the current setup uses the transcript path first. |
| 17 | Network egress — LLM provider | Local-use design | Prompts/transcripts/document Q&A context go to the configured LLM provider (Groq, or the optional free route). Necessary for function, but user content leaves the machine; free-route data policies apply. No key for either is stored in this repo. |
| 18 | Network egress — Google Translate / speech | Local-use design | `deep_translator.GoogleTranslator` sends transcript/summary text to Google Translate; original `recognize_google` sends audio to Google. The current setup uses speech recognition where available; translation fallback to original text exists on failure. Privacy note only for local use. |
| 19 | Network egress — SerpAPI / YouTube | Local-use design | Search queries + `SERPAPI_KEY` go to SerpAPI when configured, and video IDs go to YouTube. Without a SerpAPI key, real-time search is off; transcript fetch still applies. |
| 20 | Dependency completeness | Local-use design | Original `requirements.txt` omits `phidata` (`phi.*`, imported by `assistant.py`) and `pypdf` (needed by `PyPDFLoader`) — the current requirements file covers both. The current `requirements.txt` installs a small set plus adapter shims. |
| 21 | Dependency currency / known-vulnerable pins | Hosted-version item | Original pins are 2025-era and old (`torch==2.0.1`, `transformers==4.35.0`, `groq==0.5.0`, `youtube-dl==2021.12.17`, `httpx==0.24.1`, …). The current setup avoids installing most of them (ADR-005), which is the mitigation. Do not `pip install -r requirements-original.txt`. |
| 22 | Supply-chain integrity (hashes, lockfile, trusted index) | Local-use design | Original requirements are version-pinned but hashless. Keep installs minimal and from PyPI only; exact versions are recorded in `requirements.txt`. |
| 23 | Dead-model / dead-API handling | In place | All four dead models (`llama-3.3-70b-versatile`, `llama3-70b-8192`, `llama-3.2-90b-vision-preview`, `models/embedding-001`) are translated in the adapter (ADR-002/003); no silent calls to shut-down endpoints with real keys. |
| 24 | Error handling / information leakage | Local-use design | Broad `except Exception` returning `str(e)` to the UI (interpreter, summariser, visualisations) can leak paths/provider errors. Fine locally; would need sanitising publicly. SerpAPI failure is swallowed to `None` (good). |
| 25 | Prompt-injection / untrusted-content handling | Local-use design | Uploaded documents and YouTube transcripts are fed to the LLM unsanitised; a crafted document/transcript can steer answers. Inherent to the feature set; local single-user use contains impact. No tool-calling from LLM output was found, which limits blast radius. |
| 26 | Session / state confidentiality | Local-use design | Chat history, uploaded-doc vectors, and docs live in Streamlit session state in memory; no persistence layer, no encryption at rest for temp files. Acceptable locally; not multi-user safe. |
| 27 | Transport security / binding | Local-use design | Streamlit local-only per ADR-007; must bind loopback (`127.0.0.1`), never `0.0.0.0`, no tunnel. No TLS (unnecessary on loopback, mandatory if this ever changes). Binding must be verified at launch, not assumed. |
| 28 | Logging / audit trail | Local-use design | No structured logging of code executions, uploads, or egress calls. The adapter logs route decisions; a hosted version would add structured audit logging. |
| 29 | Privacy of third-party data in the project | Local-use design | No third-party transcripts or caches are included in the repository. Team/acknowledgement text in `main.py` names the project team and mentor, as in the original academic project. |
| 30 | Public-deployment readiness | Hosted-version item | A hosted version would first address #5, #7, #8, #9, #10, #11, #13, #21 and receive a fresh audit. |

## Summary

The project is designed and documented for local, single-user running.
Secrets are environment-only, no caches or keys are committed, and the
compatibility adapter maps retired model names to current equivalents.
Items marked as hosted-version considerations are the standard additions
(authentication, sandboxing, upload validation, rate limiting) that a
future hosted edition would include.

## Operator actions

1. **Supply your own keys for full fidelity (optional):** create a local `.env`
   (never committed) with `GROQ_API_KEY`, `GOOGLE_API_KEY`, and/or
   `SERPAPI_KEY` if you want real Groq (with live replacement models, e.g.
   `openai/gpt-oss-120b`), real Google embeddings, or real-time search instead
   of the free routes. No key should ever be committed.
2. **Rotate any keys ever shared:** if the Groq/Google/SerpAPI keys used during
   the original academic project were ever shared (screenshots, repos,
   teammates), rotate/revoke them in each provider dashboard.
3. **No hosted deployment:** do not deploy, tunnel, or expose this app
   publicly without the hardening pass listed in #30.
4. **Provider dashboards:** set billing alerts, usage caps, or key scoping on
   Groq/Google/SerpAPI accounts as appropriate; the project can run on free
   tiers.
