"""System prompt, corpus cache and the streamed Anthropic call."""
import json
import re
import sys
import threading
import time
from pathlib import Path

import anthropic
import httpx

from limits import utc_today
from tools import TOOLS, RepoCache, run_tool

HERE = Path(__file__).resolve().parent
SYSTEM_PROMPT = (HERE / "system_prompt.md").read_text(encoding="utf-8").strip()
BOOT_CORPUS = HERE / "corpus.md"
CORPUS_URL = "https://raw.githubusercontent.com/Sumanthreddy-DE/Sumanthreddy-DE.github.io/main/corpus.md"
MAX_TOKENS = 600
MAX_TOOL_ROUNDS = 2


def fetch_text(url):
    response = httpx.get(url, timeout=10.0)
    response.raise_for_status()
    return response.text


def spawn_thread(fn):
    threading.Thread(target=fn, daemon=True).start()


class CorpusCache:
    """The corpus string, re-fetched in the background once the TTL has passed.

    A failed or empty fetch keeps the previous copy; the boot copy shipped with the
    server covers a GitHub outage at start.
    """

    def __init__(self, url=CORPUS_URL, boot_path=BOOT_CORPUS, ttl=3600.0,
                 fetch=fetch_text, clock=time.monotonic, spawn=spawn_thread):
        self.url, self.ttl, self.fetch, self.clock, self.spawn = url, ttl, fetch, clock, spawn
        self._text = Path(boot_path).read_text(encoding="utf-8")
        self._checked = None
        self._refreshing = False
        self._lock = threading.Lock()

    def refresh(self):
        try:
            text = self.fetch(self.url)
            if text.strip():
                self._text = text
        except Exception as exc:  # any fetch failure keeps the old copy
            print(f"corpus refresh failed: {type(exc).__name__}", file=sys.stderr)
        finally:
            self._checked = self.clock()
            self._refreshing = False

    def get(self):
        if self._checked is None or self.clock() - self._checked >= self.ttl:
            with self._lock:
                if not self._refreshing:
                    self._refreshing = True
                    self.spawn(self.refresh)
        return self._text


RANGE = re.compile(r"\b(\d{2})/(\d{4})\s*[–-]\s*(?:(\d{2})/(\d{4})|(heute))")
SINCE = re.compile(r"\bseit (\d{2})/(\d{4})")
# A single month on a case-study "Kontext:" line is a period too ("Eigenes Projekt · 11/2026").
# Single months elsewhere ("Master 08/2026", "(09/2024, Projekt)", a talk date) are events.
SINGLE = re.compile(
    r"^(Kontext:[^\n]*?)(?<![\d/])(?<![–-])(?<![–-]\s)(?<!seit\s)(\d{2})/(\d{4})(?![\d/])(?!\s*[–-])",
    re.MULTILINE,
)


def annotate_periods(corpus, today):
    """Mark every MM/YYYY period as finished or running, computed here, not by the model.

    The live eval of 2026-11-24 showed the model still calls a period that ended in
    08/2026 current even with today's date in the prompt. A period ending this month
    counts as running. The text changes only when a period crosses today, so the
    cached prefix stays warm.
    """
    now = (today.year, today.month)

    def mark(match):
        running = match.group(5) is not None or (int(match.group(4)), int(match.group(3))) >= now
        return f"{match.group(0)} · {'laufend' if running else 'abgeschlossen'}"

    def mark_single(match):
        running = (int(match.group(3)), int(match.group(2))) >= now
        return f"{match.group(0)} · {'laufend' if running else 'abgeschlossen'}"

    corpus = RANGE.sub(mark, corpus)
    corpus = SINCE.sub(lambda m: f"{m.group(0)} · laufend", corpus)
    return SINGLE.sub(mark_single, corpus)


def build_system(corpus, today=None):
    """Cached prompt + annotated corpus, then today's date in its own uncached block.

    The date goes after the cache breakpoint so a new day never invalidates the
    cached prefix.
    """
    today = today or utc_today()
    corpus = annotate_periods(corpus, today)
    return [
        {
            "type": "text",
            "text": f"{SYSTEM_PROMPT}\n\n<quellen>\n{corpus}\n</quellen>",
            "cache_control": {"type": "ephemeral"},
        },
        {"type": "text", "text": f"<heute>{today:%d.%m.%Y} ({today:%m/%Y})</heute>"},
    ]


THINKING_MAX_TOKENS = 2000


def model_options(model):
    # Haiku 4.5 does not think by default and rejects `effort`, so it gets nothing extra.
    # Sonnet 5 and Haiku 5.5 think adaptively by default; thinking stays on (Sumanth,
    # 2026-11-24) at low effort, and because it counts toward max_tokens they get more room.
    options = {"max_tokens": MAX_TOKENS}
    if model.startswith(("claude-sonnet-5", "claude-haiku-5-5")):
        options.update(output_config={"effort": "low"}, max_tokens=THINKING_MAX_TOKENS)
    return options


def _fallback(reason, exc=None):
    if exc is not None:
        print(f"anthropic call failed: {type(exc).__name__}", file=sys.stderr)
    return {"type": "fallback", "reason": reason}


def _call(client, model, system, messages, tools, tool_choice):
    """One streamed API call. Yield its deltas and return the final message.

    The generator's return value carries the message out of the `with` block, so the
    caller still sees every delta before it decides what to do next.
    """
    kwargs = dict(model=model, system=system, messages=messages, **model_options(model))
    if tools:
        kwargs["tools"] = tools
    if tool_choice is not None:
        kwargs["tool_choice"] = tool_choice
    with client.messages.stream(**kwargs) as stream:
        for text in stream.text_stream:
            yield {"type": "delta", "text": text}
        return stream.get_final_message()


def _content_blocks(message):
    return [block.model_dump(exclude_none=True) if hasattr(block, "model_dump") else block
            for block in (message.content or [])]


def stream_answer(client, model, system, messages, cache=None):
    """Yield protocol events: zero or more delta|tool, then exactly one done or fallback."""
    cache = cache or RepoCache()
    messages = list(messages)
    rounds = 0
    tool_count = 0
    cache_read = 0
    while True:
        limited = rounds >= MAX_TOOL_ROUNDS
        call = _call(client, model, system, messages, TOOLS,
                     {"type": "none"} if limited else None)
        streamed = False
        try:
            # Explicit loop so `streamed` is set only once a value arrives;
            # the StopIteration carries the final message.
            while True:
                event = next(call)
                streamed = True
                yield event
        except StopIteration as stop:
            final = stop.value
        except anthropic.RateLimitError as exc:
            yield _fallback("upstream_busy", exc)
            return
        except anthropic.APIStatusError as exc:
            yield _fallback("error", exc)
            return
        except anthropic.APIConnectionError as exc:
            yield _fallback("error", exc)
            return
        except Exception as exc:  # anything else mid-stream still ends in a fallback event
            yield _fallback("error", exc)
            return
        finally:
            call.close()

        if final.stop_reason == "end_turn":
            cache_read += final.usage.cache_read_input_tokens or 0
            yield {"type": "done", "model": model, "cache_read": cache_read,
                   "tools": tool_count}
            return
        if final.stop_reason == "max_tokens":
            yield _fallback("truncated")
            return
        if final.stop_reason != "tool_use" or limited:
            yield _fallback("truncated")
            return

        cache_read += final.usage.cache_read_input_tokens or 0
        rounds += 1
        content = _content_blocks(final)
        messages.append({"role": "assistant", "content": content})
        results = []
        for block in content:
            if block.get("type") != "tool_use":
                continue
            tool_count += 1
            result, event = run_tool(block.get("name"), block.get("input"), cache)
            if event is not None:
                yield event
            results.append({"type": "tool_result", "tool_use_id": block["id"],
                            "content": json.dumps(result, ensure_ascii=False)})
        messages.append({"role": "user", "content": results})
        if streamed:
            # Text before a tool call and text after it are two paragraphs; without this
            # the visitor reads "...nach.SimReady wurde...".
            yield {"type": "delta", "text": "\n\n"}
