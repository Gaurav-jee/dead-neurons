#!/usr/bin/env python3
"""
Dead Neurons — Content Pipeline
Usage: python pipeline.py <URL> [--dry-run]

Drops a URL. Gets a LinkedIn post draft. You approve. It publishes.
"""

import os
import argparse
import sys
import json
from datetime import datetime

from extractor import extract
from generator import generate_post
from review_cli import review
from publisher import LinkedInPublisher


def run(url: str, dry_run: bool = False, llm_provider: str = "anthropic"):
    """Main pipeline execution."""
    print(f"\n  ∅ DEAD NEURONS PIPELINE")
    print(f"  {url}\n")

    # 1. Extract content
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Extracting content from source...")
    extracted = extract(url)
    if extracted.get("error"):
        print(f"Error extracting content: {extracted['error']}")
        return

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Got {extracted.get('type')}: \"{extracted.get('title', extracted.get('text', ''))[:50]}\"")

    # 2. Generate post draft
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Sending to {llm_provider.capitalize()} for analysis and draft generation...")
    try:
        post = generate_post(extracted, url, model_provider=llm_provider)
    except ValueError as e:
        print(f"Error during post generation: {e}")
        return
    except Exception as e:
        print(f"An unexpected error occurred during post generation: {e}")
        return

    # 3. Review and edit
    approved_post = review(post, dry_run=dry_run)

    if not approved_post:
        print("Post rejected or empty after review. Exiting.")
        return

    # Save draft to output folder
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)
    filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{extracted.get('type')}.json"
    with open(os.path.join(output_dir, filename), "w", encoding="utf-8") as f:
        json.dump(approved_post, f, ensure_ascii=False, indent=2)
    print(f"Draft saved to {os.path.join(output_dir, filename)}")

    # 4. Publish
    if dry_run:
        LinkedInPublisher().dry_run(
            approved_post["post_body"],
            approved_post["hashtags"],
            approved_post["first_comment"]
        )
    else:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Publishing to LinkedIn...")
        try:
            publisher = LinkedInPublisher()
            result = publisher.post_with_first_comment(
                approved_post["post_body"],
                approved_post["hashtags"],
                approved_post["first_comment"]
            )
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Post published! ID: {result.get('id')}")
        except Exception as e:
            print(f"Error publishing to LinkedIn: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Dead Neurons content pipeline for LinkedIn."
    )
    parser.add_argument("url", nargs="?",
                        help="URL to extract content from (e.g., YouTube, article, Twitter)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Generate and review draft without publishing")
    parser.add_argument("--llm-provider", default="anthropic",
                        choices=["anthropic", "gemini"],
                        help="Choose the LLM provider for draft generation (default: anthropic)")

    args = parser.parse_args()

    url = args.url
    if not url:
        url = input("Enter URL: ").strip()
        if not url:
            print("No URL provided. Exiting.")
            sys.exit(1)

    run(url, dry_run=args.dry_run, llm_provider=args.llm_provider)


if __name__ == "__main__":
    main()
