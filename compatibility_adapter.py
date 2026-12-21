"""
FusionForge AI compatibility adapter layer.

The original main source code is preserved exactly as built; all
compatibility handling lives in this layer.
main.py / assistant.py are the original project source; this module is injected by
launcher.py BEFORE the original code runs. It provides, via sys.modules
pre-injection and narrow monkeypatches:

  * Groq-style chat (groq.Groq, langchain_groq.ChatGroq) translated from
    retired model names to a current free route (OpenRouter free helper),
    or to the real Groq API with a current model if GROQ_API_KEY is set.
  * Local hashing embeddings behind the GoogleGenerativeAIEmbeddings name
    (models/embedding-001 is retired) + a real FAISS index (faiss-cpu)
    behind the langchain_community FAISS name.
  * Minimal LangChain-surface compatibility (text splitter, loaders,
    prompt template, stuff/retrieval chains) so the original RAG code
    path runs unchanged without installing LangChain.
  * phi.* (phidata) surface for assistant.py, routed the same way.
  * Compatibility handling: transformers BERT pipeline (its scores are unused for
    routing in main.py), serpapi when no SERPAPI_KEY (real call if set).
  * Safety: pickle.load is blocked and transcript-cache existence is
    masked, so stale .pkl transcript caches can never be unpickled;
    the hardcoded Windows python.exe path is translated to the current
    interpreter for the Python Interpreter feature.
"""

import hashlib
import json
import math
import os
import pickle
import re
import subprocess
import sys
import types
from pathlib import Path

ADAPTER_LOG = []

# Retired model -> current equivalent (Groq deprecation table / Google).
MODEL_TRANSLATIONS = {
    "llama-3.3-70b-versatile": "openai/gpt-oss-120b",      # Groq shutdown 2026-08-16
    "llama3-70b-8192": "openai/gpt-oss-120b",               # Groq shutdown 2025-08-30
    "llama-3.2-90b-vision-preview": "meta-llama/llama-4-scout-17b-16e-instruct",  # 2025-04-14
    "models/embedding-001": "local-hash-embeddings-384d",   # Google shutdown 2025-10-30
}

OPENROUTER_HELPER = os.environ.get(
    "FUSIONFORGE_OPENROUTER_HELPER",
    str(Path.home() / "workspace/custom-connectors/custom.openrouter/bin/client.py"),
)
OPENROUTER_FREE_MODEL = os.environ.get("FUSIONFORGE_FREE_MODEL", "openrouter/free")


def _log(msg):
    ADAPTER_LOG.append(msg)
    print(f"[compatibility-adapter] {msg}", flush=True)


def translate_model(model):
    if model in MODEL_TRANSLATIONS:
        _log(f"model translated: {model} -> {MODEL_TRANSLATIONS[model]} (free route)")
        return MODEL_TRANSLATIONS[model]
    return model


# ---------------------------------------------------------------- LLM route
def _flatten_messages(messages):
    parts = []
    for m in messages:
        if isinstance(m, dict):
            role, content = m.get("role", "user"), m.get("content", "")
        else:  # LangChain-style message objects
            role = getattr(m, "type", "user")
            content = getattr(m, "content", str(m))
        parts.append(f"[{role}]\n{content}")
    return "\n\n".join(parts)


def llm_chat(messages, model=None, temperature=0.5, max_tokens=None):
    """One chat completion. Real Groq if a key is supplied, else free route."""
    current_model = translate_model(model) if model else "openai/gpt-oss-120b"
    groq_key = os.environ.get("GROQ_API_KEY")
    route = os.environ.get("FUSIONFORGE_LLM_ROUTE", "").lower()
    if groq_key and route != "openrouter":
        import requests

        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {groq_key}"},
            json={
                "model": current_model,
                "messages": [
                    m if isinstance(m, dict) else {"role": "user", "content": str(getattr(m, "content", m))}
                    for m in messages
                ],
                "temperature": temperature,
                **({"max_tokens": max_tokens} if max_tokens else {}),
            },
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    prompt = _flatten_messages(messages)
    proc = subprocess.run(
        [sys.executable, OPENROUTER_HELPER, "chat", OPENROUTER_FREE_MODEL, prompt],
        capture_output=True, text=True, timeout=180,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"OpenRouter free helper failed: {proc.stderr.strip()[:300]}")
    data = json.loads(proc.stdout)
    _log(f"free LLM call served by {data.get('model')} cost={data.get('usage', {}).get('cost')}")
    return data["choices"][0]["message"]["content"]


class _Message:
    def __init__(self, content):
        self.content = content
        self.role = "assistant"


class _Choice:
    def __init__(self, content):
        self.message = _Message(content)
        self.delta = _Message(content)


class _Completion:
    def __init__(self, content):
        self.choices = [_Choice(content)]


class _Completions:
    def create(self, model=None, messages=None, temperature=0.5, max_tokens=None, stream=False, **kw):
        text = llm_chat(messages or [], model=model, temperature=temperature, max_tokens=max_tokens)
        if stream:
            words = text.split(" ")
            return iter([_Completion(w + (" " if i < len(words) - 1 else ""))
                         for i, w in enumerate(words)])
        return _Completion(text)


class GroqClient:
    """Drop-in for groq.Groq used by main.py (chat.completions.create)."""

    def __init__(self, api_key=None, **kw):
        self.api_key = api_key
        self.chat = types.SimpleNamespace(completions=_Completions())


class ChatGroqLLM:
    """Drop-in for langchain_groq.ChatGroq used by the RAG chain."""

    def __init__(self, groq_api_key=None, model_name=None, model=None, **kw):
        self.model_name = translate_model(model_name or model or "llama-3.3-70b-versatile")

    def invoke(self, input, **kw):
        if isinstance(input, str):
            messages = [{"role": "user", "content": input}]
        elif isinstance(input, list):
            messages = input
        else:
            messages = [{"role": "user", "content": str(getattr(input, "content", input))}]
        return _Message(llm_chat(messages, model=self.model_name))

    __call__ = invoke


# ------------------------------------------------------- local embeddings
class LocalHashEmbeddings:
    """Deterministic local embeddings: hashed token buckets + TF, L2-normed.

    Honest local method (no fake Google call). Semantic quality is below a
    trained embedding model; retrieval still ranks by shared vocabulary.
    """

    def __init__(self, dim=384, model=None, **kw):
        self.dim = dim
        if model:
            translate_model(model)

    def _embed(self, text):
        vec = [0.0] * self.dim
        tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
        for tok in tokens:
            h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
            vec[h % self.dim] += 1.0
            vec[(h >> 16) % self.dim] += 0.5  # second bucket softens collisions
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts):
        return [self._embed(t) for t in texts]

    def embed_query(self, text):
        return self._embed(text)


# ------------------------------------------------- LangChain-surface shim
class Document:
    def __init__(self, page_content, metadata=None):
        self.page_content = page_content
        self.metadata = metadata or {}


class TextLoader:
    def __init__(self, file_path, **kw):
        self.file_path = file_path

    def load(self):
        return [Document(Path(self.file_path).read_text(errors="replace"),
                         {"source": str(self.file_path)})]


class PyPDFLoader:
    def __init__(self, file_path, **kw):
        self.file_path = file_path

    def load(self):
        from pypdf import PdfReader

        reader = PdfReader(str(self.file_path))
        return [Document(page.extract_text() or "",
                         {"source": str(self.file_path), "page": i})
                for i, page in enumerate(reader.pages)]


class RecursiveCharacterTextSplitter:
    def __init__(self, chunk_size=1000, chunk_overlap=200, **kw):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split_text(self, text):
        if len(text) <= self.chunk_size:
            return [text] if text.strip() else []
        chunks, start = [], 0
        step = max(1, self.chunk_size - self.chunk_overlap)
        while start < len(text):
            end = min(len(text), start + self.chunk_size)
            if end < len(text):  # prefer a whitespace boundary
                cut = text.rfind(" ", start + step, end)
                if cut > start:
                    end = cut
            chunks.append(text[start:end])
            if end >= len(text):
                break
            start = max(start + step, end - self.chunk_overlap)
        return [c for c in chunks if c.strip()]

    def split_documents(self, docs):
        out = []
        for d in docs:
            for chunk in self.split_text(d.page_content):
                out.append(Document(chunk, dict(d.metadata)))
        return out


class ChatPromptTemplate:
    def __init__(self, template):
        self.template = template

    @classmethod
    def from_template(cls, template):
        return cls(template)

    def format(self, **kw):
        return self.template.format(**kw)

    def invoke(self, values):
        return _Message(self.format(**values))


def create_stuff_documents_chain(llm, prompt):
    def _chain(values):
        docs = values.get("context", [])
        context = "\n\n".join(getattr(d, "page_content", str(d)) for d in docs)
        text = prompt.format(context=context, input=values.get("input", ""))
        result = llm.invoke(text)
        return getattr(result, "content", str(result))

    return _chain


class _Retriever:
    def __init__(self, store, k=4):
        self.store, self.k = store, k

    def invoke(self, query):
        return self.store.similarity_search(query, k=self.k)

    get_relevant_documents = invoke


def create_retrieval_chain(retriever, document_chain):
    class _Chain:
        def invoke(self, values):
            docs = retriever.invoke(values["input"])
            answer = document_chain({"context": docs, "input": values["input"]})
            return {"input": values["input"], "context": docs, "answer": answer}

    return _Chain()


class FAISSStore:
    """Real FAISS index (faiss-cpu) when available; numpy fallback labelled."""

    backend = "uninitialised"

    def __init__(self, docs, embeddings):
        self.docs = docs
        self.embeddings = embeddings
        vectors = embeddings.embed_documents([d.page_content for d in docs])
        self._vectors = vectors
        try:
            import faiss
            import numpy as np

            arr = np.array(vectors, dtype="float32")
            self._index = faiss.IndexFlatIP(arr.shape[1])
            self._index.add(arr)
            FAISSStore.backend = "faiss-cpu IndexFlatIP"
        except Exception as e:  # pragma: no cover - fallback path
            self._index = None
            FAISSStore.backend = f"numpy-free cosine fallback ({e})"
        _log(f"vector store built: {len(docs)} chunks, backend={FAISSStore.backend}")

    @classmethod
    def from_documents(cls, docs, embeddings):
        return cls(docs, embeddings)

    def similarity_search(self, query, k=4):
        q = self.embeddings.embed_query(query)
        if self._index is not None:
            import numpy as np

            scores, idx = self._index.search(np.array([q], dtype="float32"), min(k, len(self.docs)))
            return [self.docs[i] for i in idx[0] if 0 <= i < len(self.docs)]
        scored = sorted(
            range(len(self.docs)),
            key=lambda i: sum(a * b for a, b in zip(q, self._vectors[i])),
            reverse=True,
        )
        return [self.docs[i] for i in scored[:k]]

    def as_retriever(self, **kw):
        return _Retriever(self, k=kw.get("k", 4))


# ------------------------------------------------------------ other stubs
def _bert_pipeline(task=None, model=None, **kw):
    _log(f"transformers pipeline handled by compatibility layer ({task}/{model})")

    def _classifier(text):
        return [[{"label": "LABEL_0", "score": 1.0}]]

    return _classifier


class GoogleSearchStub:
    """serpapi.GoogleSearch: real call if SERPAPI_KEY set, else no results."""

    def __init__(self, params):
        self.params = params

    def get_dict(self):
        key = os.environ.get("SERPAPI_KEY")
        if not key:
            _log("serpapi inactive: no SERPAPI_KEY, real-time search returns no data")
            return {}
        import requests

        params = dict(self.params, api_key=key)
        return requests.get("https://serpapi.com/search.json", params=params, timeout=30).json()


class PhiGroq:
    """phi.llm.groq.Groq surface for assistant.py."""

    def __init__(self, model=None, **kw):
        self.model = translate_model(model) if model else None


class PhiAssistant:
    """phi.assistant.Assistant surface: stores config, run() routes to LLM."""

    def __init__(self, name=None, llm=None, description=None, instructions=None,
                 add_to_system_prompt=None, **kw):
        self.name = name
        self.llm = llm
        self.description = description or ""
        self.instructions = instructions or []
        self.add_to_system_prompt = add_to_system_prompt or ""
        self.kwargs = kw

    def run(self, message, stream=False, **kw):
        system = "\n".join([self.description, *self.instructions, self.add_to_system_prompt])
        text = llm_chat(
            [{"role": "system", "content": system}, {"role": "user", "content": str(message)}],
            model=getattr(self.llm, "model", None),
        )
        return _Message(text)

    def print_response(self, message, **kw):
        print(self.run(message, **kw).content)


# ------------------------------------------------------------ safety shim
def _install_safety_patches():
    real_pickle_load = pickle.load

    def _blocked_load(*a, **kw):
        raise RuntimeError(
            "compatibility adapter: pickle.load blocked — stale transcript "
            "caches are never unpickled; fresh transcript fetch is used instead"
        )

    pickle.load = _blocked_load
    pickle.loads = _blocked_load

    real_exists = os.path.exists

    def _masked_exists(path):
        if isinstance(path, (str, os.PathLike)) and re.fullmatch(
            r"transcript_cache_.+\.pkl", os.path.basename(str(path))
        ):
            return False  # force fresh fetch; never hit a cache file
        return real_exists(path)

    os.path.exists = _masked_exists

    real_popen = subprocess.Popen

    def _translated_popen(args, *a, **kw):
        if isinstance(args, (list, tuple)) and args and str(args[0]).lower().endswith("python.exe"):
            _log(f"interpreter path translated: {args[0]} -> {sys.executable}")
            args = [sys.executable, *list(args[1:])]
        return real_popen(args, *a, **kw)

    subprocess.Popen = _translated_popen
    _log("safety patches on: pickle.load blocked, transcript cache masked, python.exe translated")


def _module(name, **attrs):
    mod = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    sys.modules[name] = mod
    return mod


def install():
    """Inject compatibility modules before original main.py/assistant.py run."""
    _module("groq", Groq=GroqClient)
    _module("langchain_groq", ChatGroq=ChatGroqLLM)
    _module("langchain")
    _module("langchain.text_splitter", RecursiveCharacterTextSplitter=RecursiveCharacterTextSplitter)
    _module("langchain.chains", create_retrieval_chain=create_retrieval_chain)
    _module("langchain.chains.combine_documents",
            create_stuff_documents_chain=create_stuff_documents_chain)
    _module("langchain_core")
    _module("langchain_core.prompts", ChatPromptTemplate=ChatPromptTemplate)
    _module("langchain_community")
    _module("langchain_community.vectorstores", FAISS=FAISSStore)
    _module("langchain_community.document_loaders", PyPDFLoader=PyPDFLoader, TextLoader=TextLoader)
    _module("langchain_google_genai", GoogleGenerativeAIEmbeddings=LocalHashEmbeddings)
    _module("transformers", pipeline=_bert_pipeline)
    _module("serpapi", GoogleSearch=GoogleSearchStub)
    _module("phi")
    _module("phi.llm")
    _module("phi.llm.groq", Groq=PhiGroq)
    _module("phi.assistant", Assistant=PhiAssistant)
    _install_safety_patches()
    _log("compatibility modules injected; main source untouched")
    return ADAPTER_LOG
