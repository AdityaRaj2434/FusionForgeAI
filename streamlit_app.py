"""FusionForge AI - safe public Streamlit entry point.

Original launcher.py flow: compatibility_adapter.install(), then the
ORIGINAL main.py runs as-is (Homepage 3D globe, Q&A using LLM/document
RAG, Chatbot with real-time SerpApi search, Python Interpreter,
Visualizer CSV charts + diagrams, YouTube Summarizer, Contact).
Only public changes: secrets from Streamlit secrets into env names the
original code expects (GROQ_API_KEY, SERPAPI_KEY); Python Interpreter
stays in menu but code execution is blocked publicly for security.
"""
import io
import os
import runpy
import subprocess
import sys
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

for _name in ("GROQ_API_KEY", "SERPAPI_KEY", "SERPAPI_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "TAVILY_API_KEY"):
    if not os.environ.get(_name):
        try:
            _value = st.secrets.get(_name)
        except Exception:
            _value = None
        if _value:
            os.environ[_name] = str(_value)
if not os.environ.get("SERPAPI_KEY") and os.environ.get("SERPAPI_API_KEY"):
    os.environ["SERPAPI_KEY"] = os.environ["SERPAPI_API_KEY"]
if not os.environ.get("SERPAPI_API_KEY") and os.environ.get("SERPAPI_KEY"):
    os.environ["SERPAPI_API_KEY"] = os.environ["SERPAPI_KEY"]

import compatibility_adapter
compatibility_adapter.install()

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
    st.sidebar.warning("Real-time search: SERPAPI_KEY is not set in Streamlit secrets, so the Chatbot cannot fetch live internet results yet. Add SERPAPI_KEY in Streamlit Cloud > Settings > Secrets to enable real-time answers (weather today, current events, etc.).")
if not os.environ.get("GROQ_API_KEY"):
    st.sidebar.warning("GROQ_API_KEY is not set in Streamlit secrets; AI answers may fail until it is added in Streamlit Cloud > Settings > Secrets.")
