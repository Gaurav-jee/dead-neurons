"""
Dead Neurons — AI Post Generator
Uses Anthropic Claude or Google Gemini to generate LinkedIn post drafts.
"""

import os
import json
import anthropic
from google import genai # Updated import
from google.genai import types # New import for types
import re

# Define the system prompt for both LLMs for consistency
SYSTEM_PROMPT = "You are a senior AI/ML content strategist for 'Dead Neurons', a LinkedIn page that shares insights and news for ML engineers and AI researchers."

# --- Helper function to prepare content for LLM ---
def _prepare_content_for_llm(extracted_content: dict) -> tuple[str, str]:
    """Prepares content text and type string for LLM prompt."""
    content_type = extracted_content.get("type", "unknown")
    content_text = ""
    if content_type == "youtube":
        content_text = (
            f"Title: {extracted_content.get('title', '')}\n"
            f"Channel: {extracted_content.get('channel', '')}\n"
            f"Description: {extracted_content.get('description', '')}\n"
            f"Transcript: {extracted_content.get('transcript', '')}"
        )
    elif content_type == "article":
        content_text = (
            f"Title: {extracted_content.get('title', '')}\n"
            f"Authors: {', '.join(extracted_content.get('authors', []))}\n"
            f"Text: {extracted_content.get('text', '')}"
        )
    elif content_type == "twitter":
        content_text = f"Tweet: {extracted_content.get('text', '')}"
    else:
        content_text = json.dumps(extracted_content) # Fallback for other types
    return content_type, content_text

# --- Anthropic Generation Function ---
def _generate_post_anthropic(extracted_content: dict, url: str) -> dict:
    """Generates a LinkedIn post draft using Anthropic Claude."""
    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    if not client.api_key:
        raise ValueError("Set ANTHROPIC_API_KEY environment variable")

    content_type, content_text = _prepare_content_for_llm(extracted_content)

    prompt = f"""{SYSTEM_PROMPT} Your goal is to generate engaging LinkedIn posts from provided content.

Here's the content extracted from a {content_type} at {url}:
<content>
{content_text}
</content>

Based on this content, generate a LinkedIn post draft. The post should be insightful, concise, and encourage discussion among ML engineers and AI researchers.

Your output MUST be a JSON object with the following keys:
- `post_body`: The main text of the LinkedIn post (max 1300 characters).
- `hashtags`: A list of 3-5 relevant hashtags (e.g., #MachineLearning, #AIResearch, #DeepLearning, #TechNews).
- `visual_brief`: A brief description (1-2 sentences) of an ideal visual (image or short video) to accompany the post.
- `first_comment`: A short, engaging first comment for the post, which MUST include the original source URL.

Example output format:
```json
{{
  "post_body": "This is an insightful post about...",
  "hashtags": ["#AI", "#ML"],
  "visual_brief": "An abstract image representing data flow.",
  "first_comment": "Dive deeper into the source: {url}"
}}
```
Ensure the `post_body` is compelling and the `first_comment` always includes the full source URL.
"""

    response = client.messages.create(
        model="claude-3-opus-20240229", # You can change this to other Claude models
        max_tokens=2000,
        temperature=0.7,
        system=SYSTEM_PROMPT, # Using the defined SYSTEM_PROMPT
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    try:
        # Claude often wraps JSON in ```json ... ```
        json_match = re.search(r"```json\n(.*?)```", response.content[0].text, re.DOTALL)
        if json_match:
            draft = json.loads(json_match.group(1))
        else:
            # Fallback if not wrapped, try to parse directly
            draft = json.loads(response.content[0].text)
        return draft
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON from Anthropic response: {e}")
        print(f"Raw response: {response.content[0].text}")
        raise

# --- Gemini Generation Function ---
def _generate_post_gemini(extracted_content: dict, url: str) -> dict:
    """Generates a LinkedIn post draft using Google Gemini."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        # Return an error dictionary to be handled by the dispatcher
        return {"error": "Set GEMINI_API_KEY environment variable"}

    # 1. Initialize the client using the new pattern
    client = genai.Client(api_key=api_key)

    content_type, content_text = _prepare_content_for_llm(extracted_content)

    # Construct the user message using the prepared content
    user_message = f"""Here's the content extracted from a {content_type} at {url}:
<content>
{content_text}
</content>

Based on this content, generate a LinkedIn post draft. The post should be insightful, concise, and encourage discussion among ML engineers and AI researchers.

Your output MUST be a JSON object with the following keys:
- `post_body`: The main text of the LinkedIn post (max 1300 characters).
- `hashtags`: A list of 3-5 relevant hashtags (e.g., #MachineLearning, #AIResearch, #DeepLearning, #TechNews).
- `visual_brief`: A brief description (1-2 sentences) of an ideal visual (image or short video) to accompany the post.
- `first_comment`: A short, engaging first comment for the post, which MUST include the original source URL.

Example output format:
```json
{{
  "post_body": "This is an insightful post about...",
  "hashtags": ["#AI", "#ML"],
  "visual_brief": "An abstract image representing data flow.",
  "first_comment": "Dive deeper into the source: {url}"
}}
```
Ensure the `post_body` is compelling and the `first_comment` always includes the full source URL.
"""

    # 3. Call the API using the new structured JSON config
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash', # Using the suggested model
            contents=user_message,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT, # Using the defined SYSTEM_PROMPT
                response_mime_type="application/json", # Forces valid JSON output
                temperature=0.7,
            ),
        )
        
        raw = response.text.strip()
        return json.loads(raw)
        
    except json.JSONDecodeError:
        return {"error": "Gemini returned invalid JSON", "raw": raw}
    except Exception as e:
        return {"error": f"API Error: {str(e)}"}

# --- Main generate_post function (dispatcher) ---
def generate_post(extracted_content: dict, url: str, model_provider: str = "anthropic") -> dict:
    """
    Generates a LinkedIn post draft using the specified LLM provider.

    Args:
        extracted_content: Dictionary containing extracted content from the source.
        url: The original URL of the content.
        model_provider: The LLM provider to use ('anthropic' or 'gemini').

    Returns:
        A dictionary containing the generated post_body, hashtags, visual_brief, and first_comment,
        or an error dictionary if generation fails.
    """
    if model_provider.lower() == "anthropic":
        return _generate_post_anthropic(extracted_content, url)
    elif model_provider.lower() == "gemini":
        # Call the new Gemini function
        result = _generate_post_gemini(extracted_content, url)
        if "error" in result:
            # Re-raise as ValueError to be caught by pipeline.py's try-except
            raise ValueError(result["error"])
        return result
    else:
        raise ValueError(f"Unsupported LLM model provider: {model_provider}. Choose 'anthropic' or 'gemini'.")
