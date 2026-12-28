"""FusionForge AI - safe public Streamlit entry point.
Original launcher.py flow: compatibility_adapter.install(), then ORIGINAL
main.py (Homepage 3D globe, Q&A/document RAG, Chatbot real-time search
with last-50-message memory, Python Interpreter, Visualizer CSV+diagrams,
YouTube Summarizer, Contact). Public changes: secrets from Streamlit
secrets; interpreter execution blocked; SerpApi when SERPAPI_KEY set else
free web-search fallback behind same GoogleSearch interface, with
follow-up query rewriting from session memory.
"""
import html as _html
import io
import os
import re
import runpy
import subprocess
import sys
import types
from pathlib import Path
import streamlit as st
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
for _name in ("GROQ_API_KEY", "SERPAPI_KEY", "SERPAPI_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "TAVILY_API_KEY"):
    if not os.environ.get(_name):
        try:
            _v = st.secrets.get(_name)
        except Exception:
            _v = None
        if _v:
            os.environ[_name] = str(_v)
if not os.environ.get("SERPAPI_KEY") and os.environ.get("SERPAPI_API_KEY"):
    os.environ["SERPAPI_KEY"] = os.environ["SERPAPI_API_KEY"]
if not os.environ.get("SERPAPI_API_KEY") and os.environ.get("SERPAPI_KEY"):
    os.environ["SERPAPI_API_KEY"] = os.environ["SERPAPI_KEY"]
import compatibility_adapter
compatibility_adapter.install()
class _RealTimeSearch:
    def __init__(self, params=None):
        self.params = params or {}
    @staticmethod
    def _rewrite(query):
        try:
            history = list(st.session_state.get("chat_history", []))[-50:]
        except Exception:
            history = []
        users = [m.get("content", "") for m in history if isinstance(m, dict) and m.get("role") == "user"]
        previous = [u for u in users if u and u.strip() != query.strip()]
        follow = ("talking about", "i mean", " it", " that", " this", " they")
        if previous and (len(query.split()) <= 8 or any(w in query.lower() for w in follow)):
            return previous[-1] + " " + query
        return query
    def get_dict(self):
        query = self._rewrite(self.params.get("q") or self.params.get("query") or "")
        key = os.environ.get("SERPAPI_KEY") or self.params.get("api_key")
        if key:
            try:
                import requests
                r = requests.get("https://serpapi.com/search.json", params={"q": query, "api_key": key, "engine": "google", "num": 10, "hl": "en", "gl": "in"}, timeout=20)
                data = r.json()
                if data.get("organic_results"):
                    return data
            except Exception:
                pass
        return {"organic_results": self._free_search(query)}
    @staticmethod
    def _clean(text):
        return _html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()
    def _fallback_search(self, query):
        import requests
        from urllib.parse import quote_plus
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept-Language": "en-IN,en;q=0.9"}
        q = quote_plus(query); all_found = []
        sources = [
            ("https://www.bing.com/search?q=" + q + "&setlang=en-IN", r'class="b_algo".*?<h2[^>]*><a[^>]*href="([^"]+)"[^>]*>(.*?)</a>.*?<p[^>]*>(.*?)</p>'),
            ("https://news.google.com/rss/search?q=" + q + "&hl=en-IN&gl=IN&ceid=IN:en", r"<item><title>(.*?)</title><link>(.*?)</link>.*?<description>(.*?)</description>"),
            ("https://lite.duckduckgo.com/lite/?q=" + q, r"class='result-link'[^>]*href='([^']+)'[^>]*>(.*?)</a>.*?class='result-snippet'[^>]*>(.*?)</td>"),
        ]
        for url, pattern in sources:
            try:
                r = requests.get(url, headers=headers, timeout=15)
                found = []
                for a, b, c in re.findall(pattern, r.text, re.S)[:10]:
                    title, link, snippet = (a, b, c) if "news.google" in url else (b, a, c)
                    snippet = self._clean(_html.unescape(snippet))
                    if snippet:
                        found.append({"title": self._clean(title), "link": _html.unescape(link), "snippet": snippet})
                all_found.extend(found);
                    pass
            except Exception:
                continue
        return all_found
    def _free_search(self, query):
        results = []
        try:
            import requests
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            r = requests.post("https://html.duckduckgo.com/html/", data={"q": query}, headers=headers, timeout=20)
            titles = re.findall(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', r.text, re.S)
            snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', r.text, re.S)
            for i, (link, title) in enumerate(titles[:10]):
                results.append({"title": self._clean(title), "link": _html.unescape(link), "snippet": self._clean(snippets[i]) if i < len(snippets) else ""})
        except Exception:
            pass
        return (results or []) + self._fallback_search(query)
_serpapi_mod = sys.modules.get("serpapi") or types.ModuleType("serpapi")
_serpapi_mod.GoogleSearch = _RealTimeSearch
sys.modules["serpapi"] = _serpapi_mod
_DISABLED_MSG = ("Python Interpreter is disabled in the public version for security reasons: "
                 "arbitrary code cannot be executed on a public server. All other FusionForge tools remain available.")
_ALLOWED = ("ffmpeg", "ffprobe", "yt-dlp", "dot")
_real_popen = subprocess.Popen
_real_run = subprocess.run
def _is_allowed(args):
    if isinstance(args, (list, tuple)) and args:
        exe = os.path.basename(str(args[0])).lower()
        return any(exe == h or exe.startswith(h + ".") for h in _ALLOWED)
    return False
class _BlockedProcess:
    returncode = 1
    pid = -1
    def __init__(self, kwargs):
        self._text = bool(kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding"))
    def communicate(self, input=None, timeout=None):
        return ("", _DISABLED_MSG) if self._text else (b"", _DISABLED_MSG.encode())
    def poll(self):
        return 1
    def wait(self, timeout=None):
        return 1
    def kill(self):
        pass
    def terminate(self):
        pass
def _guarded_popen(args, *a, **kw):
    return _real_popen(args, *a, **kw) if _is_allowed(args) else _BlockedProcess(kw)
def _guarded_run(args, *a, **kw):
    if _is_allowed(args):
        return _real_run(args, *a, **kw)
    text = bool(kw.get("text") or kw.get("universal_newlines") or kw.get("encoding"))
    return subprocess.CompletedProcess(args, 1, stdout="" if text else b"", stderr=_DISABLED_MSG if text else _DISABLED_MSG.encode())
subprocess.Popen = _guarded_popen
subprocess.run = _guarded_run
subprocess.call = lambda args, *a, **kw: _guarded_run(args, *a, **kw).returncode
def _blocked_check(args, *a, **kw):
    raise subprocess.CalledProcessError(1, args, output="", stderr=_DISABLED_MSG)
subprocess.check_call = _blocked_check
subprocess.check_output = _blocked_check
os.system = lambda command: 1
os.popen = lambda command, *a, **kw: io.StringIO(_DISABLED_MSG)
runpy.run_path(str(ROOT / "main.py"), run_name="__main__")
st.sidebar.warning("Python Interpreter: present in the menu but disabled in this public version for security reasons - code execution cannot be made public.")
if not os.environ.get("SERPAPI_KEY"):
    st.sidebar.info("Real-time search is active via a free web-search fallback. Add SERPAPI_KEY in Streamlit Cloud > Settings > Secrets to use the original SerpApi search instead.")
if not os.environ.get("GROQ_API_KEY"):
    st.sidebar.warning("GROQ_API_KEY is not set in Streamlit secrets; AI answers may fail until it is added.")
