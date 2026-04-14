# TubeBrief

TubeBrief is an AI-powered web app that converts YouTube videos into concise and meaningful summaries using NLP and Generative AI.

This project is a Flask web application that summarizes YouTube videos using:

- youtube-transcript-api for transcript extraction
- Google Generative AI (Gemini) for summary generation
- HTML, CSS, and JavaScript frontend (no Streamlit)

## Project Structure

```text
project/
|-- app.py
|-- templates/
|   `-- index.html
|-- static/
|   |-- style.css
|   `-- script.js
|-- utils/
|   |-- transcript.py
|   `-- summarizer.py
|-- .env
|-- requirements.txt
`-- README.md
```

## Features

- Flask backend with API route: POST /summarize
- Accepts YouTube URLs in multiple formats (watch, shorts, embed, live, youtu.be)
- Uses updated transcript API call: YouTubeTranscriptApi().fetch(video_id)
- Generates AI summary with Gemini
- Returns JSON response with thumbnail and summary
- Modern branded UI, centered and responsive
- Extra feature included:
    - Summary type toggle (short bullet or detailed)
    - Loading spinner while API request is running
- Clear error handling for invalid URLs, missing subtitles, and API issues

## How It Works

1. User enters a YouTube URL in the web page.
2. Frontend sends a POST request to /summarize.
3. Backend extracts the video ID.
4. Backend fetches transcript text.
5. Backend sends transcript to Gemini for summarization.
6. JSON response is sent back to the frontend.
7. Frontend renders thumbnail and summary.

## File-by-File Explanation

- app.py
    - Starts the Flask app.
    - Serves the main page.
    - Exposes POST /summarize API route.
    - Validates input and returns JSON output or errors.

- utils/transcript.py
    - Extracts video IDs from many YouTube URL formats.
    - Fetches transcript with YouTubeTranscriptApi().fetch(video_id).
    - Converts transcript snippets to plain text.
    - Raises beginner-friendly custom errors.

- utils/summarizer.py
    - Reads GOOGLE_API_KEY from environment.
    - Sends transcript using safe AI generation (gemini-1.0-pro).
    - Supports short and detailed prompts.
    - Handles empty or failed API responses.

- templates/index.html
    - Contains page structure and form elements.
    - Input for URL, summary type dropdown, and submit button.
    - Sections for spinner, errors, thumbnail, and summary output.

- static/style.css
    - Dark theme design.
    - Centered card layout.
    - Responsive styles for mobile.
    - Spinner animation.

- static/script.js
    - Handles form submit.
    - Calls Flask backend using fetch API.
    - Displays spinner while loading.
    - Renders summary and thumbnail, or error text.

## Setup Instructions

1. Clone the repository or rename your existing folder to TubeBrief:

     ```bash
    git clone <your-repository-url>
    cd TubeBrief
     ```

2. Create and activate a virtual environment (recommended):

     Windows PowerShell:

     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```

3. Install dependencies:

     ```bash
     pip install -r requirements.txt
     ```

4. Create or update `.env` file in the project root:

     ```env
     GOOGLE_API_KEY=your_google_gemini_api_key_here
     ```

5. Run the app:

     ```bash
     python app.py
     ```

6. Open in your browser:

     ```text
     http://127.0.0.1:5000
     ```

## API Example

Endpoint:

```text
POST /summarize
```

Request JSON:

```json
{
    "video_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "summary_type": "detailed"
}
```

Success response JSON:

```json
{
    "video_id": "dQw4w9WgXcQ",
    "thumbnail_url": "https://img.youtube.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
    "summary": "...",
    "summary_type": "detailed"
}
```

## Common Errors

- Invalid video URL
    - Make sure the URL is a valid YouTube link or 11-character video ID.
- No subtitles/transcript found
    - Some videos do not have transcripts or subtitles enabled.
- Missing GOOGLE_API_KEY
    - Add your Gemini API key to .env.

## Run Command

Use this exact command:

```bash
python app.py
```

The app runs locally at http://127.0.0.1:5000 and follows a clean Flask structure, making deployment easier later (for example on Render, Railway, or a VM).
