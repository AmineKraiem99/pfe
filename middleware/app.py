import os
import re
import json
import string
import subprocess
from itertools import chain

from flask import Flask, request
from flask_cors import CORS
from werkzeug.utils import secure_filename

import textract
import nltk
import numpy as np
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from joblib import load
import pickle
import en_core_web_sm
from pydparser import ResumeParser
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ==========================================================
# ============== SIMPLE CONSOLE LOGGING ====================
# ==========================================================
import logging
logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)
logger.info("=== App starting... ===")

# ==========================================================
# ============== SETUP NLP LIBRARIES =======================
# ==========================================================
try:
    nlp = en_core_web_sm.load()
    logger.info("SpaCy model loaded successfully.")
except Exception as e:
    logger.error(f"Failed to load SpaCy model: {e}")

try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('corpora/stopwords')
except LookupError:
    logger.info("Downloading missing NLTK data...")
    nltk.download('punkt')
    nltk.download('stopwords')
    nltk.download('averaged_perceptron_tagger')
    nltk.download('universal_tagset')
    nltk.download('maxent_ne_chunker')
    nltk.download('words')
    logger.info("Finished downloading NLTK data.")

# ==========================================================
# ============== FLASK APP CONFIG ==========================
# ==========================================================
app = Flask(__name__)
cors = CORS(app, supports_credentials=True, resources={r"/*": {"origins": ["http://localhost:5000"]}})

# ==========================================================
# ============== CHECK PDF TOOL ============================
# ==========================================================
try:
    subprocess.run(['pdftotext', '-v'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    logger.info("PDF text extraction tool (pdftotext) found.")
except FileNotFoundError:
    logger.warning("pdftotext not found. You might need poppler-utils installed.")

# ==========================================================
# ============== PATHS AND UPLOADS =========================
# ==========================================================
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'webapp', 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
logger.info(f"Uploads folder ready: {app.config['UPLOAD_FOLDER']}")

# ==========================================================
# ============== LOAD MODEL + VECTORIZER ===================
# ==========================================================
try:
    vectorizer = pickle.load(open("vectorizer.pickle", "rb"))
    model = load('model.joblib')
    logger.info("Model and vectorizer loaded successfully.")
except Exception as e:
    logger.error(f"Failed to load model/vectorizer: {e}")
    vectorizer, model = None, None

labeldict = {
    0: 'Advocate',
    1: 'Arts',
    2: 'Automation Testing',
    3: 'Blockchain',
    4: 'Business Analyst',
    5: 'Civil Engineer',
    6: 'Data Science',
    7: 'Database',
    8: 'DevOps Engineer',
    9: 'DotNet Developer',
    10: 'ETL Developer',
    11: 'Electrical Engineering',
    12: 'HR',
    13: 'Hadoop',
    14: 'Health and fitness',
    15: 'Java Developer',
    16: 'Mechanical Engineer',
    17: 'Network Security Engineer',
    18: 'Operations Manager',
    19: 'PMO',
    20: 'Python Developer',
    21: 'SAP Developer',
    22: 'Sales',
    23: 'Testing',
    24: 'Web Designing'
    }
# ==========================================================
# ============== TEXT CLEANING + PROCESSING ================
# ==========================================================
def cleanResume(resumeText):
    try:
        resumeText = re.sub('http\S+\s*', ' ', resumeText)
        resumeText = re.sub('RT|cc', ' ', resumeText)
        resumeText = re.sub('#\S+', '', resumeText)
        resumeText = re.sub('@\S+', ' ', resumeText)
        resumeText = re.sub('[%s]' % re.escape("""!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~"""), ' ', resumeText)
        resumeText = re.sub(r'[^\x00-\x7f]', r' ', resumeText)
        resumeText = re.sub('\s+', ' ', resumeText)
        return resumeText
    except Exception as e:
        logger.error(f"Error cleaning text: {e}")
        return resumeText

def Preprocessfile(filename):
    logger.info(f"Preprocessing file: {filename}")
    try:
        if filename.lower().endswith(".pdf"):
            text = textract.process(filename).decode('utf-8', errors='ignore')
        else:
            with open(filename, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()

        tokens = word_tokenize(text)
        words = [w.lower() for w in tokens if w.isalpha()]
        stop_words = set(stopwords.words('english'))
        words = [w for w in words if w not in stop_words]
        return " ".join(words)
    except Exception as e:
        logger.error(f"Preprocessfile failed for {filename}: {e}")
        return ""

def predictResume(filename):
    logger.info(f"=== Starting prediction for: {filename} ===")

    if not model or not vectorizer:
        logger.error("Model or vectorizer not loaded.")
        return "Unknown"

    try:
        # Extract and clean text
        raw_text = textract.process(filename).decode('utf-8', errors='ignore')
        logger.info(f"[EXTRACTED TEXT SAMPLE] {raw_text[:500]}...")

        cleaned_text = cleanResume(raw_text)
        logger.info(f"[CLEANED TEXT SAMPLE] {cleaned_text[:500]}...")

        # Vectorize
        text_vector = vectorizer.transform([cleaned_text])
        logger.info(f"[VECTOR SHAPE] {text_vector.shape}")
        logger.info(f"[NONZERO FEATURES] {text_vector.nnz}")

        # Predict
        result = model.predict(text_vector)
        prediction = labeldict.get(result[0], "Unknown")
        logger.info(f"[MODEL RAW OUTPUT] {result}")
        logger.info(f"[PREDICTED LABEL] {prediction}")

        # Optional: Show probabilities (if model supports predict_proba)
        if hasattr(model, "predict_proba"):
            probs = model.predict_proba(text_vector)[0]
            top_labels = sorted(
                zip(model.classes_, probs),
                key=lambda x: x[1],
                reverse=True
            )[:3]
            top_labels_named = [(labeldict.get(lbl, lbl), round(prob * 100, 2)) for lbl, prob in top_labels]
            logger.info(f"[TOP 3 LABELS + CONFIDENCE] {top_labels_named}")

        logger.info(f"=== Finished prediction for: {filename} ===\n")
        return prediction

    except Exception as e:
        logger.error(f"predictResume failed for {filename}: {e}")
        return "Unknown"


def find_score(jobdes, filename, customKeywords):
    logger.info(f"Calculating similarity score for: {filename}")
    try:
        resume = Preprocessfile(filename)
        jobdes = jobdes + ' ' + ' '.join(customKeywords)
        cv = CountVectorizer()
        count_matrix = cv.fit_transform([resume, jobdes])
        matchpercent = cosine_similarity(count_matrix)[0][1] * 100
        return round(matchpercent, 2)
    except Exception as e:
        logger.error(f"find_score failed for {filename}: {e}")
        return 0.0

# ==========================================================
# ============== FLASK ROUTES ==============================
# ==========================================================
@app.route('/process', methods=['POST'])
def show_result():
    data = request.get_json()
    print("[INFO] Received data:", data)

    my_profile = data.get('profile', [])
    user_id = data.get('userId', "")
    resumes = data.get('resumes', [])
    my_tags = data.get('tags', [])
    my_jd = data.get('jd', "")

    print(f"[INFO] Processing for user {user_id} with {len(resumes)} resumes")

    # Filter resumes by predicted type
    filtered_files = []
    for resume in resumes:
        full_path = os.path.join(app.config['UPLOAD_FOLDER'], user_id, resume)
        prediction = predictResume(full_path)
        print(f"[INFO] Prediction for {full_path}: {prediction}")
        if prediction in my_profile:
            filtered_files.append(resume)

    # === FIXED JD HANDLING ===
    # If JD is a file path (PDF), process it like a resume; otherwise, treat it as text.
    if os.path.exists(my_jd) and my_jd.lower().endswith('.pdf'):
        print(f"[INFO] JD is a file: {my_jd}")
        jobdes = Preprocessfile(my_jd)
    else:
        print(f"[INFO] JD is plain text: {my_jd}")
        jobdes = cleanResume(my_jd)

    # Process tags
    customKeywords = [tag.strip() for tag in my_tags]
    print(f"[INFO] Custom tags: {customKeywords}")

    # Compute scores
    results = []
    for file in filtered_files:
        full_path = os.path.join(app.config['UPLOAD_FOLDER'], user_id, file)
        score = find_score(jobdes, full_path, customKeywords)
        print(f"[INFO] Score for {file}: {score}")

        user_info = ResumeParser(full_path).get_extracted_data()
        user_info['predicted'] = predictResume(full_path)

        results.append({
            'resumeId': file,
            'score': score,
            'userInfo': user_info
        })
    print(f"this is results:{results} ")
    response_json = json.dumps(results)
    print("[INFO] Finished processing. Returning results.")
    return response_json
@app.route('/')

def hello():
    return "App is running"

if __name__ == '__main__':
    app.run(port=5002, debug=True)
