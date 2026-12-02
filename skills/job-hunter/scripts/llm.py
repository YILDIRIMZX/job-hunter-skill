"""Small LLM clients for pipeline.py: local Ollama and the EVREN API (OpenAI-compatible).

- Ollama: http://localhost:11434. If the server is down, `ensure_ollama()` tries `ollama serve` once,
  then stops with a clear message.
- EVREN: key and base URL come from ~/.evren/.env (EVREN_API_KEY, EVREN_BASE_URL). The key is never
  printed or logged. 429 -> exponential backoff, 503/5xx -> retry. The caller limits concurrency
  (at most 2 parallel requests per model).
"""

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

OLLAMA_URL = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
if not OLLAMA_URL.startswith("http"):
    OLLAMA_URL = "http://" + OLLAMA_URL
EVREN_ENV = Path.home() / ".evren" / ".env"


def _post(url, payload, headers=None, timeout=600):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def parse_json(text):
    """First JSON object/array in a model answer (models sometimes wrap it in ``` or prose)."""
    if not text:
        return None
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    for opener, closer in (("{", "}"), ("[", "]")):
        a, b = text.find(opener), text.rfind(closer)
        if a != -1 and b > a:
            try:
                return json.loads(text[a:b + 1])
            except json.JSONDecodeError:
                continue
    return None


# ---------- Ollama ----------

def ollama_up():
    try:
        with urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=3) as r:
            return [m["name"] for m in json.loads(r.read()).get("models", [])]
    except (urllib.error.URLError, OSError, ValueError):
        return None


def ensure_ollama(model):
    models = ollama_up()
    if models is None:
        exe = shutil.which("ollama") or str(Path.home() / "AppData/Local/Programs/Ollama/ollama.exe")
        if not Path(exe).exists() and not shutil.which("ollama"):
            sys.exit("[hata] Ollama çalışmıyor ve kurulu bulunamadı. https://ollama.com adresinden kurup `ollama serve` çalıştırın.")
        print("[info] Ollama kapalı, `ollama serve` başlatılıyor...", file=sys.stderr)
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
        subprocess.Popen([exe, "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
        for _ in range(30):
            time.sleep(1)
            models = ollama_up()
            if models is not None:
                break
        else:
            sys.exit("[hata] Ollama başlatılamadı. Elle `ollama serve` çalıştırıp tekrar deneyin.")
    if not any(m == model or m.split(":")[0] == model for m in models):
        sys.exit(f"[hata] Ollama modeli yok: {model}. Kurulu: {', '.join(models) or '-'}. `ollama pull {model}` ile indirin.")


def ollama_json(prompt, model, system=None, timeout=300):
    """One local chat call that must return JSON. Returns dict/list or None."""
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    try:
        d = _post(OLLAMA_URL + "/api/chat", {"model": model, "messages": msgs, "stream": False, "format": "json",
                                             "options": {"temperature": 0.1, "num_ctx": 8192}}, timeout=timeout)
    except (urllib.error.URLError, OSError, ValueError) as e:
        print(f"[warn] Ollama: {e}", file=sys.stderr)
        return None
    return parse_json((d.get("message") or {}).get("content", ""))


# ---------- EVREN ----------

def _evren_conf():
    conf = {}
    if EVREN_ENV.exists():
        for line in EVREN_ENV.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                conf[k.strip()] = v.strip().strip('"').strip("'")
    key = os.environ.get("EVREN_API_KEY") or conf.get("EVREN_API_KEY")
    base = (os.environ.get("EVREN_BASE_URL") or conf.get("EVREN_BASE_URL") or "https://evren-llmapi.ssyz.org.tr/v1").rstrip("/")
    if not key:
        sys.exit(f"[hata] EVREN anahtarı yok: {EVREN_ENV} içine EVREN_API_KEY=... yazın.")
    return key, base


def evren_json(prompt, model, system=None, max_tokens=16000, tries=6):
    """One EVREN chat call that must return JSON. Reasoning models spend tokens before answering, so
    max_tokens stays high. Returns dict/list or None. Error messages never include the key."""
    key, base = _evren_conf()
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    payload = {"model": model, "messages": msgs, "max_tokens": max_tokens, "temperature": 0.2}
    wait = 10
    for attempt in range(1, tries + 1):
        try:
            d = _post(base + "/chat/completions", payload, headers={"Authorization": f"Bearer {key}"}, timeout=900)
            choice = (d.get("choices") or [{}])[0]
            content = (choice.get("message") or {}).get("content")
            out = parse_json(content)
            if out is not None:
                return out
            print(f"[warn] EVREN: JSON yok (finish_reason={choice.get('finish_reason')}), deneme {attempt}/{tries}", file=sys.stderr)
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                print(f"[warn] EVREN HTTP {e.code}, {wait} sn sonra tekrar ({attempt}/{tries})", file=sys.stderr)
            else:
                print(f"[warn] EVREN HTTP {e.code}: istek reddedildi", file=sys.stderr)
                return None
        except (urllib.error.URLError, OSError, ValueError) as e:
            print(f"[warn] EVREN bağlantı hatası: {type(e).__name__}, deneme {attempt}/{tries}", file=sys.stderr)
        time.sleep(wait)
        wait = min(wait * 2, 300)
    return None


def peak_price_warning():
    """EVREN costs 2x on weekdays 09:00-18:00 Europe/Istanbul (UTC+3, no DST)."""
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=3)))
    if now.weekday() < 5 and 9 <= now.hour < 18:
        return (f"[uyarı] Şu an {now:%a %H:%M} (İstanbul): EVREN hafta içi 09–18 arası 2× ücretli. "
                "Ertelemek için şimdi durdurun (Ctrl+C) ve 18:00 sonrası tekrar çalıştırın; checkpoint kaldığı yerden devam eder.")
    return None
