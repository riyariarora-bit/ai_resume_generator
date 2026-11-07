# AI Resume Generator

A Flask-based resume builder with ATS scoring, AI-generated resume summaries, PDF export, saved drafts, user authentication, and SQLite-backed resume tracking.

## Features
- AI resume generation with Gemini fallback
- ATS score and keyword insights
- Import resume details from PDF, DOCX, JSON, or text files
- PDF export
- Draft saving and loading
- User registration/login with SQLite persistence
- Versioned resume storage
- Multiple templates

## Setup

1. Create a virtual environment and install dependencies:

```bash
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and add your keys.
3. Run:

```bash
python app.py
```

## Production deployment
- Use a platform like Render or Railway
- Set `SECRET_KEY` and `GEMINI_API_KEY` in environment variables
- Use the included `Procfile` for Gunicorn

## Environment variables
- `SECRET_KEY`: random secret used for Flask sessions
- `GEMINI_API_KEY`: Gemini API key for AI generation

Resume import supports text-based PDF and DOCX files up to 5 MB. Scanned/image-only PDFs are not OCR-processed; use a selectable-text resume or paste its text instead. Imported details are placed into the form for review before generating a new resume.
