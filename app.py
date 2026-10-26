import os
import secrets
from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
from dotenv import load_dotenv

from database import (
    init_db,
    create_user,
    authenticate_user,
    get_user_by_id,
    save_generated_paper,
    update_paper_originality,
    get_paper_by_id,
    validate_email
)
from llm_service import (
    get_subjects,
    generate_paper,
    infer_subject_from_topic
)
from plagiarism_service import (
    check_plagiarism,
    ORIGINALITY_THRESHOLDS
)


# Load environment variables
load_dotenv()

app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = os.environ.get('FLASK_SECRET_KEY', secrets.token_hex(32))

# Session Cookie Security Configuration
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    PERMANENT_SESSION_LIFETIME=86400 * 7 # 7 days
)

CORS(app)

# Initialize database
init_db()

@app.route('/')
def index():
    """Render the ResearchGenie SPA."""
    return render_template('index.html')

# ================= AUTHENTICATION API ROUTES ================= #

@app.route('/api/auth/signup', methods=['POST'])
def signup():
    """User registration endpoint with validation & bcrypt password hashing."""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')
    confirm_password = data.get('confirmPassword', '')

    if not username or not email or not password:
        return jsonify({'success': False, 'message': 'All fields are required.'}), 400

    if password != confirm_password:
        return jsonify({'success': False, 'message': 'Passwords do not match.'}), 400

    if len(password) < 6:
        return jsonify({'success': False, 'message': 'Password must be at least 6 characters.'}), 400

    if not validate_email(email):
        return jsonify({'success': False, 'message': 'Please provide a valid email address.'}), 400

    user, error = create_user(username, email, password)
    if error:
        return jsonify({'success': False, 'message': error}), 400

    # Auto-login on registration
    session['user_id'] = user['id']
    session.permanent = True

    return jsonify({
        'success': True,
        'message': 'Account created successfully! Welcome to ResearchGenie.',
        'user': user
    }), 201

@app.route('/api/auth/login', methods=['POST'])
def login():
    """User login endpoint."""
    data = request.get_json() or {}
    identifier = data.get('identifier', '').strip()
    password = data.get('password', '')

    if not identifier or not password:
        return jsonify({'success': False, 'message': 'Please provide both username/email and password.'}), 400

    user, error = authenticate_user(identifier, password)
    if error:
        return jsonify({'success': False, 'message': error}), 401

    session['user_id'] = user['id']
    session.permanent = True

    return jsonify({
        'success': True,
        'message': f'Welcome back, {user["username"]}!',
        'user': user
    })

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    """User logout endpoint."""
    session.pop('user_id', None)
    return jsonify({'success': True, 'message': 'Logged out successfully.'})

@app.route('/api/auth/me', methods=['GET'])
def get_current_user():
    """Get currently logged-in user profile from session."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'authenticated': False, 'user': None})

    user = get_user_by_id(user_id)
    if not user:
        session.pop('user_id', None)
        return jsonify({'authenticated': False, 'user': None})

    return jsonify({
        'authenticated': True,
        'user': user
    })

# ================= CATALOG & PAPER GENERATION ROUTES ================= #

@app.route('/api/subjects', methods=['GET'])
def list_subjects():
    """Return extensible list of subjects and watermark topic suggestions."""
    return jsonify({
        'success': True,
        'subjects': get_subjects()
    })

@app.route('/api/generate-paper', methods=['POST'])
def generate_research_paper():
    """
    POST /api/generate-paper
    Accepts: { author1, author2, subject, topic }
    Returns complete IEEE structured research paper.
    """
    data = request.get_json() or {}
    author1 = data.get('author1', '').strip()
    author2 = data.get('author2', '').strip()
    subject = data.get('subject', '').strip()
    topic = data.get('topic', '').strip()
    author1_institute = (data.get('author1_institute') or '').strip()
    author1_location = (data.get('author1_location') or '').strip()
    author2_institute = (data.get('author2_institute') or '').strip()
    author2_location = (data.get('author2_location') or '').strip()
    author1_email = (data.get('author1_email') or '').strip()
    author2_email = (data.get('author2_email') or '').strip()
    use_ai = data.get('use_ai', True)
    if use_ai is None:
        use_ai = True
    else:
        use_ai = bool(use_ai)

    if not author1:
        author1 = "Primary Author"

    if not subject:
        subject = infer_subject_from_topic(topic)

    if not topic:
        return jsonify({'success': False, 'message': 'Please enter a research topic.'}), 400

    for author_email in (author1_email, author2_email):
        if author_email and not validate_email(author_email):
            return jsonify({'success': False, 'message': 'Please enter a valid author email address.'}), 400

    try:
        paper_data = generate_paper(author1, author2, subject, topic, use_ai=use_ai)
        paper_data['subject'] = subject  # tells the frontend which subject was actually used
                 # Override the auto-generated affiliation / location with user-entered values
        user_author_details = [
            (author1_institute, author1_location, author1_email),
            (author2_institute, author2_location, author2_email),
        ]
        for idx, author in enumerate(paper_data.get('authors', [])):
            if idx < len(user_author_details):
                institute, location, email = user_author_details[idx]
                if institute:
                    author['affiliation'] = institute
                if location:
                    author['city_country'] = location
                if email:
                    author['email'] = email  # blank = no email shown (no made-up addresses)
                    
        # Save to database if user is logged in
        user_id = session.get('user_id')
        saved_paper_id = None
        if user_id:
            import json
            saved_paper_id = save_generated_paper(
                user_id=user_id,
                author1=author1,
                author2=author2,
                subject=subject,
                topic=topic,
                paper_data_json=json.dumps(paper_data)
            )
            if saved_paper_id:
                paper_data['paper_id'] = saved_paper_id

        return jsonify({
            'success': True,
            'paper': paper_data,
            'message': 'Research paper generated successfully in IEEE format.'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to generate paper: {str(e)}'
        }), 500

# ================= PLAGIARISM & ORIGINALITY API ROUTE ================= #

@app.route('/api/check-plagiarism', methods=['POST'])
def check_paper_plagiarism():
    """
    POST /api/check-plagiarism
    Accepts: { paper?: dict, paper_id?: int, paper_text?: str }
    Computes honest originality / similarity score against local database corpus.
    Returns: {
        success: True,
        similarity_score: float,
        originality_score: float,
        status: string ("Accepted" | "Needs Review" | "Rejected"),
        status_level: string ("success" | "warning" | "danger"),
        message: string,
        corpus_size: int,
        thresholds: dict,
        details: dict
    }
    """
    data = request.get_json() or {}
    paper_input = data.get('paper') or data.get('paper_text')
    paper_id = data.get('paper_id')

    # If paper_id is provided but paper_input is missing, load from DB
    if not paper_input and paper_id:
        record = get_paper_by_id(paper_id)
        if record and record.get('paper_data'):
            paper_input = record['paper_data']

    if not paper_input:
        return jsonify({
            'success': False,
            'message': 'Please provide paper content or a valid paper_id to check originality.'
        }), 400

    try:
        result = check_plagiarism(paper_input, paper_id=paper_id)

        # If paper_id is provided, persist originality score in database
        if paper_id:
            update_paper_originality(
                paper_id=int(paper_id),
                similarity_score=result['similarity_score'],
                originality_status=result['status']
            )

        return jsonify({
            'success': True,
            'similarity_score': result['similarity_score'],
            'originality_score': result['originality_score'],
            'status': result['status'],
            'status_level': result['status_level'],
            'message': result['message'],
            'corpus_size': result['corpus_size'],
            'thresholds': ORIGINALITY_THRESHOLDS,
            'details': {
                'matched_paper_id': result['matched_paper_id'],
                'matched_paper_title': result['matched_paper_title'],
                'highest_similarity_segment': result['highest_similarity_segment']
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Originality check failed: {str(e)}'
        }), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f">> ResearchGenie Server running on http://127.0.0.1:{port}")
    app.run(host='0.0.0.0', port=port, debug=True)

