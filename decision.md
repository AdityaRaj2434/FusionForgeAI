# FusionForge AI — Architecture Decision Records


Status: Accepted
Scope: this repository (original project source + compatibility layer)

## Ground rules (apply to every ADR below)

- Transcript `.pkl` caches are not part of this repository and are never
  loaded/unpickled (ADR-004).
- `main.py` (Streamlit app) and `assistant.py` (phidata/`phi.*`
  assistants) are preserved exactly as built. All compatibility behaviour lives
  outside them, in `launcher.py` + `compatibility_adapter.py`.
- No secrets in the repo. Keys come from environment variables only (see
  `.env.example`); the original zip contained no `.env` and no hardcoded keys.
- Local-only running. The app is not deployed as a public service (ADR-007).

---

## ADR-001: No main-source change — external launcher/adapter with pre-injection and monkeypatching

### Context
`main.py` and `assistant.py` are Aditya's original academic project (Fusion Forge,
demonstrated at KG Reddy College of Engineering and Technology). The goal is
to keep the *original* project running as built, not to rewrite it. Several
models the original code
calls have since been retired by their providers (ADR-002), two dependencies it imports are missing from its
own `requirements.txt` (`phidata` providing `phi.*`, and `pypdf`), it hardcodes a
Windows Python path (ADR-006), and it loads pickle caches (ADR-004).

### Decision
Keep `main.py`/`assistant.py` exactly as built. A separate launcher
(`launcher.py`) imports `compatibility_adapter.py` first; the adapter
pre-injects lightweight stand-ins into `sys.modules` for the unavailable/heavy
imports (e.g. `groq`, `langchain_groq`, `langchain_google_genai`, `phi.*`,
`transformers`, `serpapi`, `speech_recognition`, `pydub`, `yt_dlp` paths as
needed) and monkeypatches the specific behaviours listed in ADR-002…ADR-006,
then hands control to Streamlit running the untouched `main.py`.

### Alternatives considered
- **Edit `main.py` directly** (swap model names, fix paths, delete pickle code).
  Simpler to read, but changes the original project source,
  makes diffing against the academic original impossible, and risks silently
  changing behaviour Aditya recognises.
- **Full rewrite** in a modern stack. Rejected: out of scope, loses the original project, and would need product decisions, not just engineering.
- **Fork-and-modify with a patch file.** Still changes source; patch drift is
  harder to audit than one adapter module.

### Consequences
- Positive: original source is preserved as built (hashes are listed in the README); every deviation from original behaviour is in one auditable
  place (the adapter) and labelled compatibility-layer where it is not faithful.
- Positive: reverting to true original behaviour later (e.g. with real Groq /
  Google / SerpAPI keys) means removing adapter injections, not un-editing code.
- Negative: monkeypatching is fragile — if `main.py` changes, injections may
  silently stop matching. Mitigation: adapter should fail loudly on unexpected
  import shapes rather than fall through to real heavy imports.
- Negative: a reader of `main.py` alone will not see actual runtime behaviour;
  this file plus adapter comments are the map.

---

## ADR-002: Dead-model translation to the OpenRouter free route

### Context
Every LLM model named in the original code is shut down:

| Where | Original model | Shutdown | Provider-suggested replacement (not used here) |
|---|---|---|---|
| `main.py` ×5 call sites + `ChatGroq` init | `llama-3.3-70b-versatile` (Groq) | 2026-08-16 | `openai/gpt-oss-120b` on Groq |
| `assistant.py` `get_video_summarizer` | `llama3-70b-8192` (Groq via `phi`) | 2025-08-30 | — |
| `assistant.py` `get_chunk_summarizer` | `llama-3.2-90b-vision-preview` (Groq via `phi`) | 2025-04-14 | — |
| `main.py` RAG embeddings | `models/embedding-001` (Google) | 2025-10-30 | see ADR-003 |

Running the project should not require paid API usage; a free route is
available when no Groq API key is configured.

### Decision
The adapter intercepts Groq-style chat calls (`Groq(...).chat.completions.create`
and the `ChatGroq` / `phi.llm.groq.Groq` surfaces used by the original code) and
routes them to an OpenRouter free helper subprocess (`openrouter/free`, cost 0).
The original model-name strings in `main.py`/`assistant.py` are left untouched;
translation happens entirely in the adapter. Streaming responses are adapted to
the chunk shape `main.py` expects (`chunk.choices[0].delta.content`).

### Alternatives considered
- **Use Groq's suggested replacement `openai/gpt-oss-120b`.** Correct long-term
  fidelity move, but requires the author's own `GROQ_API_KEY`, which was not available
  in every environment. Users can supply their own key (see README).
- **Install the real `groq`/`langchain-groq` SDKs and let calls fail.** Pointless:
  dead models + no key = guaranteed runtime failure.
- **Local LLM (Ollama etc.).** A local model needs substantial RAM/GPU resources; quality/latency
  would be poor on typical student laptops and install size large. Rejected.
- **Paid API route.** Violates the earn-first/free-tier standing rule.

### Consequences
- Positive: chatbot, YouTube summariser, and visualisation keyword generation
  work end-to-end at zero cost with no key handling in this repo.
- Negative: output quality/persona will differ from Llama-3.3-70B on Groq;
  free-route rate limits and availability are outside our control; the vision
  model path (`llama-3.2-90b-vision-preview`) has no true equivalent here and is
  effectively text-only in the current setup.
- Negative: prompts/transcripts/user text now egress to OpenRouter (see
  `securityaudit.md` network-egress rows). Local-only use keeps this to
  Aditya's own inputs.
- Reversal path: if Aditya supplies `GROQ_API_KEY`, the adapter route can be
  switched to real Groq with model names translated to live equivalents; that
  is a new decision, not a silent change.

---

## ADR-003: Local hashing/TF embeddings + real FAISS instead of dead Google `embedding-001`

### Context
`main.py` builds its RAG index with
`GoogleGenerativeAIEmbeddings(model="models/embedding-001")` +
`FAISS.from_documents(...)`. `models/embedding-001` was shut down 2025-10-30,
a `GOOGLE_API_KEY` may not be configured (the variable is only implied by the
`langchain-google-genai` library; `main.py` never reads it explicitly), and
`pypdf` — needed by `PyPDFLoader` — is missing from the original
`requirements.txt`.

### Decision
The adapter supplies a local, deterministic hashing/TF-style embedding function
(no network, no key, no model download) and a real `faiss-cpu` index behind the
same `FAISS.from_documents` / retriever surface `main.py` uses. PDF/text loading
is provided by the adapter's lightweight loaders (with `pypdf` as a small,
pure-Python dependency) instead of the full LangChain stack.

### Alternatives considered
- **Google's current embedding model with Aditya's key.** Best fidelity, blocked
  on a key we don't have; listed as an External Infrastructure Action.
- **`sentence-transformers` local model.** Better semantic quality than hashing,
  but pulls in `torch` (hundreds of MB, slow on typical laptops) — rejected under
  ADR-005's lightweight-deps rule.
- **Drop RAG entirely / stub it to return nothing.** Rejected: document Q&A is a
  headline feature; a real (if weaker) index keeps the feature honest and
  demoable.

### Consequences
- Positive: RAG works offline, deterministically, at zero cost; uploaded
  document text does not egress to Google.
- Negative: hashing/TF embeddings are lexical, not semantic — retrieval quality
  on paraphrased questions will be noticeably worse than `embedding-001`.
  This limitation is stated in the README; it is not
  evidence of the original system's retrieval quality.
- Negative: embedding dimension/semantics differ from the original, so any
  pre-built original FAISS index would be incompatible (none was in the zip).

---

## ADR-004: Pickle cache exclusion + load block

### Context
Older working copies of the project contained `transcript_cache_*.pkl` files.
`main.py` loads such a
cache with `pickle.load(f)` whenever `transcript_cache_{video_id}.pkl` exists
in the working directory, and writes new ones with `pickle.dump`. Unpickling is
arbitrary code execution if a file is attacker-controlled; the provenance of
any such cache file found on disk is untrusted.

### Decision
1. No `.pkl` cache files are included in this repository.
2. They are never loaded, unpickled, or inspected by execution — by anyone,
   including tooling. (Plain directory listing/metadata only.)
3. The adapter blocks `pickle.load` at runtime and masks transcript-cache
   existence (the `os.path.exists(cache_file)` check in `main.py` must never
   see a stale or planted cache), so the original code path cannot load
   a pickle even if a file is dropped into the working directory.
4. `.gitignore` excludes `*.pkl` and `transcript_cache_*.pkl` so caches can
   never be committed accidentally.

### Alternatives considered
- **Load them once to convert to JSON.** Rejected outright: conversion requires
  unpickling, which is exactly the unsafe operation.
- **Delete them.** Rejected: they are Aditya's files and may matter to him;
  keeping them out of the repository preserves safety.
- **Leave them in the working copy and rely on discipline.** Rejected: one
  matching `video_id` would trigger `pickle.load` automatically.

### Consequences
- Positive: the pickle-load surface is neutralised in the current runtime
  without editing `main.py`.
- Negative: previously cached transcripts are unavailable; YouTube summarisation
  re-fetches transcripts (slower, network-dependent, may hit YouTube limits).
- Residual risk: `main.py` still *contains* the pickle code. If anyone runs
  `main.py` without the launcher/adapter, the risk returns in full. This is
  noted in `securityaudit.md` and is a core
  reason for ADR-007 (local-only).

---

## ADR-005: Lightweight dependencies; compatibility-layer paths labelled

### Context
Original `requirements.txt` pins a heavy 2025-era stack (`torch==2.0.1`,
`transformers==4.35.0`, `langchain==0.3.19` + community/google/groq add-ons,
`groq==0.5.0`, `faiss-cpu==1.10.0`, `streamlit==1.42.2`, `yt-dlp`, …) yet omits
two packages the code imports (`phidata`, `pypdf`). Installing that stack in
a typical laptop would be slow, fragile, and mostly pointless:
the models those libraries would call are dead (ADR-002/003).

### Decision
Install only what the app actually executes: Streamlit, `faiss-cpu`,
`pypdf`, and small pure-Python helpers (exact set in `requirements.txt`). Do **not** install `torch`, `langchain*`, the `groq`
SDK, `transformers`, or `phidata`. Their import surfaces are provided by the
adapter as follows, each explicitly labelled:

| Original dependency / feature | Current treatment | Fidelity |
|---|---|---|
| `groq`, `langchain_groq.ChatGroq`, `phi.llm.groq.Groq` | Adapter shim → OpenRouter free helper (ADR-002) | Current model via adapter |
| `langchain_google_genai` embeddings | Local hashing/TF embeddings (ADR-003) | Local embeddings |
| `langchain_community` FAISS + loaders, text splitter | Real `faiss-cpu` + adapter loaders/splitter | Mostly faithful |
| `transformers` `bert-base-uncased` classifier | Handled by the compatibility layer. In `main.py` the classifier is called in `classify_input`, while routing itself uses keyword/URL checks, so observable behaviour is preserved. | Compatibility layer |
| `serpapi.GoogleSearch` (real-time data) | Active when `SERPAPI_KEY` is configured; without a key the chatbot answers from the model alone. | Optional |
| `speech_recognition` + `pydub` + `yt_dlp` audio fallback | Transcript-API path is primary, with audio download/transcription as the fallback where the environment supports it. | Environment-dependent |
| `deep_translator.GoogleTranslator` | Network call to Google Translate if available; failure already falls back to original text in `main.py`. | Faithful when online |

### Alternatives considered
- **Install the full original `requirements.txt`.** Rejected: multi-GB, old pins
  likely to conflict/fail on current Python, and still non-functional due to
  dead models and missing keys.
- **Upgrade all pins to current versions.** A rewrite-scale effort with
  behaviour-change risk; not needed to run the original project.

### Consequences
- Positive: fast, reproducible local setup; small attack surface; no model
  downloads (BERT weights etc.).
- Negative: compatibility-layer features must never be demoed or described as
  working originals. The table above is the honesty contract.
- Negative: adapter shims must match the exact attribute shapes `main.py`
  touches; mismatches fail at runtime, so smoke-testing each feature path is
  required before calling a feature "working".

---

## ADR-006: Windows interpreter path translation in `execute_python_code`

### Context
`main.py`'s Python Interpreter feature hardcodes
`C:\Users\adira\AppData\Local\Programs\Python\Python311\python.exe` and runs
user-supplied code via `subprocess.Popen([python_exe, "-c", code], shell=False)`
with a 100-second timeout. That path does not exist on Linux, so the feature
would always error outside the original Windows machine.

### Decision
The adapter translates that exact hardcoded path to `sys.executable` at runtime
(e.g. by intercepting the `subprocess.Popen` call / path value), leaving
`main.py` untouched. `shell=False` and the timeout behaviour of the original
code are preserved.

### Alternatives considered
- **Leave it broken.** Rejected: Python Interpreter is a headline feature and
  the fix is trivial and behaviour-preserving on the target platform.
- **Edit the path in `main.py`.** Violates ADR-001.
- **Sandbox the execution properly (containers, seccomp, restricted user).**
  The right answer for any public deployment, but out of scope for a
  local-only project; recorded as a hard blocker in `securityaudit.md` instead
  of being half-built here.

### Consequences
- Positive: interpreter feature works on Linux exactly as it did on Aditya's
  Windows machine.
- Note: this feature executes the Python code the user enters, by design. Locally, that means "Aditya runs his own code on
  his own machine". Exposed to any network, it must stay on the user's own machine. ADR-007 (local-only, loopback binding) is the
  only thing making this acceptable, and `securityaudit.md` notes it is for
  local use only.

---

## ADR-007: Local-only running; no public deployment

### Context
The original code has no authentication, no authorisation, no rate limiting,
an unauthenticated code-execution feature (ADR-006), a pickle-load path
(ADR-004, mitigated only while the adapter is in front), `unsafe_allow_html=True`
markdown, and file-upload handling that writes uploads to `temp_docs/` under
their original filenames. It was an academic demo, not a hardened service.

### Decision
- The app runs locally only: Streamlit bound to loopback, no tunnel, no
  port-forward, no cloud deploy, no public hosted instance.
- `.gitignore` excludes `.env`, virtual environments, and `*.pkl` caches so
  secrets and stale caches cannot be committed accidentally.
- Any future public deployment requires a separate hardening pass (auth,
  sandboxed/absent code execution, pickle code removed from source, upload
  validation, rate limiting, dependency upgrades) and a fresh security audit.
  That pass would change the original source and is out of scope here.

### Alternatives considered
- **Deploy behind a password / obscure URL.** Rejected: obscurity is not a
  control for a code-execution feature.
- **Deploy with the interpreter feature disabled via adapter.** Plausible future
  option, but still leaves pickle/HTML/upload/auth gaps; not approved, not done.

### Consequences
- Positive: the project can be run and evaluated locally with contained risk.
- Negative: there is no hosted demo link until a hardening pass is done.
  The project is described honestly as an academic major project, with
  compatibility paths documented per ADR-005.
