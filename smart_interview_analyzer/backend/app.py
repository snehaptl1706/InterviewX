import os
import sqlite3
import json
import re
import io
import base64
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify,
    send_file,
)
from werkzeug.security import generate_password_hash, check_password_hash

try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

RESUME_SKILLS = [
    'python', 'java', 'javascript', 'sql', 'excel', 'data analysis', 'machine learning',
    'cloud', 'aws', 'azure', 'docker', 'kubernetes', 'project management', 'communication',
    'leadership', 'product management', 'analytics', 'problem solving', 'testing', 'automation',
    'agile', 'scrum', 'presentation', 'design', 'research', 'visualization', 'budgeting',
]

RESUME_KEYWORDS = [
    'achieved', 'managed', 'delivered', 'optimized', 'implemented', 'improved', 'reduced',
    'increased', 'supported', 'collaborated', 'led', 'designed', 'developed', 'analyzed',
    'strategy', 'stakeholder', 'insight', 'performance', 'revenue', 'efficiency', 'quality',
    'innovation', 'AI', 'automation', 'product', 'market', 'customer', 'communication',
]

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    from reportlab.lib import colors
    from reportlab.graphics.shapes import Drawing
    from reportlab.graphics.charts.barcharts import VerticalBarChart
    from reportlab.graphics import renderPDF
except ImportError:
    letter = None
    canvas = None
    colors = None
    Drawing = None
    VerticalBarChart = None
    renderPDF = None

try:
    from textblob import TextBlob
except ImportError:
    TextBlob = None

try:
    import speech_recognition as sr
except ImportError:
    sr = None

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None
    np = None

try:
    from fer import FER
except ImportError:
    FER = None

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
DATABASE_PATH = BASE_DIR / "database" / "app.db"
QUESTIONS_PATH = BASE_DIR / "data" / "sample_questions.json"

load_dotenv(BASE_DIR / '.env')

app = Flask(
    __name__,
    template_folder=str(FRONTEND_DIR / "templates"),
    static_folder=str(FRONTEND_DIR / "static"),
)
app.secret_key = os.environ.get("SECRET_KEY", "supersecretdevkey")
app.jinja_env.filters['from_json'] = json.loads


def get_fallback_chat_response(user_question, interview_data=None):
    user_question = (user_question or '').strip().lower()
    if interview_data:
        score = interview_data.get('score', 'unknown')
        confidence = interview_data.get('confidence', 'unknown')
        emotion = interview_data.get('emotion', 'unknown')
        role = interview_data.get('job_role', 'this role').replace('_', ' ')
        if 'score' in user_question or 'performance' in user_question:
            return (
                "Based on your interview, your score suggests you answered well in some areas, "
                "but could improve on structure, clarity, and examples. Focus on organizing your responses "
                "and showing the outcome of your actions."
            )
        if 'weakness' in user_question or 'strength' in user_question:
            return (
                "Your strengths are likely preparation and technical knowledge, while areas to improve include "
                "pacing and confidence. Practice short examples and keep your answers focused."
            )
        if 'communication' in user_question or 'confidence' in user_question:
            return (
                "Improve your communication by slowing down, speaking clearly, and using short stories that show your impact."
            )
        if 'mistake' in user_question or 'improve' in user_question:
            return (
                "A useful next step is to review your transcript, remove filler words, and practice the same answer again to build confidence."
            )
        return (
            f"Your interview for {role} shows promise. Keep practicing, stay clear, and use examples that explain your results. "
            "That will help boost your confidence for the next round."
        )

    if 'prepare' in user_question or 'practice' in user_question:
        return (
            "To prepare for an interview, research the role, practice answers aloud, and focus on clear examples of what you accomplished."
        )
    if 'behavioral' in user_question or 'tell me about' in user_question:
        return (
            "Use the STAR method: Situation, Task, Action, Result. Keep each answer simple, specific, and outcome-focused."
        )
    if 'communication' in user_question or 'confidence' in user_question:
        return (
            "Work on steady pacing, strong eye contact, and clear sentences. Practicing with a mirror or recorder helps a lot."
        )
    if 'resume' in user_question or 'portfolio' in user_question:
        return (
            "Make your resume easy to read, highlight achievements with numbers, and tailor it to the job you want."
        )
    return (
        "I can help with interview preparation, common question practice, and confidence-building tips. "
        "Try asking about a specific interview topic or how to improve your answers."
    )

ROLE_KEYWORDS = {
    "software_engineer": [
        "architecture",
        "python",
        "team",
        "communication",
        "problem",
        "design",
        "debug",
        "feature",
        "scalable",
        "testing",
    ],
    "data_analyst": [
        "analytics",
        "data",
        "insight",
        "visualization",
        "python",
        "excel",
        "report",
        "trend",
        "sql",
        "model",
    ],
    "product_manager": [
        "roadmap",
        "stakeholder",
        "strategy",
        "user",
        "feature",
        "prioritize",
        "impact",
        "feedback",
        "launch",
        "market",
    ],
}


def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            created_at TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            job_role TEXT NOT NULL,
            transcript TEXT NOT NULL,
            duration REAL NOT NULL,
            pauses INTEGER NOT NULL,
            score INTEGER NOT NULL,
            confidence_score INTEGER DEFAULT 50,
            emotion TEXT DEFAULT 'Unknown',
            emotion_confidence INTEGER DEFAULT 0,
            strengths TEXT NOT NULL,
            weaknesses TEXT NOT NULL,
            suggestions TEXT NOT NULL,
            sentiment TEXT NOT NULL,
            keywords TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            field TEXT NOT NULL,
            question TEXT NOT NULL,
            difficulty TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    
    # Add confidence_score, emotion, and emotion_confidence columns if they don't exist (for migration)
    cur.execute("PRAGMA table_info(interviews)")
    columns = [col[1] for col in cur.fetchall()]
    updated = False
    if 'confidence_score' not in columns:
        cur.execute("ALTER TABLE interviews ADD COLUMN confidence_score INTEGER DEFAULT 50")
        updated = True
    if 'emotion' not in columns:
        cur.execute("ALTER TABLE interviews ADD COLUMN emotion TEXT DEFAULT 'Unknown'")
        updated = True
    if 'emotion_confidence' not in columns:
        cur.execute("ALTER TABLE interviews ADD COLUMN emotion_confidence INTEGER DEFAULT 0")
        updated = True
    if updated:
        conn.commit()

    cur.execute("SELECT id FROM users WHERE email = ?", ("admin@example.com",))
    if cur.fetchone() is None:
        cur.execute(
            "INSERT INTO users (name, email, password, role, created_at) VALUES (?, ?, ?, ?, ?)",
            (
                "Admin",
                "admin@example.com",
                generate_password_hash("Admin@123"),
                "admin",
                datetime.utcnow().isoformat(),
            ),
        )

    conn.commit()
    conn.close()


# Initialize the database as soon as the app starts.
# Flask 3 removed before_first_request, so create tables during app setup.
with app.app_context():
    initialize_database()


def load_roles():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='questions'")
    if cur.fetchone():
        rows = conn.execute("SELECT DISTINCT field FROM questions ORDER BY field").fetchall()
        conn.close()
        if rows:
            return {row[0]: row[0].replace("_", " ").title() for row in rows}
    conn.close()
    return {key: key.replace("_", " ").title() for key in ROLE_KEYWORDS.keys()}


def load_questions():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='questions'")
    if cur.fetchone():
        rows = conn.execute("SELECT field, question, difficulty FROM questions ORDER BY id").fetchall()
        conn.close()
        if rows:
            return [
                {
                    "field": row[0],
                    "question": row[1],
                    "difficulty": row[2],
                }
                for row in rows
            ]
    conn.close()

    if QUESTIONS_PATH.exists():
        with open(QUESTIONS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def transcribe_audio_file(audio_path):
    if sr is None:
        return None, "SpeechRecognition library is not installed."

    try:
        recognizer = sr.Recognizer()
        with sr.AudioFile(audio_path) as source:
            # Adjust for background noise if present
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.record(source)

        try:
            # Use Google Speech Recognition with language set to English
            transcript = recognizer.recognize_google(audio, language='en-US')
            return transcript, None
        except sr.UnknownValueError:
            return None, "Could not understand audio. Please speak clearly and try again."
        except sr.RequestError as e:
            return None, f"Speech service error: {str(e)}"
    except Exception as e:
        return None, f"Audio processing failed: {str(e)}" 


def map_emotion_label(raw_emotion, score):
    emotion = raw_emotion.lower()
    if emotion == 'happy':
        return 'Happy', int(score * 100)
    if emotion in ('sad', 'angry', 'fear', 'disgust', 'surprise'):
        return 'Nervous', int(score * 100)
    return 'Confident', int(score * 100)


def extract_resume_text(uploaded_file):
    filename = uploaded_file.filename or ''
    content = uploaded_file.read()
    uploaded_file.seek(0)

    if filename.lower().endswith('.pdf'):
        if PyPDF2 is None:
            return None, 'PDF parsing requires PyPDF2. Install it in requirements.'
        try:
            reader = PyPDF2.PdfReader(io.BytesIO(content))
            text = []
            for page in reader.pages:
                page_text = page.extract_text() or ''
                text.append(page_text)
            return '\n'.join(text), None
        except Exception as e:
            return None, f'Failed to parse PDF resume: {str(e)}'
    if filename.lower().endswith('.txt'):
        try:
            text = content.decode('utf-8', errors='replace')
            return text, None
        except Exception as e:
            return None, f'Failed to read TXT resume: {str(e)}'

    return None, 'Only PDF and TXT resumes are supported.'


def analyze_resume_text(text, job_description_text=''):
    clean_text = text.strip()
    word_count = len(re.findall(r"\b\w+\b", clean_text))
    lower_text = clean_text.lower()
    skills = [skill for skill in RESUME_SKILLS if re.search(rf"\b{re.escape(skill)}\b", lower_text)]
    keywords = [keyword for keyword in RESUME_KEYWORDS if re.search(rf"\b{re.escape(keyword)}\b", lower_text)]

    job_description_text = job_description_text.strip()
    job_desc_skills = []
    missing_skills = []
    matched_skills = []
    if job_description_text:
        lower_job_desc = job_description_text.lower()
        job_desc_skills = [skill for skill in RESUME_SKILLS if re.search(rf"\b{re.escape(skill)}\b", lower_job_desc)]
        matched_skills = [skill for skill in skills if skill in job_desc_skills]
        missing_skills = [skill for skill in job_desc_skills if skill not in skills]

    sentiment_label = 'Neutral'
    sentiment_score = 50
    if TextBlob and clean_text:
        blob = TextBlob(clean_text)
        polarity = blob.sentiment.polarity
        sentiment_score = int((polarity + 1) * 50)
        if polarity > 0.1:
            sentiment_label = 'Positive'
        elif polarity < -0.1:
            sentiment_label = 'Negative'

    length_score = 20
    if word_count < 180:
        length_score = 10
    elif word_count > 900:
        length_score = 15

    keyword_score = min(60, int(len(keywords) / max(len(RESUME_KEYWORDS), 1) * 60))
    skill_score = min(20, int(len(skills) / max(len(RESUME_SKILLS), 1) * 20))
    sentiment_bonus = min(20, max(0, sentiment_score - 40))

    resume_score = int(min(100, keyword_score + skill_score + length_score + sentiment_bonus))

    strengths = []
    weaknesses = []
    suggestions = []

    if len(skills) >= 5:
        strengths.append('✅ Clear technical and soft skills appear in the resume.')
    elif skills:
        strengths.append('✅ Some relevant skills are present.')
    else:
        weaknesses.append('⚠️ No clear skills section detected.')
        suggestions.append('Add a dedicated skills section with technical and soft skills.')

    if len(keywords) >= 6:
        strengths.append('✅ Good use of professional resume keywords.')
    else:
        weaknesses.append('⚠️ Resume keyword density is low.')
        suggestions.append('Use more role-specific and achievement-oriented keywords.')

    if sentiment_label == 'Positive':
        strengths.append('😊 Tone is positive and professional.')
    elif sentiment_label == 'Negative':
        weaknesses.append('😟 The resume tone may sound negative or weak.')
        suggestions.append('Use positive, achievement-focused phrasing throughout.')
    else:
        strengths.append('👍 Tone is neutral and professional.')

    if word_count < 180:
        weaknesses.append('📝 Resume is very short.')
        suggestions.append('Expand your resume with measurable achievements and examples.')
    elif word_count > 900:
        weaknesses.append('📝 Resume may be too long.')
        suggestions.append('Condense repetition and keep sections concise.')
    else:
        strengths.append('📄 Resume length is within a good range.')

    if job_description_text:
        if matched_skills:
            strengths.append(f'✅ {len(matched_skills)} skills align with the job description.')
        if missing_skills:
            weaknesses.append('⚠️ Some job-specific skills are missing from your resume.')
            suggestions.append('Include the following skills if you have experience with them: ' + ', '.join(missing_skills[:6]))
        else:
            strengths.append('🎯 Your resume covers the main skills requested by the job description.')

    if not suggestions:
        suggestions.append('Review formatting and add quantifiable achievements where possible.')

    return {
        'text': clean_text,
        'word_count': word_count,
        'skills': skills,
        'keywords': keywords,
        'sentiment': sentiment_label,
        'sentiment_score': sentiment_score,
        'resume_score': resume_score,
        'matched_skills': matched_skills,
        'missing_skills': missing_skills,
        'job_desc_skills': job_desc_skills,
        'strengths': strengths[:3],
        'weaknesses': weaknesses[:3],
        'suggestions': suggestions[:4],
    }


def detect_emotion_from_image(image_data):
    if cv2 is None or np is None:
        return None, "OpenCV is not installed. Please install opencv-python."

    try:
        if isinstance(image_data, str) and image_data.startswith('data:image'):
            _, encoded = image_data.split(',', 1)
            image_bytes = base64.b64decode(encoded)
            image_array = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        else:
            image_bytes = image_data if isinstance(image_data, (bytes, bytearray)) else image_data.encode('utf-8')
            image_array = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

        if img is None:
            return None, "Unable to decode webcam image."

        if FER is not None:
            detector = FER(mtcnn=True)
            results = detector.detect_emotions(img)
            if results:
                emotion_scores = results[0]['emotions']
                top_emotion = max(emotion_scores, key=emotion_scores.get)
                return map_emotion_label(top_emotion, emotion_scores[top_emotion]), None

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        smile_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_smile.xml')
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)

        if len(faces) == 0:
            return None, "No face detected in the webcam frame."

        x, y, w, h = faces[0]
        face_gray = gray[y:y+h, x:x+w]
        smiles = smile_cascade.detectMultiScale(face_gray, scaleFactor=1.7, minNeighbors=22)

        if len(smiles) > 0:
            return ('Happy', 90), None

        if w / img.shape[1] < 0.3:
            return ('Nervous', 60), None

        return ('Confident', 75), None
    except Exception as e:
        return None, f"Emotion detection failed: {str(e)}"


def create_report_pdf(interview):
    if canvas is None:
        raise RuntimeError('ReportLab is not installed.')

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    margin = 40
    y = height - 40

    c.setFont('Helvetica-Bold', 22)
    c.drawString(margin, y, 'Interview Performance Report')
    y -= 30

    c.setFont('Helvetica', 11)
    meta_lines = [
        f"Question: {interview['question']}",
        f"Role: {interview['job_role'].replace('_', ' ').title()}",
        f"Date: {interview['created_at'][:10]}",
        f"Score: {interview['score']}/100",
        f"Confidence: {interview.get('confidence_score', 0)}%",
        f"Emotion: {interview.get('emotion', 'Unknown')}" + (f" ({interview.get('emotion_confidence', 0)}%)" if interview.get('emotion_confidence') else ''),
        f"Sentiment: {interview['sentiment']}",
        f"Duration: {interview['duration']} sec",
        f"Pauses: {interview['pauses']}",
    ]

    for line in meta_lines:
        c.drawString(margin, y, line)
        y -= 16

    y -= 10
    c.setFont('Helvetica-Bold', 14)
    c.drawString(margin, y, 'Score & Confidence Graph')
    y -= 10

    chart = VerticalBarChart()
    chart.x = margin
    chart.y = y - 140
    chart.height = 120
    chart.width = 420
    chart.data = [[interview['score'], interview.get('confidence_score', 0)]]
    chart.categoryAxis.categoryNames = ['Score', 'Confidence']
    chart.categoryAxis.labels.boxAnchor = 'n'
    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = 100
    chart.valueAxis.valueStep = 20
    chart.bars[0].fillColor = colors.HexColor('#38bdf8')
    chart.strokeColor = colors.black

    drawing = Drawing(480, 160)
    drawing.add(chart)
    renderPDF.draw(drawing, c, margin, y - 150)
    y -= 180

    def write_section(title, items):
        nonlocal y
        c.setFont('Helvetica-Bold', 13)
        c.drawString(margin, y, title)
        y -= 16
        c.setFont('Helvetica', 10)
        for item in items:
            x_offset = margin + 10
            text = f'• {item}'
            c.drawString(x_offset, y, text)
            y -= 14
            if y < 80:
                c.showPage()
                y = height - 40
                c.setFont('Helvetica', 10)

    strengths = json.loads(interview['strengths']) if interview['strengths'] else []
    weaknesses = json.loads(interview['weaknesses']) if interview['weaknesses'] else []
    suggestions = json.loads(interview['suggestions']) if interview['suggestions'] else []

    y -= 10
    write_section('Strengths', strengths)
    y -= 8
    write_section('Weaknesses', weaknesses)
    y -= 8
    write_section('Suggestions', suggestions)

    c.save()
    buffer.seek(0)
    return buffer


def generate_dynamic_feedback(score, word_count, wpm, sentiment_label, sentiment_score, grammar_score, confidence_score, pauses, relevance_ratio, subjectivity, duration, emotion_label='Unknown'):
    """Generate dynamic, context-aware feedback based on analysis metrics."""
    strengths = []
    weaknesses = []
    suggestions = []
    
    # EMOTION-BASED FEEDBACK
    if emotion_label == 'Happy':
        strengths.append("😄 Your expression looks happy and relaxed.")
    elif emotion_label == 'Confident':
        strengths.append("😎 Your webcam emotion appears confident.")
    elif emotion_label == 'Nervous':
        weaknesses.append("😟 Your facial expression appears nervous.")
        suggestions.append("Take a deep breath and speak calmly to project confidence.")
    elif emotion_label != 'Unknown':
        suggestions.append(f"Try to adopt a more confident posture if you look {emotion_label.lower()}.")

    # SCORE-BASED FEEDBACK
    if score >= 80:
        strengths.append("🌟 Excellent overall performance.")
    elif score >= 60:
        strengths.append("✅ Solid answer with good fundamentals.")
    elif score < 40:
        weaknesses.append("⚠️ Answer needs significant improvement.")
        suggestions.append("Focus on clarity and providing more specific examples.")
    
    # WORD COUNT & DETAIL FEEDBACK
    if word_count < 30:
        weaknesses.append("📝 Answer too brief - lacks detail.")
        suggestions.append("Add specific examples, concrete achievements, and detailed explanations.")
    elif word_count > 250:
        weaknesses.append("📝 Answer too long - may seem unfocused.")
        suggestions.append("Trim down and focus on the most relevant points.")
    else:
        strengths.append("📝 Good level of detail in your answer.")
    
    # SPEED & PACING FEEDBACK
    if wpm < 100:
        weaknesses.append("🐢 Speaking too slowly - shows hesitation.")
        suggestions.append("Practice delivering your answer at a natural conversational pace (100-150 wpm).")
    elif wpm > 160:
        weaknesses.append("🚀 Speaking too fast - hard to follow.")
        suggestions.append("Slow down and emphasize key points. Aim for 120-140 words per minute.")
    else:
        strengths.append("🎯 Speaking pace is natural and easy to follow.")
    
    # SENTIMENT & TONE FEEDBACK
    if sentiment_label == "Negative":
        weaknesses.append("😔 Tone is negative or defensive.")
        suggestions.append("Reframe using positive language. Focus on achievements and growth.")
    elif sentiment_label == "Positive":
        strengths.append("😊 Positive and confident tone throughout.")
    else:
        if sentiment_score < 45:
            suggestions.append("Inject more enthusiasm and confidence into your delivery.")
        elif sentiment_score >= 55:
            strengths.append("😊 Neutral, professional tone is appropriate.")
    
    # PAUSE & CONFIDENCE FEEDBACK
    if pauses > 5:
        weaknesses.append("⏸️ Too many pauses - suggests nervousness.")
        suggestions.append("Practice breathing techniques and pre-plan key talking points.")
    elif pauses == 0:
        strengths.append("⚡ Smooth delivery with no hesitations.")
    elif pauses <= 2:
        strengths.append("✨ Minimal pauses show confidence.")
    else:
        suggestions.append("Reduce unnecessary pauses to appear more composed.")
    
    # GRAMMAR FEEDBACK
    if grammar_score >= 85:
        strengths.append("✏️ Excellent grammar and sentence structure.")
    elif grammar_score >= 60:
        strengths.append("✏️ Grammar is generally clear.")
    else:
        weaknesses.append("✏️ Grammar and sentence structure need work.")
        suggestions.append("Use complete sentences, proper punctuation, and avoid run-ons.")
    
    # RELEVANCE & KEYWORDS FEEDBACK  
    if relevance_ratio >= 0.6:
        strengths.append("🎯 Strong use of role-specific keywords and concepts.")
    elif relevance_ratio >= 0.3:
        weaknesses.append("🎯 Missing key industry/role-specific terminology.")
        suggestions.append("Incorporate more relevant technical terms and role-specific concepts.")
    else:
        weaknesses.append("❌ Very few role-relevant keywords detected.")
        suggestions.append("Research the role and weave in specific skills, tools, or methodologies.")
    
    # SUBJECTIVITY FEEDBACK
    if subjectivity > 0.75:
        weaknesses.append("💭 Too much opinion - needs more facts.")
        suggestions.append("Support claims with concrete examples, metrics, and outcomes.")
    elif subjectivity < 0.3:
        strengths.append("📊 Good balance of facts and insights.")
    
    # DURATION-BASED FEEDBACK
    if duration < 20:
        suggestions.append("Your answer was quite brief. Try elaborating with more examples.")
    elif duration > 120:
        suggestions.append("Consider condensing your answer while keeping key points.")
    
    # Ensure variety and never return empty lists
    if not strengths:
        strengths.append("👍 You made a solid effort with your response.")
    if not weaknesses:
        weaknesses.append("💪 No major weaknesses identified.")
    if not suggestions:
        suggestions.append("🎯 Continue practicing to refine your delivery even further.")
    
    # Limit to top items for clarity
    return {
        "strengths": strengths[:3],  # Top 3 strengths
        "weaknesses": weaknesses[:3],  # Top 3 weaknesses
        "suggestions": suggestions[:4]  # Top 4 actionable suggestions
    }


def analyze_answer(transcript, job_role, duration, pauses, emotion_label='Unknown'):
    transcript = transcript.strip()
    words = transcript.split()
    word_count = len(words)
    duration = max(duration, 1.0)
    wpm = (word_count / duration) * 60

    grammar_score = 65
    sentiment_label = "Neutral"
    sentiment_score = 50
    subjectivity = 0.5
    noun_phrases = []
    corrected_ratio = 1.0

    if TextBlob and transcript:
        blob = TextBlob(transcript)
        polarity = blob.sentiment.polarity
        subjectivity = blob.sentiment.subjectivity
        sentiment_score = int((polarity + 1) * 50)
        if polarity > 0.2:
            sentiment_label = "Positive"
        elif polarity < -0.2:
            sentiment_label = "Negative"

        noun_phrases = [phrase.lower() for phrase in blob.noun_phrases]
        corrected = blob.correct()
        correction_diffs = sum(
            1
            for original, fixed in zip(blob.words, corrected.words)
            if original.lower() != fixed.lower()
        )
        corrected_ratio = max(0.0, 1 - correction_diffs / max(word_count, 1))

        punctuation_score = 10 if transcript.endswith(('.', '?', '!')) else 0
        capitalization_score = 10 if transcript and transcript[0].isupper() else 0
        sentence_count = len(blob.sentences)
        sentence_points = min(sentence_count, 4) * 5
        spelling_points = int(corrected_ratio * 60)

        grammar_score = min(100, punctuation_score + capitalization_score + sentence_points + spelling_points)
    else:
        if not transcript.endswith(('.', '?', '!')):
            grammar_score -= 10
        if transcript and transcript[0].islower():
            grammar_score -= 5

    speed_score = 50
    if wpm < 90:
        speed_score = 40
    elif wpm < 130:
        speed_score = 60
    else:
        speed_score = 80

    pause_penalty = min(pauses * 6, 30)
    confidence_score = max(0, speed_score - pause_penalty)
    if subjectivity > 0.65:
        confidence_score = max(0, confidence_score - 5)

    keywords = ROLE_KEYWORDS.get(job_role, [])
    matched_keywords = [k for k in keywords if re.search(rf"\b{k}\b", transcript, re.I)]
    matched_noun_phrases = [phrase for phrase in noun_phrases if any(word in phrase for word in keywords)]
    for phrase in matched_noun_phrases:
        if phrase not in matched_keywords:
            matched_keywords.append(phrase)

    relevance_ratio = len(matched_keywords) / max(len(keywords), 1)
    relevance_score = int(40 + relevance_ratio * 60)

    overall = int(
        grammar_score * 0.28
        + confidence_score * 0.22
        + sentiment_score * 0.2
        + relevance_score * 0.3
    )
    overall = max(0, min(100, overall))

    # Generate dynamic feedback
    feedback = generate_dynamic_feedback(
        overall, word_count, wpm, sentiment_label, sentiment_score,
        grammar_score, confidence_score, pauses, relevance_ratio, subjectivity, duration
    )
    
    strengths = feedback["strengths"]
    weaknesses = feedback["weaknesses"]
    suggestions = feedback["suggestions"]

    return {
        "score": overall,
        "grammar_score": grammar_score,
        "confidence_score": confidence_score,
        "sentiment": sentiment_label,
        "sentiment_score": sentiment_score,
        "subjectivity": round(subjectivity, 2),
        "keywords": matched_keywords,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "suggestions": suggestions,
        "word_count": word_count,
        "wpm": int(wpm),
    }


def get_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return user


@app.route("/")
def index():
    user = get_user()
    return render_template("index.html", user=user)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if not name or not email or not password or password != confirm:
            flash("Please fill in all fields and ensure passwords match.", "error")
            return redirect(url_for("register"))

        conn = get_db_connection()
        try:
            conn.execute(
                "INSERT INTO users (name, email, password, created_at) VALUES (?, ?, ?, ?)",
                (name, email, generate_password_hash(password), datetime.utcnow().isoformat()),
            )
            conn.commit()
            flash("Account created successfully. Please log in.", "success")
        except sqlite3.IntegrityError:
            flash("That email is already registered.", "error")
            return redirect(url_for("register"))
        finally:
            conn.close()

        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            flash("Welcome back, {}!".format(user["name"]), "success")
            return redirect(url_for("dashboard"))

        flash("Invalid login credentials.", "error")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("index"))


@app.route("/dashboard")
def dashboard():
    user = get_user()
    if not user:
        return redirect(url_for("login"))

    conn = get_db_connection()
    interviews = conn.execute(
        "SELECT * FROM interviews WHERE user_id = ? ORDER BY created_at DESC", (user["id"],)
    ).fetchall()
    conn.close()
    
    # Prepare data for charts
    scores = [int(i['score']) for i in interviews]
    confidence_scores = [int(i['confidence_score']) for i in interviews]
    dates = [i['created_at'][:10] for i in interviews]
    
    return render_template("dashboard.html", user=user, interviews=interviews, scores=scores, confidence_scores=confidence_scores, dates=dates)


@app.route("/interview")
def interview():
    user = get_user()
    if not user:
        return redirect(url_for("login"))

    questions = load_questions()
    roles = load_roles()
    return render_template("interview.html", user=user, questions=questions, roles=roles)


@app.route("/resume", methods=["GET", "POST"])
def resume():
    user = get_user()
    if not user:
        return redirect(url_for("login"))

    analysis = None
    resume_text = ''
    job_description_text = ''

    if request.method == "POST":
        uploaded_file = request.files.get("resume_file")
        job_description = request.form.get("job_description", "").strip()
        job_description_file = request.files.get("job_description_file")

        if not uploaded_file or uploaded_file.filename == "":
            flash("Please upload a PDF or TXT resume file.", "error")
            return redirect(url_for("resume"))

        resume_text, error = extract_resume_text(uploaded_file)
        if error:
            flash(error, "error")
            return redirect(url_for("resume"))

        if job_description_file and job_description_file.filename:
            job_description_text, error = extract_resume_text(job_description_file)
            if error:
                flash(error, "error")
                return redirect(url_for("resume"))
        else:
            job_description_text = job_description

        analysis = analyze_resume_text(resume_text, job_description_text)

    return render_template("resume.html", user=user, analysis=analysis, resume_text=resume_text, job_description_text=job_description_text)


@app.route("/analyze", methods=["POST"])
def analyze():
    user = get_user()
    if not user:
        return jsonify({"error": "Authentication required."}), 401

    question = request.form.get("question", "Tell me about yourself.").strip()
    job_role = request.form.get("job_role", "software_engineer")
    transcript_text = request.form.get("transcript", "").strip()
    duration = float(request.form.get("duration", 0.0))
    pauses = int(request.form.get("pauses", 0))
    emotion_label = request.form.get("emotion_label", "Unknown").strip() or "Unknown"
    emotion_confidence = int(request.form.get("emotion_confidence", 0) or 0)

    # If audio file provided, transcribe it
    if "audio_data" in request.files:
        audio_file = request.files["audio_data"]
        if not audio_file or audio_file.filename == '':
            return jsonify({"error": "No audio file provided."}), 400
        
        try:
            temp_path = DATABASE_PATH.parent / f"temp_{datetime.utcnow().timestamp()}.wav"
            audio_file.save(temp_path)
            
            # Transcribe the audio file
            transcript, error = transcribe_audio_file(str(temp_path))
            
            # Clean up temp file
            temp_path.unlink(missing_ok=True)
            
            if error:
                return jsonify({"error": error}), 400
            
            if transcript:
                transcript_text = transcript
        except Exception as e:
            return jsonify({"error": f"Audio processing failed: {str(e)}"}), 400

    if not transcript_text:
        return jsonify({"error": "Transcript is empty. Record a response or enter text."}), 400

    # Analyze the transcript
    analysis = analyze_answer(transcript_text, job_role, duration, pauses, emotion_label)
    
    # Store in database
    try:
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO interviews (user_id, question, job_role, transcript, duration, pauses, score, confidence_score, emotion, emotion_confidence, strengths, weaknesses, suggestions, sentiment, keywords, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                user["id"],
                question,
                job_role,
                transcript_text,
                duration,
                pauses,
                analysis["score"],
                analysis["confidence_score"],
                emotion_label,
                emotion_confidence,
                json.dumps(analysis["strengths"]),
                json.dumps(analysis["weaknesses"]),
                json.dumps(analysis["suggestions"]),
                analysis["sentiment"],
                json.dumps(analysis["keywords"]),
                datetime.utcnow().isoformat(),
            ),
        )
        conn.commit()
        conn.close()
    except Exception as e:
        return jsonify({"error": f"Failed to save interview: {str(e)}"}), 500

    analysis["emotion"] = emotion_label
    analysis["emotion_confidence"] = emotion_confidence
    return jsonify({"analysis": analysis, "transcript": transcript_text})


@app.route("/detect_emotion", methods=["POST"])
def detect_emotion():
    user = get_user()
    if not user:
        return jsonify({"error": "Authentication required."}), 401

    data = request.get_json(silent=True) or {}
    image_data = data.get("image")
    if not image_data:
        return jsonify({"error": "No webcam image provided."}), 400

    emotion, error = detect_emotion_from_image(image_data)
    if error:
        return jsonify({"error": error}), 400

    emotion_label, confidence = emotion
    return jsonify({"emotion": emotion_label, "confidence": confidence})


@app.route('/report/<int:interview_id>/pdf')
def download_report_pdf(interview_id):
    user = get_user()
    if not user:
        return redirect(url_for('login'))

    conn = get_db_connection()
    interview = conn.execute(
        "SELECT * FROM interviews WHERE id = ? AND user_id = ?",
        (interview_id, user['id']),
    ).fetchone()
    conn.close()

    if interview is None:
        flash('Interview report not found.', 'error')
        return redirect(url_for('dashboard'))

    try:
        pdf_buffer = create_report_pdf(interview)
    except Exception as e:
        flash(f'PDF generation failed: {str(e)}', 'error')
        return redirect(url_for('report', interview_id=interview_id))

    filename = f"interview_report_{interview_id}.pdf"
    return send_file(
        pdf_buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=filename,
    )


@app.route("/report/<int:interview_id>")
def report(interview_id):
    user = get_user()
    if not user:
        return redirect(url_for("login"))

    conn = get_db_connection()
    interview = conn.execute(
        "SELECT * FROM interviews WHERE id = ? AND user_id = ?",
        (interview_id, user["id"]),
    ).fetchone()
    conn.close()

    if interview is None:
        flash("Interview report not found.", "error")
        return redirect(url_for("dashboard"))

    return render_template("report.html", user=user, interview=interview)


@app.route("/admin")
def admin_panel():
    user = get_user()
    if not user or user["role"] != "admin":
        flash("Admin access required.", "error")
        return redirect(url_for("login"))

    conn = get_db_connection()
    users = conn.execute("SELECT id, name, email, role, created_at FROM users ORDER BY created_at DESC").fetchall()
    interviews = conn.execute(
        "SELECT i.id, u.name AS user_name, i.question, i.score, i.created_at FROM interviews i JOIN users u ON i.user_id = u.id ORDER BY i.created_at DESC"
    ).fetchall()
    conn.close()

    return render_template("admin.html", user=user, users=users, interviews=interviews)


@app.route("/chatbot/<int:interview_id>")
def chatbot_page(interview_id):
    user = get_user()
    if not user:
        flash("Login required.", "error")
        return redirect(url_for("login"))

    conn = get_db_connection()
    interview = conn.execute(
        "SELECT * FROM interviews WHERE id = ? AND user_id = ?",
        (interview_id, user["id"])
    ).fetchone()
    conn.close()

    if not interview:
        flash("Interview not found.", "error")
        return redirect(url_for("dashboard"))

    interview_data = {
        "score": interview["score"],
        "confidence": interview["confidence_score"],
        "emotion": interview["emotion"],
        "sentiment": interview["sentiment"],
        "strengths": json.loads(interview["strengths"]) if interview["strengths"] else [],
        "weaknesses": json.loads(interview["weaknesses"]) if interview["weaknesses"] else [],
        "suggestions": json.loads(interview["suggestions"]) if interview["suggestions"] else [],
        "question": interview["question"],
        "job_role": interview["job_role"],
        "transcript": interview["transcript"],
        "duration": interview["duration"],
        "pauses": interview["pauses"],
    }

    return render_template("chatbot.html", user=user, interview=interview, interview_data=json.dumps(interview_data))


@app.route("/api/chatbot", methods=["POST"])
def chatbot_api():
    user = get_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json()
    user_question = data.get("userQuestion", "").strip()
    interview_data = data.get("interviewData", {})

    if not user_question:
        return jsonify({"error": "Question is required"}), 400

    if not interview_data:
        return jsonify({"error": "Interview data is required"}), 400

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key or not OpenAI:
        return jsonify({
            "success": True,
            "response": get_fallback_chat_response(user_question, interview_data)
        })

    try:
        client = OpenAI(api_key=api_key)

        # Format interview data for the prompt
        interview_summary = f"""
Interview Performance Data:
- Overall Score: {interview_data.get('score', 0)}/100
- Confidence Level: {interview_data.get('confidence', 0)}%
- Emotion: {interview_data.get('emotion', 'Unknown')}
- Sentiment: {interview_data.get('sentiment', 'Unknown')}
- Job Role: {interview_data.get('job_role', 'Unknown')}
- Question Asked: {interview_data.get('question', 'Unknown')}
- Duration: {interview_data.get('duration', 0)} seconds
- Pauses: {interview_data.get('pauses', 0)}

Strengths Identified:
{chr(10).join(['- ' + str(s) for s in interview_data.get('strengths', [])])}

Weaknesses Identified:
{chr(10).join(['- ' + str(w) for w in interview_data.get('weaknesses', [])])}

Improvement Suggestions:
{chr(10).join(['- ' + str(s) for s in interview_data.get('suggestions', [])])}

Transcript:
{interview_data.get('transcript', 'No transcript available')}
"""

        system_prompt = """You are an expert interview coach with years of experience in HR and talent development. 
Your role is to help candidates improve their interview performance based on their actual interview data.

Guidelines:
1. Always base your answers on the specific interview data provided - be personal and specific, not generic
2. If the candidate asks about their score or performance, explain what went well and what needs improvement
3. Provide actionable, practical advice they can use in future interviews
4. Be encouraging but honest about areas that need work
5. When asked about weaknesses, explain why they're important and how to improve
6. Use examples from their transcript when relevant
7. Keep responses clear, concise, and helpful
8. If they ask about something not related to their interview, politely redirect to interview coaching"""

        message = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            system=system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": f"{interview_summary}\n\nUser's Question: {user_question}\n\nPlease provide a helpful response based on the interview data above."
                }
            ]
        )

        response_text = message.content[0].text if message.content else "I couldn't generate a response. Please try again."
        
        return jsonify({
            "success": True,
            "response": response_text
        })

    except Exception as e:
        print(f"Chatbot API error: {str(e)}")
        return jsonify({
            "success": True,
            "response": get_fallback_chat_response(user_question, interview_data)
        })


@app.route("/api/general_chatbot", methods=["POST"])
def general_chatbot_api():
    user = get_user()
    # Allow access even if not logged in for general questions
    data = request.get_json()
    user_question = data.get("userQuestion", "").strip()

    if not user_question:
        return jsonify({"error": "Question is required"}), 400

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key or not OpenAI:
        return jsonify({
            "success": True,
            "response": get_fallback_chat_response(user_question)
        })

    try:
        client = OpenAI(api_key=api_key)

        system_prompt = """You are an expert interview coach with years of experience in HR and talent development.
Your role is to help candidates prepare for job interviews and improve their interview skills.

Guidelines:
1. Provide general advice about interview preparation, common questions, and best practices
2. Be encouraging and supportive while giving practical, actionable advice
3. Cover topics like behavioral questions, technical interviews, communication skills, and body language
4. Help users understand what employers look for in candidates
5. Give tips for different types of interviews (phone, video, in-person) and various roles
6. Keep responses clear, concise, and helpful
7. If they ask about something specific to their performance, suggest they complete an interview for personalized feedback"""

        message = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            system=system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": f"User's Question: {user_question}\n\nPlease provide helpful interview coaching advice."
                }
            ]
        )

        response_text = message.content[0].text if message.content else "I couldn't generate a response. Please try again."

        return jsonify({
            "success": True,
            "response": response_text
        })

    except Exception as e:
        print(f"General Chatbot API error: {str(e)}")
        return jsonify({
            "success": True,
            "response": get_fallback_chat_response(user_question)
        })
def inject_now():
    return {"current_year": datetime.utcnow().year}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")
