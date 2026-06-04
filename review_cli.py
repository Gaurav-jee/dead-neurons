"""
Dead Neurons — Draft Review CLI
Presents the generated post draft and asks for approval before publishing.
"""

import os
import sys
import json


PURPLE = "\033[38;5;135m"
TEAL   = "\033[38;5;79m"
AMBER  = "\033[38;5;214m"
GRAY   = "\033[38;5;245m"
WHITE  = "\033[97m"
BOLD   = "\033[1m"
RESET  = "\033[0m"
DIM    = "\033[2m"


def divider(char="─", width=60, color=GRAY):
    print(f"{color}{char * width}{RESET}")


def header():
    print()
    print(f"{PURPLE}{BOLD}  ∅ DEAD NEURONS — POST DRAFT REVIEW{RESET}")
    divider("═", color=PURPLE)
    print()


def show_meta(meta: dict):
    print(f"{GRAY}  Topic   {RESET}{WHITE}{meta.get('topic', '—')}{RESET}")
    print(f"{GRAY}  Angle   {RESET}{WHITE}{meta.get('angle', '—')}{RESET}")
    print(f"{GRAY}  Hook    {RESET}{TEAL}{meta.get('audience_hook', '—')}{RESET}")
    print()


def show_post(post: dict):
    format_labels = {"A": "Fast Take", "B": "Visual Breakdown", "C": "Meme Drop", "D": "Hot Take"}
    fmt = post.get("format", "A")
    label = format_labels.get(fmt, fmt)

    print(f"{AMBER}{BOLD}  Format: {label}{RESET}")
    divider()
    print()

    body = post.get("post_body", "")
    for line in body.splitlines():
        print(f"  {WHITE}{line}{RESET}")

    print()
    tags = post.get("hashtags", [])
    print(f"  {TEAL}{' '.join(tags)}{RESET}")
    print()


def show_visual_brief(vb):
    divider()
    print(f"\n{PURPLE}{BOLD}  Visual Brief{RESET}")
    
    # Handle string format (from Gemini)
    if isinstance(vb, str):
        for line in vb.splitlines():
            print(f"  {WHITE}{line}{RESET}")
    # Handle dict format (legacy/structured)
    elif isinstance(vb, dict):
        print(f"{GRAY}  Type    {RESET}{WHITE}{vb.get('type', '—')}{RESET}")
        print()
        desc = vb.get("description", "")
        for line in desc.splitlines():
            print(f"  {WHITE}{line}{RESET}")
        if vb.get("image_gen_prompt"):
            print()
            print(f"{GRAY}  Image gen prompt:{RESET}")
            prompt = vb["image_gen_prompt"]
            # Wrap at ~56 chars
            words = prompt.split()
            line_buf, lines = [], []
            for w in words:
                line_buf.append(w)
                if len(" ".join(line_buf)) > 56:
                    lines.append(" ".join(line_buf[:-1]))
                    line_buf = [w]
            lines.append(" ".join(line_buf))
            for l in lines:
                print(f"  {DIM}{l}{RESET}")
    print()


def show_first_comment(comment: str):
    divider()
    print(f"\n{PURPLE}{BOLD}  First Comment (with source link){RESET}")
    print(f"  {GRAY}{comment}{RESET}")
    print()


def review(post: dict, dry_run: bool = False) -> dict | None:
    """
    Show the draft and allow the user to approve, edit, or reject.
    Returns the post dict if approved, or None if rejected.
    In dry-run mode, returns the post dict immediately.
    """
    while True:
        header()
        show_meta(post.get("meta", {}))
        show_post(post)

        vb = post.get("visual_brief", {})
        if vb:
            show_visual_brief(vb)

        fc = post.get("first_comment", "")
        if fc:
            show_first_comment(fc)

        divider("═", color=PURPLE)
        print()

        if dry_run:
            print(f"  {DIM}[Dry run mode — not publishing]{RESET}\n")
            return post

        print(f"  {WHITE}What would you like to do?{RESET}")
        print(f"  {TEAL}[p]{RESET} Publish now")
        print(f"  {AMBER}[e]{RESET} Edit post body")
        print(f"  {GRAY}[r]{RESET} Reject / discard")
        print()

        choice = input(f"  {PURPLE}>{RESET} ").strip().lower()
        if choice in ("p", "publish"):
            return post
        elif choice in ("e", "edit"):
            post = edit_post(post)
            # Loop back to show the updated post
        elif choice in ("r", "reject"):
            return None
        else:
            print(f"  {GRAY}Enter p, e, or r{RESET}")


def edit_post(post: dict) -> dict:
    """Open the post body for inline editing."""
    print(f"\n{AMBER}  Paste your edited post below. Enter a blank line when done:{RESET}\n")
    lines = []
    try:
        while True:
            line = input()
            if line == "" and lines and lines[-1] == "":
                break
            lines.append(line)
    except EOFError:
        pass

    new_body = "\n".join(lines).strip()
    if new_body:
        post["post_body"] = new_body
        print(f"\n  {TEAL}Post updated.{RESET}\n")
    else:
        print(f"\n  {GRAY}No changes made.{RESET}\n")

    return post


if __name__ == "__main__":
    # Test with a sample post
    sample = {
        "format": "A",
        "hook": "Nobody read this paper. We did.",
        "post_body": (
            "Nobody read this paper. We did.\n\n"
            "GPT-4 fails on tasks a 10-year-old handles easily.\n\n"
            "Here's what actually happened:\n\n"
            "→ Researchers tested frontier models on physical intuition tasks\n"
            "→ Accuracy dropped to 34% — worse than random on some subtasks\n"
            "→ The catch: models ace the text description but fail the actual reasoning\n\n"
            "Hot take: benchmarks measure how well models learned the benchmark, not the skill.\n\n"
            "If you've seen this pattern in your own evals — what was the task?"
        ),
        "hashtags": ["#DeadNeurons", "#MachineLearning", "#AIResearch", "#LLM"],
        "first_comment": "Source: https://arxiv.org/abs/example — full paper in the link",
        "visual_brief": {
            "type": "meme",
            "description": "Side-by-side: model benchmark score (98%) vs model on actual task (34%). Classic 'expectation vs reality' format.",
            "image_gen_prompt": "Two panel meme. Left: confident robot with trophy labelled 'benchmark: 98%'. Right: same robot confused, labelled 'actual task: 34%'. Flat minimal illustration, dark background, white text.",
            "style_notes": "Dark background, monospace font, Dead Neurons purple accent"
        },
        "meta": {
            "topic": "LLM physical reasoning failure",
            "angle": "The gap between benchmark performance and real-world reasoning",
            "audience_hook": "Every ML engineer who has shipped a model that aced evals then failed in prod"
        }
    }
    result = review(sample, dry_run="--dry" in sys.argv)
    print(f"\n  Action: {result}\n")
