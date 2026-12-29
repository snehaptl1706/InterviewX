# Smart Interview Analyzer (AI HR System)

A beginner-friendly full-stack interview practice platform built with Flask, SQLite, HTML/CSS/JavaScript, and basic AI-powered answer analysis.

## Features

- User registration and login
- Interview recording from the browser microphone
- Speech-to-text analysis with `SpeechRecognition`
- NLP evaluation using `TextBlob`
- Confidence estimation from speaking speed and pauses
- Role-based keyword relevance scoring
- Interview history dashboard with charts
- PDF report download support
- Admin panel for monitoring users and interview submissions

## Project Structure

```
smart_interview_analyzer/
├── backend/
│   ├── app.py
│   ├── import_questions.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── data/
│   └── database/
├── frontend/
│   ├── templates/
│   └── static/
├── .gitignore
└── README.md
```

## Getting Started

### Requirements

- Python 3.10+
- pip

### Install dependencies

```bash
pip install -r backend/requirements.txt
python -m textblob.download_corpora
```

### Run the app

```bash
python backend/app.py
```

Open `http://127.0.0.1:5000` in your browser.

## Demo Account

- Email: `admin@example.com`
- Password: `Admin@123`

## Notes

- The app stores data in `database/app.db` automatically.
- Sample interview questions are defined in `data/sample_questions.json`.
- Use the browser microphone permission prompt to record answers.
- PDF report generation is included in the report page.

## Deploy to Replit

1. Upload the project to Replit.
2. Ensure `requirements.txt` is installed.
3. Set the Run command to `python app.py`.
4. Access the generated web URL.
