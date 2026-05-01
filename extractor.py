"""
Dead Neurons — Content Extractor
Pulls raw text/transcript from any supported source URL.
"""

import re
import sys
import json
import subprocess
import urllib.request
import urllib.parse
from pathlib import Path


def detect_source_type(url: str) -> str:
    u = url.lower()
    if any(x in u for x in ["youtube.com", "youtu.be", "youtube shorts"]):
        return "youtube"
    if "instagram.com" in u or "reels" in u:
        return "instagram"
    if "twitter.com" in u or "x.com" in u:
        return "twitter"
    if "linkedin.com" in u:
        return "linkedin"
    return "article"


def extract_youtube(url: str) -> dict:
    """Use yt-dlp to get metadata + transcript."""
    try:
        result = subprocess.run(
            ["yt-dlp", "--dump-json", "--no-playlist", url],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            return {"error": f"yt-dlp failed: {result.stderr[:200]}"}
        
        data = json.loads(result.stdout)
        transcript = data.get("description", "")
        
        # Try to get auto-subtitles if available
        sub_result = subprocess.run(
            ["yt-dlp", "--write-auto-sub", "--sub-lang", "en",
             "--skip-download", "--output", "/tmp/dn_sub", url],
            capture_output=True, text=True, timeout=60
        )
        sub_file = Path("/tmp/dn_sub.en.vtt")
        if sub_file.exists():
            raw = sub_file.read_text()
            lines = [l.strip() for l in raw.splitlines()
                     if l.strip() and not l.startswith(("WEBVTT", "NOTE", "-->"))
                     and not re.match(r"^\d+$", l.strip())]
            transcript = " ".join(dict.fromkeys(lines))
            sub_file.unlink(missing_ok=True)

        return {
            "type": "youtube",
            "title": data.get("title", ""),
            "channel": data.get("uploader", ""),
            "duration": data.get("duration", 0),
            "description": data.get("description", "")[:500],
            "transcript": transcript[:4000],
            "url": url,
        }
    except FileNotFoundError:
        return {"error": "yt-dlp not installed. Run: pip install yt-dlp"}
    except Exception as e:
        return {"error": str(e)}


def extract_article(url: str) -> dict:
    """Fetch article text via newspaper3k or basic urllib fallback."""
    try:
        from newspaper import Article
        a = Article(url)
        a.download()
        a.parse()
        return {
            "type": "article",
            "title": a.title,
            "authors": a.authors,
            "text": a.text[:4000],
            "url": url,
        }
    except ImportError:
        pass

    # Fallback: raw HTML strip
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            html = r.read().decode("utf-8", errors="ignore")
        text = re.sub(r"<[^>]+>", " ", html)
        text = re.sub(r"\s+", " ", text).strip()
        title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.I)
        title = title_match.group(1) if title_match else url
        return {
            "type": "article",
            "title": title,
            "text": text[:4000],
            "url": url,
        }
    except Exception as e:
        return {"error": str(e)}


def extract_twitter(url: str) -> dict:
    """Basic tweet text extraction (no auth required for public tweets via nitter)."""
    try:
        nitter_url = url.replace("twitter.com", "nitter.net").replace("x.com", "nitter.net")
        req = urllib.request.Request(nitter_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            html = r.read().decode("utf-8", errors="ignore")
        match = re.search(r'class="tweet-content[^"]*"[^>]*>(.*?)</div>', html, re.S)
        text = re.sub(r"<[^>]+>", "", match.group(1)).strip() if match else ""
        return {"type": "twitter", "text": text[:2000], "url": url}
    except Exception as e:
        return {"type": "twitter", "text": "", "url": url, "error": str(e)}


def extract(url: str) -> dict:
    source_type = detect_source_type(url)
    if source_type == "youtube":
        return extract_youtube(url)
    elif source_type == "twitter":
        return extract_twitter(url)
    else:
        return extract_article(url)


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else input("URL: ").strip()
    result = extract(url)
    print(json.dumps(result, indent=2))
