# FusionForge AI

![FusionForge AI — five AI tools, one workspace](assets/fusionforge-cover.png)

## What it is

**FusionForge AI** is a unified, agentic AI workspace built as a single
Streamlit application. It brings several AI tools that students and
developers normally use in separate places — an LLM chatbot, document
question-answering with retrieval (RAG), a Python interpreter, data
visualisation, and a YouTube video summariser — into one interface, so a
user can move between chatting, reading documents, running code,
plotting data, and summarising videos without switching platforms.

It was our college **major project** (see
[About this project](#about-this-project) and [History](#history)
below), and it is published here openly as a record of that work. It
runs locally on your own system — see [How to run](#how-to-run).

## What it does

- **Chatbot** — conversational assistant powered by a Groq-hosted LLM,
  with optional real-time web search (SerpApi) for current information.
- **Q&A using LLM (RAG)** — upload a PDF or text document; the app
  splits it into chunks, embeds them into a FAISS vector store, and
  answers your questions from the retrieved passages instead of guessing.
- **Python Interpreter** — write Python in the UI, run it, and see the
  output immediately (local use only — see
  [Running locally](#running-locally)).
- **Visualizer** — turn an uploaded CSV or a text topic into charts and
  flowcharts (Plotly / Graphviz).
- **YouTube Summarizer** — paste a video URL; the app fetches the
  transcript and produces a structured summary, key concepts, and a
  chapter-wise breakdown, with translation to your chosen language.
- **Homepage / Contact** — the project's landing and contact pages,
  inlined into the app.

## Screenshots

| Homepage | Chatbot |
|---|---|
| ![FusionForge AI homepage](assets/screenshots/homepage.png) | ![Chatbot for Data Science](assets/screenshots/chatbot.png) |

| Python Interpreter | Visualizer |
|---|---|
| ![Python Interpreter](assets/screenshots/python-interpreter.png) | ![Visualizer](assets/screenshots/visualizer.png) |

| Document Q&A (RAG) | YouTube Summarizer |
|---|---|
| ![Document Question Answering](assets/screenshots/document-qa.png) | ![YouTube Summarizer](assets/screenshots/youtube-summarizer.png) |

## Why we created it

The problem we set out to solve — stated in our research paper — is
**fragmented workflows**. A student or developer working with AI
constantly switches between tools: one site to chat with an LLM, another
to ask questions about a PDF, an editor/terminal to run code, a
spreadsheet or plotting tool for charts, and YouTube plus manual notes
to learn from a video. Every switch breaks context and wastes time.

FusionForge AI was created to remove that switching: one workspace where
the same session can chat, read a document, execute code, visualise
data, and summarise a video.

## Why we chose this approach

- **One unified platform instead of separate tools** — the core idea of
  the project: the value is in the combination and the seamless
  transitions between tasks, not in any single feature.
- **Streamlit for the interface** — it let a student team build a
  complete multi-feature web UI in pure Python, fast, without a separate
  frontend stack.
- **LangChain-style RAG with FAISS** — document Q&A needed retrieval,
  not just a chatbot: chunking + embeddings + a FAISS vector index gives
  answers grounded in the uploaded document.
- **Groq-hosted LLMs** — fast inference with a free tier, which mattered
  for a college project with no budget; models such as Llama provided
  the chat, summarisation, and report generation.
- **BERT (transformers)** — used on the homepage for input
  classification/routing experiments.
- **Python everywhere** — code execution, data handling (pandas/Plotly),
  transcripts (youtube-transcript-api / yt-dlp), and translation
  (deep-translator) all live in one language and one app.

## Things you can do with it

Once it is running (steps below), good first things to try:

1. Ask the **Chatbot** to explain a topic, then ask a follow-up — it
   keeps the conversation context.
2. Upload `samples/sample-doc.txt` in **Q&A using LLM** and ask
   questions whose answers are inside the document.
3. Upload your own class notes or a research PDF and quiz yourself from
   it.
4. Run a small Python program in the **Python Interpreter** — loops,
   functions, data structures — and see the output instantly.
5. Upload `samples/sample-data.csv` (or your own CSV) in the
   **Visualizer** and plot relationships between columns.
6. Paste a captioned YouTube lecture URL into the **YouTube
   Summarizer** and read the summary, key concepts, and chapters instead
   of rewatching the whole video.
7. Read the code: `main.py` is the original student codebase, preserved
   exactly as built, with a small compatibility layer mapping retired model
   names to current equivalents.

## About this project

FusionForge AI was built as a **major project** at **KG Reddy College of
Engineering and Technology** (Batch A-04). It is a group project by a
five-member student team, led by Aditya Raj as team leader, under the
guidance of our mentor. It is shared here as a record of the work we
designed, built, and demonstrated during college — an academic project,
not a commercial platform.

The work was also published as a Taylor & Francis book chapter (see
[Research paper](#research-paper) below).

## History

- **College major project (KG Reddy College of Engineering and
  Technology, Batch A-04):** a five-member team — led by Aditya Raj as
  team leader/captain, with Abhishek Shukla, Alapati Hari Priya, Banoor
  Nagasree, and Madasudan Vaishnav Kumar — designed and built
  FusionForge AI under the mentorship of Ms. Nasra Fatima, Assistant
  Professor. The system was demonstrated academically at college.
- **Research paper:** the team documented the system in the paper
  *"FusionForge AI: A Unified Platform for AI Interaction, Code
  Execution, Graph Plotting, Document Analysis, and YouTube
  Summarization."*
- **Published chapter (2025):** the work was published as the Taylor &
  Francis book chapter *"Fusion-Forge AI Tool Integrated with AI"*
  (DOI [10.1201/9781003675242-35](https://doi.org/10.1201/9781003675242-35)).
- **Models retired:** the project was built in early 2025 on Groq models
  and a Google embedding model that were later retired by their
  providers, so the original code could no longer call them.
- **Published openly:** the repository is now public so anyone can see
  what we built in college, read the code, and run it locally.

## Was it professionally/commercially available?

Honestly: **no — and it is not presented that way.** At the time,
FusionForge AI was an academic major project, built and demonstrated in
college; it was never commercially deployed, sold, or offered as a
professional product. What exists today is this open repository: the
original college codebase, published as a
portfolio record of the team's work. Anyone can clone it and run it
locally on their own system with their own free API key (see
[How to run](#how-to-run)); there is no hosted/public deployment, and
the app should not be deployed publicly as-is (see
[Running locally](#running-locally)).

### Team & mentorship

| Role | Name |
|---|---|
| Team Leader | **Aditya Raj** |
| Team member | Abhishek Shukla |
| Team member | Alapati Hari Priya |
| Team member | Banoor Nagasree |
| Team member | Madasudan Vaishnav Kumar |
| Mentor / Guide | Ms. Nasra Fatima, Assistant Professor |

## Research paper

This project is described in a published Taylor & Francis book chapter:

> **"Fusion-Forge AI Tool Integrated with AI"** (2025), in
> *Multi-Disciplinary Research and Sustainable Development*, Taylor &
> Francis.
> DOI: [10.1201/9781003675242-35](https://doi.org/10.1201/9781003675242-35)

The chapter itself is available from the publisher via the DOI link
above (it is not reproduced in this repository).

```bibtex
@incollection{raj2025fusionforge,
  author    = {Raj, Aditya and others},
  title     = {Fusion-Forge AI Tool Integrated with AI},
  booktitle = {Multi-Disciplinary Research and Sustainable Development},
  publisher = {Taylor \& Francis},
  year      = {2025},
  doi       = {10.1201/9781003675242-35},
  url       = {https://doi.org/10.1201/9781003675242-35}
}
```

The team's college research paper on the same system:

> Aditya Raj, Abhishek Shukla, Alapati Hari Priya, Banoor Nagasree, and
> Madasudan Vaishnav Kumar. **"FusionForge AI: A Unified Platform for AI
> Interaction, Code Execution, Graph Plotting, Document Analysis, and
> YouTube Summarization."** KG Reddy College of Engineering and
> Technology, Moinabad.

## Features

| Feature | What it does |
|---|---|
| Chatbot | Conversational LLM assistant, with optional real-time search (SerpApi) |
| Q&A using LLM (RAG) | Upload a document (PDF/text) and ask questions answered from retrieved chunks via FAISS |
| Python Interpreter | Write and run Python code from the UI and see the output instantly |
| Visualizer | Generate charts and flowcharts from text keywords or an uploaded CSV |
| YouTube Summarizer | Turn a video transcript into a structured summary with key concepts, chapter breakdown, and translation |
| Homepage / Contact | Project homepage and team/contact pages built into the app |
| Speech transcription | Audio transcription fallback for videos without captions |

## How to run

Follow these steps to run FusionForge AI on your own system. It runs
locally in your browser — nothing is deployed anywhere.

### Prerequisites

- **Python 3.12** (verified; check with `python --version` on Windows or
  `python3 --version` on Linux/macOS). Download from
  [python.org](https://www.python.org/downloads/) if needed — on Windows,
  tick **"Add python.exe to PATH"** during installation.
- **Git** ([git-scm.com](https://git-scm.com/downloads)) to clone the
  repository. (Alternatively, download the repository as a ZIP from
  GitHub and extract it.)
- A free **Groq API key** for the LLM features (step 4 below).
- Optional, only for flowchart rendering: the system **Graphviz** `dot`
  binary ([graphviz.org](https://graphviz.org/download/)).
- Optional, only for the audio-transcription fallback: **ffmpeg**.

### Step 1 — Clone the repository

```bash
git clone https://github.com/AdityaRaj2434/FusionForgeAI.git
cd FusionForgeAI
```

### Step 2 — Create and activate a virtual environment

**Windows (PowerShell):**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

> If PowerShell blocks the activation script, run
> `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` once in
> that window, then activate again. In Command Prompt (cmd) use
> `.venv\Scripts\activate.bat` instead.

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3 — Install dependencies

With the virtual environment activated:

```bash
pip install -r requirements.txt
```

Install from `requirements.txt` (the current dependency set).
`requirements-original.txt` is the original early-2025 pip-freeze, kept
for reference only — do not install it.

### Step 4 — Get a free Groq API key

1. Go to [console.groq.com](https://console.groq.com) and sign up / log
   in (the free tier is enough).
2. Open **API Keys** in the left sidebar
   ([console.groq.com/keys](https://console.groq.com/keys)).
3. Click **Create API Key**, give it a name (e.g. `fusionforge-local`),
   and copy the key — it is shown only once.

### Step 5 — Configure your `.env` file

Copy the example file, then edit `.env` and paste your key:

**Windows (PowerShell):**

```powershell
Copy-Item .env.example .env
notepad .env
```

**Linux / macOS:**

```bash
cp .env.example .env
nano .env
```

Set the values like this (no quotes, no spaces around `=`):

```dotenv
GROQ_API_KEY=your-groq-api-key-here
SERPAPI_KEY=
```

- `GROQ_API_KEY` — **required** for the Chatbot, Q&A, and YouTube
  Summarizer LLM features.
- `SERPAPI_KEY` — **optional**. It enables real-time web search answers
  in the Chatbot. Without it the app still runs; the chatbot simply
  answers from the model alone and real-time search returns no data.
- Leave the other variables in `.env.example` empty — they are only for
  the compatibility adapter's optional fallback route.

`.env` is gitignored. Never commit it or share your key.

### Step 6 — Launch the app

With the virtual environment still activated:

```bash
streamlit run launcher.py --server.headless true --server.address 127.0.0.1 --server.port 8501
```

Then open **http://127.0.0.1:8501** in your browser. Use the sidebar
**Options** menu to switch between Homepage, Q&A using LLM, Chatbot,
Python Interpreter, Visualizer, YouTube Summarizer, and Contact.

> Always launch via `launcher.py`, not `main.py` directly — the launcher
> installs the compatibility adapter that routes the original code's retired
> model names to current equivalents (see "Compatibility note" below).

### Step 7 — Try each feature

- **Chatbot:** Select **Chatbot** in the sidebar, type a question in the
  chat box (e.g. "Explain RAG in simple words") and press Enter.
- **Q&A using LLM (RAG):** Select **Q&A using LLM**, upload
  `samples/sample-doc.txt` (or your own PDF/text file) in the sidebar
  uploader, wait for "Vector Store DB Is Ready!", then ask a question —
  for the sample document, try: *"What is the Project Copper Lantern
  verification number?"*
- **Python Interpreter:** Select **Python Interpreter**, enter code such
  as `print('Hello, Data Science')` and click **Run Code**. (Local use
  only — see Security below.)
- **Visualizer:** Select **Visualizer**, choose **CSV Upload**, upload
  `samples/sample-data.csv`, pick a visualization type and axes (e.g.
  study hours vs exam score). Or choose **Text Input**, enter a topic,
  and click **Generate Visualization**.
- **YouTube Summarizer:** Select **YouTube Summarizer**, paste a YouTube
  URL, choose the output language, and click **Summarize Video**. This
  needs internet access and a video with captions; if YouTube blocks
  caption fetching from your network, this feature will not return a
  summary.

### Step 8 — Stop the server

Press **Ctrl+C** in the terminal running Streamlit. To leave the virtual
environment afterwards, run `deactivate`.

### Troubleshooting

- **`streamlit: command not found` / `'streamlit' is not recognized`** —
  the virtual environment is not activated. Re-run the activation
  command from Step 2, then launch again.
- **Port 8501 already in use** — another Streamlit app is running.
  Either stop it, or launch on a different port, e.g.
  `--server.port 8502`, and open http://127.0.0.1:8502 instead.
- **LLM features fail or return errors** — check that `.env` exists in
  the project root, that `GROQ_API_KEY` is filled in with no quotes or
  spaces, and that you restarted the app after editing `.env`. Also
  confirm the key is active at
  [console.groq.com/keys](https://console.groq.com/keys).
- **Model errors mentioning retired models** (`llama-3.3-70b-versatile`,
  `llama3-70b-8192`, …) — you launched `main.py` directly. Stop the app
  and launch with `launcher.py` as in Step 6; the adapter translates
  those retired names to current models automatically.
- **Windows: `python` opens the Microsoft Store or is not recognised** —
  Python was not added to PATH. Reinstall from python.org with "Add
  python.exe to PATH" ticked, or use the `py` launcher (`py -m venv
  .venv`) as in Step 2.
- **Flowcharts do not render** — install the system Graphviz `dot`
  binary (see Prerequisites) and restart the app. Other features work
  without it.
- **YouTube Summarizer returns nothing** — the video may have no
  captions, or YouTube may be blocking caption requests from your
  network/IP. Try a different video with captions, or a different
  network.

## Architecture

```
launcher.py          entry point — installs the adapter, runs main.py
compatibility_adapter.py   compatibility layer (see "Compatibility note" below)
main.py              original Streamlit app (969 lines, preserved as-is)
assistant.py         original YouTube research assistants (preserved as-is)
index.html / style.css / script.js   homepage assets read by main.py
samples/             demo document + CSV for RAG and Visualizer
decision.md          architecture decision records
securityaudit.md     security audit notes
assets/              screenshots and project diagrams
```

### System architecture

```mermaid
flowchart TD
    User([User in browser]) --> UI[Streamlit UI<br/>main.py — original app]
    Launcher[launcher.py] --> Adapter[compatibility_adapter.py<br/>compatibility layer]
    Adapter --> UI
    UI --> Chat[Chatbot]
    UI --> RAG[Q&A using LLM<br/>RAG]
    UI --> Py[Python Interpreter<br/>local only]
    UI --> Viz[Visualizer]
    UI --> YT[YouTube Summarizer]
    Chat --> LLM[Groq-hosted LLM<br/>via adapter model translation]
    Chat -. optional .-> Search[SerpApi<br/>real-time search]
    RAG --> FAISS[(FAISS vector store)]
    RAG --> LLM
    YT --> Transcript[YouTube transcript<br/>youtube-transcript-api / yt-dlp]
    YT --> LLM
    Viz --> Plotly[Plotly charts /<br/>Graphviz flowcharts]
```

### Data flow (document Q&A)

```mermaid
flowchart LR
    Doc[Upload PDF / text] --> Split[Split into chunks]
    Split --> Embed[Embed chunks<br/>local hashing embeddings]
    Embed --> Index[(FAISS index)]
    Q[User question] --> Retrieve[Retrieve relevant chunks]
    Index --> Retrieve
    Retrieve --> Answer[LLM answers from<br/>retrieved passages]
    Answer --> Out([Answer in UI])
```

### Project diagrams

| System architecture | Data flow diagram |
|---|---|
| ![System architecture](assets/diagrams/system-architecture.png) | ![Data flow diagram](assets/diagrams/data-flow-diagram.png) |

| Flow chart | Class diagram |
|---|---|
| ![Flow chart](assets/diagrams/flow-chart.png) | ![Class diagram](assets/diagrams/class-diagram.png) |

**Tech stack:** Python · Streamlit · LangChain-style RAG · FAISS ·
Groq-hosted LLMs · Plotly · Graphviz · youtube-transcript-api / yt-dlp ·
deep-translator. At runtime, heavy/retired dependencies
(LangChain, phidata, torch/transformers, the Groq SDK) are replaced by the
adapter layer — see below.

## Compatibility note

This project was built in early 2025. The models it originally called
have since been retired by their providers (`llama-3.3-70b-versatile`, `llama3-70b-8192`,
`llama-3.2-90b-vision-preview`, `models/embedding-001`), and two
dependencies were missing from the original `requirements.txt`.

The original project source is preserved exactly as built. A small
external compatibility layer keeps it running on current models and
libraries
(`launcher.py` + `compatibility_adapter.py`):

- dead model names are translated at runtime to current equivalents
  (e.g. `openai/gpt-oss-120b`) served through the real Groq API when
  `GROQ_API_KEY` is set;
- RAG embeddings are computed locally (hashing embeddings) with a real
  `faiss-cpu` index — no fake cloud call;
- the original transcript pickle caches are excluded and the pickle-load
  path is blocked at runtime;
- a hard-coded Windows Python path in the original code is translated to
  the current interpreter at the subprocess seam.

SHA-256 of the preserved originals (verify against this repo):

```
main.py       e8a5cab9ec7101a1351a5d8cce810f72474fc3b45c4b492c1ef13020e91500bc
assistant.py  f3c1868af8c5acfa92fa4d5594f8871cd4afdde5db976697b3ccc3cd5231c002
```

Design rationale: [decision.md](decision.md) · Security review:
[securityaudit.md](securityaudit.md)

## Running locally

FusionForge AI is designed to run locally on your own system with your
own API key — see [How to run](#how-to-run) above. The Python
Interpreter executes the code you enter, so run the app on your own
machine and keep your `.env` file private. Engineering and security
notes are in [decision.md](decision.md) and
[securityaudit.md](securityaudit.md).

## Notes

- FusionForge AI is an academic major project, originally demonstrated
  at college and shared here as the team's original work.
- The YouTube Summarizer works with videos that have captions and
  needs internet access.
- Document Q&A uses local embeddings with a FAISS index, so uploaded
  documents are indexed on your own machine.

## Fork & collaborate

Interested developers and students are warmly welcome to fork
FusionForge AI, learn from it, and build on it for your own projects,
coursework, and experiments. If you use or extend this work, please
credit the FusionForge AI team — **Aditya Raj** (team leader),
**Abhishek Shukla**, **Alapati Hari Priya**, **Banoor Nagasree**, and
**Madasudan Vaishnav Kumar**, mentored by **Ms. Nasra Fatima** — and
link back to this repository
([github.com/AdityaRaj2434/FusionForgeAI](https://github.com/AdityaRaj2434/FusionForgeAI))
and the published chapter
([doi.org/10.1201/9781003675242-35](https://doi.org/10.1201/9781003675242-35)).

Want to use FusionForge AI in your own project, adapt a feature, or
understand how something works? Reach out — open an issue on this
repository or connect through the portfolio below. We are happy to
help with guidance on setup, architecture, and extending the project.
Ideas, improvements, and pull requests are welcome.

## Author

**Aditya Raj** — Python / Generative AI developer, Hyderabad.
Portfolio: https://adityaraj2434.github.io/aditya-portfolio/
