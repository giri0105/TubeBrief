import json
import re
from urllib.parse import parse_qs, quote, urlparse
from urllib.request import Request, urlopen

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import NoTranscriptFound, TranscriptsDisabled


class InvalidVideoUrlError(ValueError):
    """Raised when the input does not contain a valid video id."""


class TranscriptUnavailableError(RuntimeError):
    """Raised when a transcript cannot be fetched for a valid video."""


VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")


def extract_video_id(video_url: str) -> str:
    """Extract a video id from watch, short, embed, live, or youtu.be URLs."""
    value = (video_url or "").strip()
    if not value:
        raise InvalidVideoUrlError("Video URL is empty.")

    if VIDEO_ID_PATTERN.match(value):
        return value

    parsed = urlparse(value)
    host = parsed.netloc.lower().replace("www.", "")

    if host in {"youtube.com", "m.youtube.com", "music.youtube.com"}:
        query_video_id = parse_qs(parsed.query).get("v", [None])[0]
        if query_video_id and VIDEO_ID_PATTERN.match(query_video_id):
            return query_video_id

        path_parts = [part for part in parsed.path.split("/") if part]
        if len(path_parts) >= 2 and path_parts[0] in {"embed", "shorts", "live"}:
            candidate = path_parts[1]
            if VIDEO_ID_PATTERN.match(candidate):
                return candidate

    if host == "youtu.be":
        candidate = parsed.path.strip("/").split("/")[0]
        if VIDEO_ID_PATTERN.match(candidate):
            return candidate

    raise InvalidVideoUrlError(
        "Invalid video URL. Supported formats: watch, shorts, embed, live, youtu.be."
    )


def _to_float(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _collect_transcript_entries(transcript_data) -> list[dict]:
    entries = []

    if hasattr(transcript_data, "snippets"):
        iterable = transcript_data.snippets
    else:
        iterable = transcript_data

    for item in iterable:
        if isinstance(item, dict):
            text = item.get("text", "")
            start = item.get("start", item.get("offset", 0))
            duration = item.get("duration", 0)
        else:
            text = getattr(item, "text", "")
            start = getattr(item, "start", getattr(item, "offset", 0))
            duration = getattr(item, "duration", 0)

        cleaned_text = (text or "").strip()
        if cleaned_text:
            entries.append(
                {
                    "text": cleaned_text,
                    "start": _to_float(start),
                    "duration": _to_float(duration),
                }
            )

    return entries


def fetch_transcript_entries(video_id: str) -> list[dict]:
    """Fetch transcript snippets and return normalized entries with start times."""
    try:
        transcript_data = YouTubeTranscriptApi().fetch(video_id)
    except (NoTranscriptFound, TranscriptsDisabled):
        raise TranscriptUnavailableError(
            "No subtitles/transcript found for this video."
        )
    except Exception as exc:
        raise TranscriptUnavailableError(
            "Unable to fetch transcript for this video."
        ) from exc

    entries = _collect_transcript_entries(transcript_data)
    if not entries:
        raise TranscriptUnavailableError("Transcript was empty for this video.")

    return entries


def fetch_video_transcript(video_id: str) -> str:
    """Fetch a transcript using YouTubeTranscriptApi().fetch() and return plain text."""
    entries = fetch_transcript_entries(video_id)
    transcript_text = " ".join(entry["text"] for entry in entries).strip()
    if not transcript_text:
        raise TranscriptUnavailableError("Transcript was empty for this video.")

    return transcript_text


def fetch_video_title(video_url: str):
    """Fetch a YouTube video title from the public oEmbed endpoint when available."""
    value = (video_url or "").strip()
    if not value:
        return None

    oembed_url = f"https://www.youtube.com/oembed?url={quote(value, safe='')}&format=json"
    request = Request(oembed_url, headers={"User-Agent": "Mozilla/5.0"})

    try:
        with urlopen(request, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception:
        return None

    title = (payload.get("title") or "").strip()
    return title or None
