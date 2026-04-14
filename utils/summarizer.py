"""
Structured summary generation module.

Orchestrates the complete pipeline:
1. Transcript cleaning
2. Video type detection
3. Intelligent chunking for long transcripts
4. 2-step AI analysis (chunk-level + synthesis)
5. Feature generation (timestamps)
"""

import os
import re

from utils.ai_engine import (
    AIEngineError,
    build_video_type_aware_prompt,
    configure_ai,
    detect_video_type,
    extract_json_payload,
    format_paragraphs,
    format_timestamp,
    normalize_key_points,
    safe_generate,
)
from utils.cleaner import (
    chunk_text_by_sentences,
    clean_text,
    clean_transcript_entries,
    entries_to_text,
)


class SummarizerError(RuntimeError):
    """Raised when summary generation fails."""


MAX_CHUNK_CHARACTERS = 9000
MAX_CHUNKS_FOR_AI = 8
MAX_TRANSCRIPT_CHARACTERS = 8000


def _build_analysis_for_chunk(chunk_text: str, video_type: str) -> str:
    """Analyze a transcript chunk and extract key topics/facts."""
    type_focus = {
        "news": "facts, events, key figures, timeline, impact",
        "educational": "concepts, explanations, learning points, examples",
        "general": "main ideas, key takeaways, insights",
    }
    
    focus = type_focus.get(video_type, type_focus["general"])
    
    prompt = (
        f"You are a transcript analyst (video type: {video_type}). Analyze this chunk and extract only "
        f"key topics, facts, arguments, and insights ({focus}). "
        f"Do not summarize yet. Do not copy long sentences. "
        f"Return concise bullet notes only.\n\n"
        f"Chunk:\n{chunk_text}"
    )
    
    try:
        result = safe_generate(prompt)
        return clean_text(result)
    except Exception as exc:
        raise SummarizerError(f"Failed to analyze chunk: {str(exc)}")


def _dedupe_sentences(text: str) -> str:
    sentences = [segment.strip() for segment in re.split(r"(?<=[.!?])\s+", str(text or "")) if segment.strip()]
    seen = set()
    unique = []
    for sentence in sentences:
        key = re.sub(r"[^a-z0-9 ]+", "", sentence.lower())
        if key and key not in seen:
            seen.add(key)
            unique.append(sentence)
    return " ".join(unique)


def _refine_summary(summary_data: dict, mode: str) -> dict:
    summary_data["overview"] = clean_text(_dedupe_sentences(summary_data.get("overview", "")))
    summary_data["detailed_explanation"] = format_paragraphs(_dedupe_sentences(summary_data.get("detailed_explanation", "")))
    summary_data["real_world_context"] = format_paragraphs(_dedupe_sentences(summary_data.get("real_world_context", "")))
    summary_data["conclusion"] = clean_text(_dedupe_sentences(summary_data.get("conclusion", "")))

    points = normalize_key_points(summary_data.get("key_points"))
    summary_data["key_points"] = points

    if mode == "quick":
        summary_data["key_points"] = points[:3]
        words = summary_data["overview"].split()
        summary_data["overview"] = " ".join(words[:35])
        summary_data["detailed_explanation"] = "Quick mode: concise summary only."
        summary_data["real_world_context"] = "Quick mode focuses on the core idea and key takeaways."
        summary_data["conclusion"] = clean_text("Main point captured in a short format.")
    elif mode == "beginner":
        summary_data["key_points"] = points[:5]
        summary_data["overview"] = clean_text(summary_data["overview"]).replace("therefore", "so").replace("however", "but")
        summary_data["detailed_explanation"] = (
            "This topic is explained in a simple way so a beginner can understand it quickly. "
            + clean_text(summary_data["detailed_explanation"])[:220]
        ).strip()
        summary_data["real_world_context"] = "This can help in daily learning and practical understanding."
    else:
        summary_data["key_points"] = points[:7]

    return summary_data


def _filter_summary_by_mode(summary_data: dict, mode: str, video_title_hint: str | None) -> dict:
    title = clean_text(summary_data.get("title")) or clean_text(video_title_hint) or "TubeBrief Summary"

    if mode == "quick":
        key_points = normalize_key_points(summary_data.get("key_points"))[:3]
        overview = clean_text(summary_data.get("overview"))
        return {
            "title": title,
            "overview": overview,
            "key_points": key_points,
        }

    if mode == "beginner":
        key_points = normalize_key_points(summary_data.get("key_points"))[:5]
        simple_explanation = clean_text(
            summary_data.get("simple_explanation")
            or summary_data.get("detailed_explanation")
            or summary_data.get("overview")
        )
        return {
            "title": title,
            "simple_explanation": simple_explanation,
            "key_points": key_points,
        }

    key_insights = normalize_key_points(
        summary_data.get("key_insights") or summary_data.get("key_points")
    )[:7]
    return {
        "title": title,
        "overview": clean_text(summary_data.get("overview")),
        "key_insights": key_insights,
        "detailed_explanation": format_paragraphs(summary_data.get("detailed_explanation")),
        "context": format_paragraphs(summary_data.get("context") or summary_data.get("real_world_context")),
        "conclusion": clean_text(summary_data.get("conclusion")),
    }


def _build_timestamp_highlights(entries: list[dict], key_points: list[str], max_items: int = 5) -> list[dict]:
    """Map key points back to transcript timestamps."""
    highlights = []
    if not entries:
        return highlights

    lowered_entries = [(item["text"].lower(), item) for item in entries]

    for point in key_points:
        point_terms = [term for term in re.findall(r"[a-zA-Z]{4,}", point.lower())][:4]
        if not point_terms:
            continue

        matched = None
        for lowered_text, entry in lowered_entries:
            match_score = sum(1 for term in point_terms if term in lowered_text)
            if match_score >= 2:
                matched = entry
                break

        if not matched:
            continue

        timestamp = format_timestamp(float(matched.get("start", 0)))
        candidate = {
            "timestamp": timestamp,
            "seconds": float(matched.get("start", 0)),
            "highlight": point,
        }

        if not any(
            existing["timestamp"] == candidate["timestamp"]
            or existing["highlight"].lower() == candidate["highlight"].lower()
            for existing in highlights
        ):
            highlights.append(candidate)

        if len(highlights) >= max_items:
            break

    return highlights


def _fallback_summary(entries: list[dict], summary_length: str, video_title_hint: str | None, mode: str) -> dict:
    """Generate fallback summary when AI is unavailable."""
    text = entries_to_text(entries)
    sentences = list(filter(None, [s.strip() for s in re.split(r"[.!?]", text)]))
    title = clean_text(video_title_hint) or "TubeBrief Summary"

    if not sentences:
        return {
            "title": title,
            "overview": "Transcript content was limited, so TubeBrief generated a compact fallback summary.",
            "key_points": ["Transcript was available", "Fallback summarization was used"],
            "detailed_explanation": "The AI response was unavailable, so a safe local summary was generated.",
            "real_world_context": "You can review the key idea quickly and retry for a richer AI summary.",
            "conclusion": "Fallback output keeps the workflow running even when AI is unavailable.",
        }

    overview = " ".join(sentences[:5 if summary_length == "detailed" else 3])
    key_points = []
    for sentence in sentences:
        cleaned_sent = clean_text(sentence)
        if cleaned_sent and cleaned_sent not in key_points:
            key_points.append(cleaned_sent)
        if len(key_points) >= (7 if summary_length == "detailed" else 5):
            break

    explanation = "\n\n".join(
        " ".join(sentences[index:index + 3])
        for index in range(0, min(len(sentences), 12), 3)
        if " ".join(sentences[index:index + 3]).strip()
    )

    summary = {
        "title": title,
        "overview": overview,
        "key_points": key_points,
        "detailed_explanation": explanation,
        "real_world_context": "These concepts can help in practical decision-making, learning, and communication.",
        "conclusion": "The main idea is clear: focus on the core concepts and apply them practically.",
    }
    refined = _refine_summary(summary, mode)
    return _filter_summary_by_mode(refined, mode, video_title_hint)


def generate_structured_summary(
    transcript_entries: list[dict],
    summary_length: str = "detailed",
    mode: str = "detailed",
    explain_like_beginner: bool = False,
    video_title_hint: str | None = None,
) -> dict:
    """
    Generate a structured summary from transcript entries.
    
    Complete pipeline:
    1. Clean transcript
    2. Detect video type (News/Educational/General)
    3. Chunk long transcripts
    4. Perform 2-step analysis (chunks → synthesis)
    5. Generate timestamps
    6. Return JSON summary
    
    Args:
        transcript_entries: List of dicts with 'text' and 'start'
        summary_length: 'short' or 'detailed'
        mode: 'quick', 'detailed', or 'beginner'
        explain_like_beginner: Simplify language for beginners
        video_title_hint: Optional video title for context
        
    Returns:
        Dict with summary data and features
    """
    
    # Validation and normalization
    if not transcript_entries:
        raise SummarizerError("No transcript available")

    cleaned_entries = clean_transcript_entries(transcript_entries)
    if not cleaned_entries:
        cleaned_entries = transcript_entries

    transcript_text = entries_to_text(cleaned_entries)
    if not transcript_text:
        raise SummarizerError("No transcript available")

    transcript_text = transcript_text[:MAX_TRANSCRIPT_CHARACTERS]

    summary_length = summary_length if summary_length in {"short", "detailed"} else "detailed"
    mode = mode if mode in {"quick", "detailed", "beginner"} else "detailed"

    # Mode-to-length mapping
    if mode == "quick":
        summary_length = "short"
    elif mode in {"detailed", "beginner"} and summary_length not in {"short", "detailed"}:
        summary_length = "detailed"

    # Check for API key
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        # Fallback when no API key
        summary_data = _fallback_summary(cleaned_entries, summary_length, video_title_hint, mode)
        features = {"timestamp_highlights": []}
        if mode == "detailed":
            feature_points = summary_data.get("key_insights", [])
            features["timestamp_highlights"] = _build_timestamp_highlights(cleaned_entries, feature_points)
        return {"summary": summary_data, "features": features, "video_type": "Unknown"}

    try:
        # Configure API
        configure_ai(api_key)

        # Step 1: Detect video type
        video_type_info = detect_video_type(transcript_text)
        video_type = video_type_info.get("video_type", "general")

        # Step 2: Chunk and analyze
        chunks = chunk_text_by_sentences(transcript_text, max_chars=MAX_CHUNK_CHARACTERS)
        if len(chunks) > MAX_CHUNKS_FOR_AI:
            chunks = chunks[:MAX_CHUNKS_FOR_AI]

        # Step 2a: Chunk-level analysis
        analysis_parts = []
        for chunk in chunks:
            chunk_analysis = _build_analysis_for_chunk(chunk, video_type)
            if chunk_analysis:
                analysis_parts.append(chunk_analysis)

        analysis_notes = "\n\n".join(analysis_parts) if analysis_parts else transcript_text

        # Step 3: Build type-aware prompt and generate summary
        summary_prompt = build_video_type_aware_prompt(
            transcript_text=analysis_notes,
            mode=mode,
            video_type=video_type,
            summary_length=summary_length,
            video_title_hint=video_title_hint,
            explain_like_beginner=explain_like_beginner,
        )

        raw_summary = safe_generate(summary_prompt)
        summary_data = extract_json_payload(raw_summary)

        if not isinstance(summary_data, dict):
            raise SummarizerError("Invalid AI response format.")

        # Step 4: Normalize, validate, and filter by mode
        normalized = {
            "title": clean_text(summary_data.get("title")) or clean_text(video_title_hint) or "TubeBrief Summary",
            "overview": clean_text(summary_data.get("overview")),
            "key_points": normalize_key_points(summary_data.get("key_points")),
            "key_insights": normalize_key_points(summary_data.get("key_insights")),
            "simple_explanation": clean_text(summary_data.get("simple_explanation")),
            "detailed_explanation": format_paragraphs(summary_data.get("detailed_explanation")),
            "real_world_context": format_paragraphs(summary_data.get("real_world_context")),
            "context": format_paragraphs(summary_data.get("context")),
            "conclusion": clean_text(summary_data.get("conclusion")),
        }
        normalized = _refine_summary(normalized, mode)
        filtered_summary = _filter_summary_by_mode(normalized, mode, video_title_hint)

        # Step 5: Generate features from summary, not transcript text copying
        features = {"timestamp_highlights": []}
        if mode == "detailed":
            feature_points = filtered_summary.get("key_insights", [])
            features["timestamp_highlights"] = _build_timestamp_highlights(cleaned_entries, feature_points)

        return {"summary": filtered_summary, "features": features, "video_type": video_type}

    except AIEngineError as exc:
        raise SummarizerError(f"AI engine error: {str(exc)}")
    except SummarizerError:
        raise
    except Exception as exc:
        # Fallback to local summary generation on any error
        summary_data = _fallback_summary(cleaned_entries, summary_length, video_title_hint, mode)
        features = {"timestamp_highlights": []}
        if mode == "detailed":
            feature_points = summary_data.get("key_insights", [])
            features["timestamp_highlights"] = _build_timestamp_highlights(cleaned_entries, feature_points)
        return {"summary": summary_data, "features": features, "video_type": "Unknown"}
