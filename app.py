from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv
import os

from utils.ai_engine import AIEngineError, answer_video_question, configure_ai, detect_video_type
from utils.cleaner import clean_transcript_entries, entries_to_text
from utils.summarizer import SummarizerError, generate_structured_summary
from utils.transcript import (
    InvalidVideoUrlError,
    TranscriptUnavailableError,
    extract_video_id,
    fetch_transcript_entries,
    fetch_video_title,
)

load_dotenv()

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/summarize", methods=["POST"])
def summarize_request():
    payload = request.get_json(silent=True) or {}
    video_url = (payload.get("video_url") or "").strip()
    summary_length = (payload.get("summary_length") or payload.get("summary_type") or "detailed").strip().lower()
    mode = (payload.get("mode") or "detailed").strip().lower()
    explain_like_beginner = bool(payload.get("explain_like_beginner", False))

    if not video_url:
        return jsonify({"error": "Please provide a video URL."}), 400

    if summary_length not in {"short", "detailed"}:
        return jsonify({"error": "summary_length must be 'short' or 'detailed'."}), 400

    if mode not in {"quick", "detailed", "beginner"}:
        return jsonify({"error": "mode must be 'quick', 'detailed', or 'beginner'."}), 400

    try:
        video_id = extract_video_id(video_url)
        transcript_entries = fetch_transcript_entries(video_id)
        video_title_hint = fetch_video_title(video_url)
        result_payload = generate_structured_summary(
            transcript_entries,
            summary_length=summary_length,
            mode=mode,
            explain_like_beginner=explain_like_beginner,
            video_title_hint=video_title_hint,
        )
    except InvalidVideoUrlError as exc:
        return jsonify({"error": str(exc)}), 400
    except TranscriptUnavailableError as exc:
        return jsonify({"error": str(exc)}), 404
    except SummarizerError as exc:
        message = str(exc) or "AI processing failed."
        if message == "No transcript available":
            return jsonify({"error": message}), 404
        return jsonify({"error": message}), 500
    except Exception:
        return jsonify({"error": "Unexpected server error. Please try again."}), 500

    return jsonify(
        {
            "video_id": video_id,
            "video_title": (result_payload.get("summary") or {}).get("title"),
            "thumbnail_url": f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg",
            "summary": result_payload.get("summary", {}),
            "features": result_payload.get("features", {}),
            "video_type": result_payload.get("video_type", "unknown"),
            "summary_length": summary_length,
            "mode": mode,
            "explain_like_beginner": explain_like_beginner,
        }
    )


@app.route("/ask-video", methods=["POST"])
def ask_video_request():
    payload = request.get_json(silent=True) or {}
    video_url = (payload.get("video_url") or "").strip()
    question = (payload.get("question") or "").strip()

    if not video_url:
        return jsonify({"error": "Please provide a video URL."}), 400
    if not question:
        return jsonify({"error": "Please enter a question."}), 400

    try:
        video_id = extract_video_id(video_url)
        transcript_entries = fetch_transcript_entries(video_id)
        cleaned_entries = clean_transcript_entries(transcript_entries) or transcript_entries
        transcript_text = entries_to_text(cleaned_entries)[:8000]
        if not transcript_text:
            return jsonify({"error": "No transcript available"}), 404

        api_key = os.getenv("GROQ_API_KEY", "").strip()
        if api_key:
            configure_ai(api_key)
            video_type = detect_video_type(transcript_text).get("video_type", "general")
        else:
            video_type = "general"

        answer = answer_video_question(transcript_text, question, video_type=video_type)
        return jsonify(
            {
                "video_id": video_id,
                "video_type": video_type,
                "question": question,
                "answer": answer,
            }
        )
    except AIEngineError as exc:
        return jsonify({"error": str(exc)}), 500
    except InvalidVideoUrlError as exc:
        return jsonify({"error": str(exc)}), 400
    except TranscriptUnavailableError as exc:
        return jsonify({"error": str(exc)}), 404
    except Exception:
        return jsonify({"error": "Unexpected server error. Please try again."}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
