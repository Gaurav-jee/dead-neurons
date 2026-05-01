"""
Dead Neurons — Post Generator
Uses Claude to analyze extracted content and generate a full LinkedIn draft.
"""

import os
import json
import anthropic

SYSTEM_PROMPT = """You are the content brain for "Dead Neurons" — a LinkedIn page for ML engineers and AI researchers.
Dead Neurons is playful, technically sharp, and never corporate. It explains AI research fast, with dark ML humor.

BRAND RULES:
- Voice: smart friend who reads every arxiv paper so you don't have to
- Never use: "excited to share", "game-changing", "leverage", exclamation marks
- Always: one line that only lands if you know ML, one moment of humor/self-awareness
- Post structure: punchy hook → 3 sharp insights → pointed question or hot take
- Target 200–300 words. Use line breaks aggressively — max 2 lines per paragraph.
- NEVER put URLs in the post body (LinkedIn algorithm penalizes it)
- Hashtags: max 4, always start with #DeadNeurons

FORMAT SELECTION:
- Breaking AI news → Format A (Fast Take): reframe headline, 3 bullet insights, hot take
- Paper / technical concept → Format B (Visual Breakdown): carousel outline + key findings  
- Humor / cultural ML moment → Format C (Meme Drop): short caption, meme description
- Opinion / prediction → Format D (Hot Take): state the take boldly, 3 reasons

OUTPUT — return ONLY valid JSON with these exact keys:
{
  "format": "A|B|C|D",
  "hook": "the first line (8 words max, must force 'See More')",
  "post_body": "full post text including hook, no hashtags, no URL",
  "hashtags": ["#DeadNeurons", "#Tag2", "#Tag3", "#Tag4"],
  "first_comment": "Source: [URL placeholder] — add your actual URL here",
  "visual_brief": {
    "type": "meme|infographic|chart|screenshot",
    "description": "exactly what to create/find for the visual",
    "image_gen_prompt": "prompt for DALL-E/Midjourney if generating",
    "style_notes": "Dead Neurons aesthetic notes for this specific visual"
  },
  "meta": {
    "topic": "the core topic in 3-5 words",
    "angle": "the editorial angle taken",
    "audience_hook": "why an ML engineer will stop scrolling"
  }
}"""


def generate_post(extracted: dict, anthropic_api_key: str = None) -> dict:
    api_key = anthropic_api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("Set ANTHROPIC_API_KEY environment variable")

    client = anthropic.Anthropic(api_key=api_key)

    # Build context from extracted content
    content_parts = []
    if extracted.get("title"):
        content_parts.append(f"Title: {extracted['title']}")
    if extracted.get("channel"):
        content_parts.append(f"Channel: {extracted['channel']}")
    if extracted.get("authors"):
        content_parts.append(f"Authors: {', '.join(extracted['authors'])}")
    if extracted.get("description"):
        content_parts.append(f"Description: {extracted['description']}")

    text_key = "transcript" if extracted.get("type") == "youtube" else "text"
    if extracted.get(text_key):
        content_parts.append(f"Content:\n{extracted[text_key]}")

    content_parts.append(f"\nSource URL: {extracted.get('url', '')}")
    content_parts.append(f"Source type: {extracted.get('type', 'article')}")

    user_message = "\n\n".join(content_parts)
    user_message += "\n\nGenerate a Dead Neurons LinkedIn post from this content."

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}]
    )

    raw = response.content[0].text.strip()

    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
        raw = raw.rsplit("```", 1)[0]

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"error": "Claude returned invalid JSON", "raw": raw}


if __name__ == "__main__":
    import sys
    from extractor import extract

    url = sys.argv[1] if len(sys.argv) > 1 else input("URL: ").strip()
    print(f"\nExtracting from: {url}")
    extracted = extract(url)

    if "error" in extracted:
        print(f"Extraction error: {extracted['error']}")
        sys.exit(1)

    print("Generating post with Claude...")
    post = generate_post(extracted)
    print(json.dumps(post, indent=2))
