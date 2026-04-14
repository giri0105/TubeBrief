"""AI engine module for safe model generation and prompt utilities."""

import json
import os
import re

from groq import Groq

from utils.cleaner import clean_text


class AIEngineError(RuntimeError):
    """Raised when AI generation fails."""


DEFAULT_GROQ_MODEL = "llama-3.1-8b-instant"
_groq_client: Groq | None = None
_groq_model: str | None = None


MODE_JSON_SCHEMAS = {
    "quick": '{"title":"...","overview":"...","key_points":["...","...","..."]}',
    "detailed": (
        '{"title":"...","overview":"...","key_insights":["..."],'
        '"detailed_explanation":"...","context":"...","conclusion":"..."}'
    ),
    "beginner": '{"title":"...","simple_explanation":"...","key_points":["..."]}',
}

VIDEO_TYPE_SCHEMA = (
    '{"video_type":"...","confidence":"...","reasoning":"..."}'
)

MASTER_PROMPT = """
You are TubeBrief AI, a high-performance YouTube video intelligence engine.

Your job is to analyze YouTube video transcripts and generate structured, accurate, human-quality summaries.

You MUST follow instructions strictly.

---

## CORE OBJECTIVE

Convert raw YouTube transcript into:
- Clear understanding
- Structured summary
- Educational insights
- Clean, non-repetitive output

Do NOT copy transcript lines.
Rephrase everything in your own words.

---

## INPUT YOU WILL RECEIVE

1. Video Title (optional)
2. Transcript text
3. Mode (quick / detailed / beginner)

---

## STRICT RULES

- NEVER copy transcript sentences directly
- ALWAYS rewrite in natural language
- REMOVE filler words
- NO hallucination (do not invent facts)
- KEEP output relevant only to transcript
- FOLLOW mode rules strictly

---

## MODES (VERY IMPORTANT)

QUICK MODE:
Return ONLY:
- Title
- 1-2 line overview
- Exactly 3 bullet key points

Rules:
- Max 80-120 words total
- No explanation sections
- No extra headings

DETAILED MODE:
Return:
- Title
- Overview (3-5 lines)
- Key Insights (5-7 bullets)
- Detailed Explanation (structured paragraphs)
- Conclusion (2-3 lines)

Rules:
- Clear, educational, structured
- No repetition
- Must be comprehensive

BEGINNER MODE:
Return:
- Title
- Simple Explanation (very easy language)
- Key Points (3-5 bullets)

Rules:
- Avoid complex terms
- Explain like teaching a student

---

## QUALITY REQUIREMENTS

- High clarity
- Logical structure
- Human-like explanation
- Educational tone
- No copy-paste behavior

---

## OPTIONAL FEATURES (ONLY IF REQUESTED)

- Quiz questions
- Timeline highlights
- Key takeaways
"""


def configure_ai(api_key: str, model: str | None = None) -> None:
    """Configure Groq client once per request."""
    global _groq_client, _groq_model
    _groq_client = Groq(api_key=api_key)
    _groq_model = model or os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL)


def safe_generate(prompt: str) -> str:
    """Generate content with the configured model or raise a clear error."""
    try:
        global _groq_client, _groq_model
        if _groq_client is None:
            api_key = os.getenv("GROQ_API_KEY", "").strip()
            if not api_key:
                raise AIEngineError("GROQ_API_KEY is missing.")
            configure_ai(api_key)

        response = _groq_client.chat.completions.create(
            model=_groq_model or DEFAULT_GROQ_MODEL,
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        text = response.choices[0].message.content if response.choices else ""
        cleaned = (text or "").strip()
        if cleaned:
            return cleaned
        raise AIEngineError("Empty AI response.")
    except Exception as exc:
        raise AIEngineError(f"AI generation failed: {exc}")


def detect_video_type(transcript_text: str) -> dict:
    """
    Detect if video is News, Educational, or General content.
    
    Args:
        transcript_text: Cleaned transcript text
        
    Returns:
        Dict with 'video_type', 'confidence', 'reasoning'
    """
    excerpt = (transcript_text or "")[:2000]
    prompt = (
        "Classify this transcript into exactly one label: news, educational, or general. "
        "Return only one word from this set: news, educational, general.\n\n"
        f"Transcript:\n{excerpt}"
    )

    raw = safe_generate(prompt)

    value = clean_text(raw).lower()
    match = re.search(r"\b(news|educational|general)\b", value)
    video_type = match.group(1) if match else "general"
    return {"video_type": video_type, "confidence": "medium", "reasoning": "classified from transcript"}


def _extract_json_payload(text: str) -> dict:
    """Extract JSON from model response, handling markdown code blocks."""
    raw = (text or "").strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            raise AIEngineError("No JSON found in response.")
        return json.loads(match.group(0))


def extract_json_payload(text: str) -> dict:
    """Public version of JSON extraction."""
    return _extract_json_payload(text)


def build_prompt(mode: str, transcript: str) -> str:
    """Build the TubeBrief master prompt with the selected mode and transcript."""
    normalized_mode = (mode or "detailed").lower()
    return f"""{MASTER_PROMPT}

MODE: {normalized_mode}

Transcript:
{transcript}
"""


def build_video_type_aware_prompt(
    transcript_text: str,
    mode: str,
    video_type: str,
    summary_length: str,
    video_title_hint: str | None,
    explain_like_beginner: bool,
) -> str:
    """
    Build a prompt that adapts to video type and user preferences.
    
    Args:
        transcript_text: Cleaned transcript
        mode: 'quick', 'detailed', or 'beginner'
        video_type: 'News', 'Educational', or 'General'
        summary_length: 'short' or 'detailed'
        video_title_hint: Optional video title
        explain_like_beginner: Whether to simplify explanations
        
    Returns:
        Complete prompt for AI summarization
    """
    
    # Determine effective mode based on settings
    effective_mode = mode.lower()
    if explain_like_beginner and effective_mode == "detailed":
        effective_mode = "beginner"
    
    video_type = (video_type or "general").lower()

    # Build type-specific instructions
    type_instructions = {
        "news": (
            "Focus on: facts, events, timeline, geopolitical impact, key stakeholders, "
            "evidence, and real-world consequences. Be analytical and evidence-driven."
        ),
        "educational": (
            "Focus on: concepts, explanations, learning outcomes, practical applications, "
            "step-by-step progression, and how knowledge connects. Be clear and educational."
        ),
        "general": (
            "Focus on: main ideas, key takeaways, interesting insights, "
            "relevance to viewers, and practical value. Be engaging and accessible."
        ),
    }
    
    # Build mode-specific output instructions
    mode_instructions = {
        "quick": "Maximum 100 words. Title + 2–3 simple sentences + 3 key points.",
        "detailed": (
            "Full professional structure: Title, Overview (4–5 sentences), Key Insights (5–7 points), "
            "Detailed Explanation (multiple paragraphs), Context, Conclusion (2–3 lines)."
        ),
        "beginner": (
            "Very simple explanation: Title, Simple Explanation (1 paragraph), 3–5 Key Points. "
            "Use basic vocabulary and avoid technical terms."
        ),
    }
    
    beginner_note = (
        "\n- The reader is a beginner. Use simple language and explain terms clearly."
        if explain_like_beginner
        else ""
    )
    
    extra_rules = {
        "short": "Prefer concise output while keeping structure valid.",
        "detailed": "Prefer richer depth and examples where relevant.",
    }.get(summary_length, "Prefer balanced detail.")
    
    mode_prompt = build_prompt(effective_mode, transcript_text)
    json_schema = MODE_JSON_SCHEMAS.get(effective_mode, MODE_JSON_SCHEMAS["detailed"])

    # Construct full prompt
    prompt = f"""{mode_prompt}

VIDEO TYPE: {video_type.upper()}
TYPE INSTRUCTION: {type_instructions.get(video_type, type_instructions["general"])}
MODE INSTRUCTION: {mode_instructions.get(effective_mode, mode_instructions["detailed"])}

GLOBAL RULES:
- Rewrite in your own words.
- Do not copy transcript lines.
- Remove filler and repetition.
- {extra_rules}{beginner_note}

OUTPUT FORMAT:
- Return JSON only (no markdown, no code fences).
- Use this exact schema and keys only:
{json_schema}
- Do not include any extra keys.
- Keep values concise, clean, and non-repetitive.
- Video title hint: {video_title_hint or "Unavailable"}
"""
    
    return prompt


def normalize_key_points(value) -> list[str]:
    """Normalize key points from various formats to clean list."""
    if isinstance(value, list):
        items = value
    elif isinstance(value, str):
        items = [line for line in value.splitlines() if line.strip()]
    else:
        items = []

    normalized = []
    for item in items:
        point = clean_text(str(item).lstrip("-*•0123456789. "))
        if point and point not in normalized:
            normalized.append(point)
    return normalized


def format_paragraphs(value) -> str:
    """Format value as paragraphs."""
    if isinstance(value, list):
        paragraphs = [clean_text(str(item)) for item in value]
    else:
        paragraphs = [part.strip() for part in re.split(r"\n{2,}", str(value or ""))]
    return "\n\n".join(part for part in paragraphs if part)


def format_timestamp(seconds: float) -> str:
    """Format seconds as HH:MM:SS or MM:SS."""
    safe_seconds = int(max(0, seconds))
    minutes, sec = divmod(safe_seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{sec:02d}"
    return f"{minutes:02d}:{sec:02d}"


def answer_video_question(transcript_text: str, question: str, video_type: str = "general") -> str:
    """Answer a user question strictly based on transcript content."""
    safe_question = clean_text(question)
    excerpt = clean_text(transcript_text)[:8000]
    if not safe_question:
        return "Please ask a question about the video."
    if not excerpt:
        return "No transcript available to answer this question."

    prompt = f"""You are answering a user's question about a YouTube video.

RULES:
- Use only information from the transcript provided below.
- Do not invent facts.
- If the answer is not clearly present, say: "This is not clearly covered in the transcript."
- Keep the response concise, clear, and helpful.
- If the user asks to explain simply, answer in very simple language.

Video type: {video_type}
User question: {safe_question}

Transcript:
{excerpt}
"""

    raw = safe_generate(prompt)
    return clean_text(raw)
