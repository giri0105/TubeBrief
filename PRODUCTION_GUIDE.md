# TubeBrief - Production-Ready AI YouTube Summarizer

## 🎯 Overview

TubeBrief is now a **production-grade AI Video Intelligence Studio** that transforms YouTube videos into high-quality, structured summaries with automatic **video type detection** (News / Educational / General).

**Key Features:**
- ✅ 2-step AI pipeline (chunk analysis → synthesis)
- ✅ Automatic video type detection  
- ✅ Three summary modes: Quick, Detailed, Beginner
- ✅ Key timestamp highlights mapped to transcript
- ✅ AI-generated quiz questions (3 MCQs)
- ✅ Fallback summaries for reliability
- ✅ Clean, modular architecture
- ✅ Modern dark UI with glassmorphic design

---

## 📁 Project Structure

```
TubeBrief/
├── app.py                          # Flask main entry point
├── requirements.txt                # Python dependencies
├── .env                           # Environment variables (API key)
│
├── utils/
│   ├── transcript.py              # YouTube transcript extraction
│   ├── cleaner.py                 # Transcript cleaning & preprocessing
│   ├── ai_engine.py               # Video type detection & prompting
│   └── summarizer.py              # Summary generation orchestration
│
├── templates/
│   └── index.html                 # Frontend UI
│
├── static/
│   ├── script.js                  # Frontend logic & API calls  
│   └── style.css                  # Modern dark theme styling
│
├── README.md                       # Project overview
└── PRODUCTION_GUIDE.md            # This file
```

---

## 🏗️ Architecture Overview

### 1. **Modular Backend Structure**

#### `utils/transcript.py`
- Extracts YouTube transcripts with timestamps
- Validates video URLs (supports watch, shorts, embed, youtu.be)
- Fetches video metadata (title)
- Returns transcript entries with timestamp data

#### `utils/cleaner.py` ⭐ NEW
- **Removes filler phrases**: "um", "uh", "like", "you know", etc.
- **Deduplicates**: Removes repeated content
- **Filters fragments**: Removes incomplete/too-short sentences (< 15 chars)
- **Intelligent chunking**: Splits long transcripts by sentences
  - Max chunk size: 9,000 characters
  - Max chunks for AI: 8 (prevents API overload)
- Functions:
  - `clean_text()` - Normalize whitespace
  - `clean_transcript_entries()` - Full cleaning pipeline
  - `chunk_text_by_sentences()` - Smart chunking
  - `remove_filler_phrases()` - Remove speech artifacts

#### `utils/ai_engine.py` ⭐ NEW
- **Video Type Detection**: Classifies videos into:
  - `News` - Current events, journalism, analysis
  - `Educational` - Tutorials, courses, explanations
  - `General` - Entertainment, reviews, vlogs
- **Type-aware prompting**: Adapts AI instructions based on video type
  - News: Focus on facts, events, timeline, impact
  - Educational: Focus on concepts, learning, applications
  - General: Focus on ideas, takeaways, insights
- Functions:
  - `detect_video_type()` - AI-powered classification
  - `build_video_type_aware_prompt()` - Dynamic prompt builder
  - `normalize_key_points()` - Format key points
  - `format_timestamp()` - Convert seconds to HH:MM:SS
  - `extract_json_payload()` - Parse AI responses safely

#### `utils/summarizer.py` (Refactored)
- **Orchestrates the complete pipeline**:
  1. Clean transcript entries
  2. Detect video type using AI
  3. Chunk long transcripts
  4. Perform 2-step analysis:
     - Chunk-level analysis (extract topics)
     - Synthesis (comprehensive summary)
  5. Generate features (timestamps, quiz)
- **Error handling**:
  - Fallback summaries when API unavailable
  - Graceful degradation for network issues
  - Try/catch for all AI calls
- **Features**:
  - `_build_analysis_for_chunk()` - Analyze single chunk
  - `_build_timestamp_highlights()` - Map key points to timestamps
  - `_generate_quiz()` - Create MCQ questions
  - `generate_structured_summary()` - Main orchestration function

### 2. **AI Pipeline (2-Step Process)**

```
Raw Transcript
      ↓
1. CLEANING
   - Remove filler phrases
   - Remove duplicates
   - Remove fragments
      ↓
2. DETECTION
   - AI detects video type (News/Educational/General)
      ↓
3. CHUNKING
   - Split into 8 max chunks (9KB each)
      ↓
4. CHUNK ANALYSIS (Step 1)
   - Extract topics from each chunk
   - Type-aware focus
      ↓
5. SYNTHESIS (Step 2)
   - Build comprehensive summary
   - Structured output (Title, Overview, Key Points, etc.)
      ↓
6. FEATURES
   - Timestamp highlights from key points
   - Quiz generation (3 MCQs)
      ↓
HIGH-QUALITY SUMMARY
```

### 3. **Output Structure**

Every summary includes:
```json
{
  "title": "Video Title",
  "overview": "2-3 sentence overview",
  "key_points": ["Point 1", "Point 2", ...],
  "detailed_explanation": "Multi-paragraph explanation",
  "real_world_context": "Practical relevance",
  "conclusion": "Key takeaways (2-3 sentences)",
  "video_type": "News | Educational | General",
  "timestamp_highlights": [
    { "timestamp": "00:45", "seconds": 45, "highlight": "Key point" },
    ...
  ],
  "quiz": [
    {
      "question": "Question text",
      "options": ["A", "B", "C", "D"],
      "answer": "Correct answer",
      "explanation": "Why this answer is correct"
    },
    ...
  ]
}
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- Google API Key for Generative AI
- A YouTube video URL

### Installation

1. **Clone/Setup the project:**
   ```bash
   cd c:\Users\Giridharan\TubeBrief
   ```

2. **Activate virtual environment:**
   ```bash
   # Windows PowerShell
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up .env file:**
   ```bash
   # Create .env in project root with:
   GOOGLE_API_KEY=your_actual_api_key_here
   ```

5. **Run the app:**
   ```bash
   python app.py
   ```

6. **Visit in browser:**
   ```
   http://127.0.0.1:5000
   ```

---

## ⚙️ Configuration

### Environment Variables

**`.env` file** (create if missing):
```
GOOGLE_API_KEY=sk-...your-api-key...
```

### Key Constants

All in respective modules:

**`utils/cleaner.py`:**
- `FILLER_PHRASES` - Words/phrases to remove
- Customizable phrase set

**`utils/summarizer.py`:**
- `MAX_CHUNK_CHARACTERS = 9000` - Chunk size limit
- `MAX_CHUNKS_FOR_AI = 8` - Max chunks to process
- `MIN_QUIZ_QUESTIONS = 3` - Quiz question count

---

## 🎮 Using the Application

### Via Web UI

1. **Paste YouTube URL** in the input field
   - Supports: youtu.be, youtube.com, shorts, embed, live

2. **Select Options:**
   - **Summary Length**: Detailed or Quick
   - **AI Mode**: 
     - Detailed: Full professional structure
     - Quick: 100-120 word summary
     - Beginner: Simple, accessible explanation
   - **Explain Like Beginner**: Toggle for simplified language

3. **Click "Generate Pro Summary"**
   - Wait for processing (30-60 seconds typically)
   - View video type badge (News/Educational/General)
   - See structured summary with all features

### Response Data

The API returns:
```json
{
  "video_id": "video_id",
  "video_title": "Detected Title",
  "thumbnail_url": "https://img.youtube.com/vi/...",
  "summary": { /* full summary object */ },
  "summary_length": "detailed|short",
  "mode": "detailed|quick|beginner",
  "explain_like_beginner": true|false
}
```

---

## 🔍 Quality Assurance

### Error Handling

The app handles:
- ✅ Invalid YouTube URLs
- ✅ Videos without transcripts  
- ✅ Missing/invalid API key
- ✅ Long transcripts (>50KB)
- ✅ Network timeouts
- ✅ Malformed AI responses
- ✅ Empty or corrupted transcripts

### Fallback Strategy

When AI is unavailable:
1. Returns fallback summary from transcript text
2. Still provides key points and features
3. Continues to function without external API

### Validation

Each step validates:
- Transcript entries have required fields
- Chunks don't exceed character limit
- Key points are normalized and deduplicated
- JSON responses match expected schema
- Video type is one of: News, Educational, General

---

## 📊 Feature Details

### Video Type Detection

**How it works:**
1. Analyzes first 2,000 characters of cleaned transcript
2. Uses AI to classify into News/Educational/General
3. Returns classification with reasoning
4. Informs chunk analysis and prompting

**Classification criteria:**
- **News**: "breaking news", "events", "politics", "current", "economy"
- **Educational**: "tutorial", "explain", "teach", "learn", "course"
- **General**: Everything else (reviews, vlogs, entertainment)

### Timestamp Highlights

**How it works:**
1. Extracts 4-letter words from each key point
2. Searches transcript for matching words
3. Maps first match to timestamp
4. Returns formatted HH:MM:SS or MM:SS

**Example:**
- Key Point: "Machine learning revolutionizes AI"
- Matched Words: ["machine", "learning", "revolutionizes"]
- Found at: 3:45 timestamp
- Output: "03:45 - Machine learning revolutionizes AI"

### Quiz Generation

**How it works:**
1. Sends summary to AI with MCQ prompt
2. AI generates 3 questions testing understanding
3. Includes context-specific wrong answers
4. Provides explanations for each answer

**Quality features:**
- Tests comprehension, not just recall
- Wrong answers are context-relevant
- Explanations reference summary content

---

## 🛠️ Development & Debugging

### Run Tests

Check module imports:
```bash
python -c "from utils.cleaner import clean_text; from utils.ai_engine import detect_video_type; from utils.summarizer import generate_structured_summary; print('✅ OK')"
```

Test a specific function:
```bash
python -c "
from utils.cleaner import clean_text
result = clean_text('  hello   world  ')
print(result)  # Output: hello world
"
```

### View Logs

Flask logs in console:
```
 * Running on http://127.0.0.1:5000
[2024-04-14 10:30:45,123] INFO: Processing video ID: xxxxx
[2024-04-14 10:30:50,456] INFO: Detected type: Educational
...
```

### Debug API Calls

Test the endpoint directly:
```bash
curl -X POST http://127.0.0.1:5000/summarize \
  -H "Content-Type: application/json" \
  -d '{
    "video_url": "https://youtu.be/dQw4w9WgXcQ",
    "mode": "detailed",
    "summary_length": "detailed",
    "explain_like_beginner": false
  }'
```

---

## 📈 Performance Characteristics

### Processing Time
- **Short videos** (<5 min): 20-30 seconds
- **Medium videos** (5-20 min): 30-60 seconds  
- **Long videos** (>20 min): 45-90 seconds (limited to 8 chunks)

### API Calls Per Request
- 1x Video type detection
- up to 8x Chunk analysis
- 1x Summary generation
- 1x Quiz generation
- **Total: ~11 API calls per request**

### Token Usage
Estimates per video:
- Prompt tokens: 2,000-5,000
- Output tokens: 1,000-3,000
- Quiz generation: 500-1,000

---

## 🚨 Troubleshooting

### App won't start
```bash
# Check Python version
python --version  # Should be 3.10+

# Verify dependencies
pip list | grep flask
pip list | grep google

# Reinstall if needed
pip install -r requirements.txt
```

### "Invalid API Key" error
```bash
# Check .env file exists
cat .env  # Should show GOOGLE_API_KEY=...

# Verify key format (shouldn't start with "your_")
# Test API key validity at: https://ai.google.dev
```

### "No transcript available"
- Video has captions disabled
- Video is private or removed
- Region/account restrictions apply
- Try different video URL

### Summary quality is poor
- Check if video_type is correct
- Verify transcript is clean (no excessive filler)
- Try "Detailed" mode instead of "Quick"
- Test with different video

### Timeout errors
- Video transcript is too long (>50KB after cleaning)
- API rate limit reached (Gemini Free tier: 60 requests/min)
- Network connection issue
- Wait 1-2 minutes and retry

---

## 📋 API Reference

### POST /summarize

**Request:**
```json
{
  "video_url": "string (YouTube URL)",
  "mode": "quick|detailed|beginner",
  "summary_length": "short|detailed",
  "explain_like_beginner": boolean
}
```

**Response (200 OK):**
```json
{
  "video_id": "string",
  "video_title": "string",
  "thumbnail_url": "string",
  "summary": {
    "title": "string",
    "overview": "string",
    "key_points": ["string"],
    "detailed_explanation": "string",
    "real_world_context": "string",
    "conclusion": "string",
    "video_type": "News|Educational|General",
    "timestamp_highlights": [{...}],
    "quiz": [{...}]
  },
  "summary_length": "string",
  "mode": "string",
  "explain_like_beginner": boolean
}
```

**Error Responses:**
- `400 Bad Request`: Invalid URL or parameters
- `404 Not Found`: Transcript unavailable
- `500 Internal Server Error`: Processing failure

---

## 🔐 Security & Privacy

- ✅ No transcripts stored on disk
- ✅ No user data persistence
- ✅ API key never logged or displayed
- ✅ No tracking or analytics
- ✅ No third-party cookies
- ✅ All processing server-side (API calls only)

---

## 📚 Dependencies

```
Flask==2.3.2
python-dotenv==1.0.0
youtube-transcript-api==0.6.1
google-generativeai==0.3.0  # Note: Using older version for stability
```

### Dependency Rationale

- **Flask**: Lightweight, production-proven web framework
- **python-dotenv**: Secure environment variable management
- **youtube-transcript-api**: Official YouTube transcript extraction
- **google-generativeai**: Official Google Generative AI client

---

## 🚀 Production Deployment

### Option 1: Gunicorn (Recommended)

```bash
pip install gunicorn

# Run with 4 workers
gunicorn -w 4 -b 0.0.0.0:5000 app:app

# Production settings
gunicorn -w 8 -b 0.0.0.0:5000 --timeout 120 --access-logfile - app:app
```

### Option 2: Docker

```dockerfile
# Dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
ENV GOOGLE_API_KEY=your_key_here
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

### Option 3: Heroku/Railway

1. Create `Procfile`:
   ```
   web: gunicorn app:app
   ```

2. Configure environment:
   ```bash
   heroku config:set GOOGLE_API_KEY=...
   ```

3. Deploy:
   ```bash
   git push heroku main
   ```

---

## 📝 Future Enhancements

Potential improvements:
- [ ] Migrate to newer `google-genai` SDK
- [ ] Extract prompts to separate config file
- [ ] Add PostgreSQL for user history
- [ ] Implement caching for repeated videos
- [ ] Add export to PDF/Markdown
- [ ] Support for multiple languages
- [ ] Advanced analytics dashboard
- [ ] Custom summarization templates

---

## 📞 Support

For issues or questions:
1. Check error messages in browser console
2. Review Flask logs in terminal
3. Verify .env configuration
4. Test with different video URL
5. Check API key validity

---

**Happy Summarizing! 🎥✨**

Built with ❤️ for high-quality AI-powered video intelligence.
