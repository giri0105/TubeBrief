"""
Transcript cleaning module.

Removes filler phrases, duplicates, and incomplete sentences
to prepare raw transcripts for high-quality AI summarization.
"""

import re


FILLER_PHRASES = {
    "um",
    "uh",
    "you know",
    "like",
    "sort of",
    "kind of",
    "basically",
    "actually",
    "i mean",
    "let's take a look",
    "you know what",
    "so basically",
    "at the end of the day",
    "to be honest",
}


def clean_text(text: str) -> str:
    """Normalize whitespace and strip text."""
    return re.sub(r"\s+", " ", (text or "")).strip()


def split_sentences(text: str) -> list[str]:
    """Split text into sentences."""
    cleaned_text = clean_text(text)
    if not cleaned_text:
        return []
    return [segment.strip() for segment in re.split(r"(?<=[.!?])\s+", cleaned_text) if segment.strip()]


def remove_filler_phrases(text: str) -> str:
    """Remove common filler words and speech patterns."""
    value = text
    for phrase in FILLER_PHRASES:
        pattern = rf"\b{re.escape(phrase)}\b"
        value = re.sub(pattern, "", value, flags=re.IGNORECASE)
    value = re.sub(r"\s+", " ", value)
    return value.strip(" ,.-")


def clean_transcript_entries(transcript_entries: list[dict]) -> list[dict]:
    """
    Remove noisy/filler lines and repeated snippets from transcript entries.
    
    Args:
        transcript_entries: List of dicts with 'text' and 'start' keys
        
    Returns:
        Cleaned list of transcript entries
    """
    cleaned = []
    seen = set()

    for entry in transcript_entries:
        raw_text = clean_text(entry.get("text", ""))
        if not raw_text:
            continue

        text = remove_filler_phrases(raw_text)
        text = clean_text(text)
        
        # Skip fragments that are too short
        if len(text) < 15:
            continue

        # Skip duplicates (case-insensitive, alphanumeric-only comparison)
        dedupe_key = re.sub(r"[^a-z0-9 ]+", "", text.lower())
        if dedupe_key in seen:
            continue

        seen.add(dedupe_key)
        cleaned.append(
            {
                "text": text,
                "start": float(entry.get("start", 0) or 0),
            }
        )

    return cleaned


def entries_to_text(entries: list[dict]) -> str:
    """Convert transcript entries list to plain text."""
    return " ".join(item["text"] for item in entries).strip()


def chunk_text_by_sentences(
    text: str,
    max_chars: int = 9000,
) -> list[str]:
    """
    Split text into chunks by sentences, respecting max character limit.
    
    Args:
        text: Text to chunk
        max_chars: Maximum characters per chunk
        
    Returns:
        List of text chunks
    """
    sentences = split_sentences(text)
    if not sentences:
        value = clean_text(text)
        return [value] if value else []

    chunks = []
    current = []
    current_len = 0

    for sentence in sentences:
        sentence_len = len(sentence) + 1
        if current and current_len + sentence_len > max_chars:
            chunks.append(" ".join(current).strip())
            current = [sentence]
            current_len = len(sentence)
        else:
            current.append(sentence)
            current_len += sentence_len

    if current:
        chunks.append(" ".join(current).strip())

    return chunks
