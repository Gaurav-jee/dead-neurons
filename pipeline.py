#!/usr/bin/env python3
"""
Dead Neurons — Content Pipeline
Usage: python pipeline.py <URL> [--dry-run]

Drops a URL. Gets a LinkedIn post draft. You approve. It publishes.
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent / "src"))
from extractor import extract
from generator import generate_post
from review_cli import review, edit_post


PURPLE = "\033[38;5;135m"
TEAL   = "\033[38;5;79m"
GRAY   = "\033[38;5;245m"
RESET  = "\033[0m"
BOLD   = "\033[1m"


def log(msg: str, color=TEAL):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"{GRAY}[{ts}]{RESET} {color}{msg}{RESET}")


def save_draft(post: dict, url: str):
    """Save draft JSON to output folder for records."""
    out_dir = Path(__file__).parent / "output"
    out_dir.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = url.split("/")[-1][:30].replace("?", "").replace("=", "")
    filename = out_dir / f"draft_{ts}_{slug}.json"
    payload = {"url": url, "generated_at": ts, "post": post}
    filename.write_text(json.dumps(payload, indent=2))
    return filename


def run(url: str, dry_run: bool = False):
    print()
    print(f"{PURPLE}{BOLD}  ∅ DEAD NEURONS PIPELINE{RESET}")
    print(f"{GRAY}  {url[:70]}{RESET}")
    print()

    # Step 1: Extract
    log("Extracting content from source...")
    extracted = extract(url)

    if "error" in extracted:
        print(f"\n  Error during extraction: {extracted['error']}")
        print(f"  Tip: For YouTube, make sure yt-dlp is installed: pip install yt-dlp")
        print(f"  For articles, install newspaper3k: pip install newspaper3k\n")
        sys.exit(1)

    source_type = extracted.get("type", "article")
    title = extracted.get("title", url[:50])
    log(f"Got {source_type}: \"{title[:55]}\"")

    # Step 2: Generate
    log("Sending to Claude for analysis and draft generation...")
    post = generate_post(extracted)

    if "error" in post:
        print(f"\n  Error during generation: {post['error']}")
        if "raw" in post:
            print(f"  Raw output:\n{post['raw'][:500]}")
        sys.exit(1)

    log(f"Draft ready — Format {post.get('format', '?')}: {post.get('meta', {}).get('topic', '')}")

    # Step 3: Save draft
    draft_file = save_draft(post, url)
    log(f"Draft saved → {draft_file.name}", color=GRAY)

    # Step 4: Review loop
    while True:
        action = review(post, dry_run=dry_run)

        if action == "publish":
            log("Publishing to Dead Neurons LinkedIn page...")
            try:
                from publisher import LinkedInPublisher
                pub = LinkedInPublisher()
                result = pub.post_with_first_comment(
                    post["post_body"],
                    post.get("hashtags", []),
                    post.get("first_comment", "")
                )
                log(f"Published! Post ID: {result.get('id', '—')}")
            except ImportError:
                log("Publisher not available in dry run", color=GRAY)
            except Exception as e:
                print(f"\n  Publish failed: {e}")
                print(f"  Your draft is saved at: {draft_file}\n")
                sys.exit(1)
            break

        elif action == "edit":
            post = edit_post(post)
            # Loop back to review

        elif action in ("reject", "dry_run"):
            log("Draft discarded. Draft JSON still saved for reference.", color=GRAY)
            print(f"  → {draft_file}\n")
            break


def main():
    parser = argparse.ArgumentParser(
        description="Dead Neurons content pipeline — URL in, LinkedIn post out."
    )
    parser.add_argument("url", nargs="?", help="Source URL to process")
    parser.add_argument("--dry-run", action="store_true",
                        help="Generate and review draft without publishing")
    args = parser.parse_args()

    url = args.url
    if not url:
        print(f"\n{PURPLE}  ∅ DEAD NEURONS PIPELINE{RESET}")
        print(f"{GRAY}  Paste a URL to transform into a LinkedIn post:{RESET}")
        url = input(f"  > ").strip()
        if not url:
            print("  No URL provided. Exiting.")
            sys.exit(0)

    run(url, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
