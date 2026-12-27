#!/usr/bin/env python3
"""
Search YouTube for kid-friendly animated English & Hindi story videos using yt-dlp
and output a bilingual JSON array to videos.json for the LittleTales app.
"""

import json
import math
import os
import re
import ssl
import time
import certifi
import yt_dlp
try:
    from deep_translator import GoogleTranslator, MyMemoryTranslator
    google_to_en = GoogleTranslator(source="auto", target="en")
    google_to_hi = GoogleTranslator(source="auto", target="hi")
    mymemory_to_en = MyMemoryTranslator(source="hi-IN", target="en-GB")
    mymemory_to_hi = MyMemoryTranslator(source="en-GB", target="hi-IN")
except ImportError:
    google_to_en = google_to_hi = mymemory_to_en = mymemory_to_hi = None

os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
try:
    ssl._create_default_https_context = lambda: ssl.create_default_context(cafile=certifi.where())
except Exception:
    pass

OUTPUT_FILE = os.getenv("OUTPUT_FILE", "videos.json")
PER_QUERY_LIMIT = int(os.getenv("PER_QUERY_LIMIT", "20"))
MIN_DURATION_SEC = 90      # skip < 1.5 min Shorts
MAX_DURATION_SEC = 1800    # skip > 30 min long compilations

SEARCH_QUERIES = [
    {"query": "animated moral stories for kids in english", "lang": "en", "category": "Moral Stories"},
    {"query": "animated bedtime stories for kids in english", "lang": "en", "category": "Bedtime Tales"},
    {"query": "panchatantra animated stories in english", "lang": "en", "category": "Panchatantra"},
    {"query": "akbar birbal animated stories in english", "lang": "en", "category": "Akbar & Birbal"},
    {"query": "aesop fables animated stories for kids english", "lang": "en", "category": "Moral Stories"},
    {"query": "fairy tales animated stories for kids english", "lang": "en", "category": "Fairy Tales"},
    {"query": "tenali raman animated stories in english", "lang": "en", "category": "Tenali Rama"},
    {"query": "hindi kahaniya animated moral stories for kids", "lang": "hi", "category": "Moral Stories"},
    {"query": "panchatantra stories in hindi animated", "lang": "hi", "category": "Panchatantra"},
    {"query": "bedtime stories in hindi for kids animated", "lang": "hi", "category": "Bedtime Tales"},
    {"query": "akbar birbal animated stories in hindi", "lang": "hi", "category": "Akbar & Birbal"},
    {"query": "jadui kahaniya hindi animated stories for kids", "lang": "hi", "category": "Fairy Tales"},
]

BLOCKED_KEYWORDS = {
    "horror", "scary", "ghost", "haunted", "bhoot", "chudail", "murder", "kill",
    "blood", "crime", "prank", "roast", "18+", "adult", "movie explanation",
}

def has_devanagari(text: str) -> bool:
    return bool(re.search(r"[\u0900-\u097F]", text))


def clean_title(title: str) -> str:
    cleaned = re.sub(r"#\S+", "", title)
    cleaned = re.sub(r"\[[^\]]*\]", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" |-\t\n")
    return cleaned


def safe_translate(text: str, target: str) -> str:
    if not text:
        return ""
    if google_to_en is not None:
        try:
            translator = google_to_en if target == "en" else google_to_hi
            res = translator.translate(text)
            if res and res.strip():
                return res.strip()
        except Exception:
            pass
    if mymemory_to_en is not None:
        try:
            fallback = mymemory_to_en if target == "en" else mymemory_to_hi
            res = fallback.translate(text)
            if res and res.strip():
                return res.strip()
        except Exception:
            pass
    return text


def build_bilingual_titles(raw_title: str, default_lang: str):
    title = clean_title(raw_title)
    if has_devanagari(title):
        title_hi = title
        title_en = safe_translate(title, "en")
    else:
        title_en = title
        title_hi = safe_translate(title, "hi")
    return title_en, title_hi


def is_kid_safe(title: str) -> bool:
    lower = title.lower()
    return not any(bad in lower for bad in BLOCKED_KEYWORDS)


def fetch_videos():
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "skip_download": True,
        "ignoreerrors": True,
    }

    seen_ids = set()
    results = []

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        for cfg in SEARCH_QUERIES:
            search_term = f"ytsearch{PER_QUERY_LIMIT}:{cfg['query']}"
            print(f"Searching: {cfg['query']} ({cfg['lang']})")
            try:
                info = ydl.extract_info(search_term, download=False)
            except Exception as e:
                print(f"  Skipped query due to error: {e}")
                continue

            entries = (info or {}).get("entries") or []
            for entry in entries:
                if not entry:
                    continue
                vid = entry.get("id")
                raw_title = entry.get("title") or ""
                duration = entry.get("duration") or 0
                if not vid or vid in seen_ids:
                    continue
                if not raw_title or not is_kid_safe(raw_title):
                    continue
                if duration and (duration < MIN_DURATION_SEC or duration > MAX_DURATION_SEC):
                    continue

                seen_ids.add(vid)
                title_en, title_hi = build_bilingual_titles(raw_title, cfg["lang"])
                dur_min = max(1, int(math.ceil((duration or 180) / 60)))
                channel = entry.get("channel") or entry.get("uploader") or "LittleTales Curated"

                results.append({
                    "id": vid,
                    "titleEn": title_en,
                    "titleHi": title_hi,
                    "language": cfg["lang"],
                    "category": cfg["category"],
                    "durationMinutes": dur_min,
                    "channel": channel,
                    "thumbnailUrl": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                    "youtubeUrl": f"https://www.youtube.com/watch?v={vid}",
                })
                time.sleep(0.1)

    payload = {
        "updatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "count": len(results),
        "videos": results,
    }
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"Wrote {len(results)} curated animated story videos to {OUTPUT_FILE}")


if __name__ == "__main__":
    fetch_videos()
