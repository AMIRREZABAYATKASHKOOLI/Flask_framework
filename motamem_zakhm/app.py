from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash, send_from_directory)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os
from questions import questions
import random

# Initialize Flask app
app = Flask(__name__)
app.secret_key = "os.urandom(24)"  # Random secret key for safe session management
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'  # SQLite database path
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  # Disable unnecessary overhead

# Initialize SQLAlchemy with the app
db = SQLAlchemy(app)


# -------------------- Database Model --------------------
class User(db.Model):
    """User model for authentication and profile data"""
    id = db.Column(db.Integer, primary_key=True)  # Primary Key
    username = db.Column(db.String(50), nullable=False, unique=True)  # Unique username
    password = db.Column(db.String(200), nullable=False)  # Hashed password
    tel = db.Column(db.String(11), nullable=False, unique=True)  # Unique phone number
    score = db.Column(db.Integer, nullable=True)  # For user last score


# -------------------- Routes --------------------

# Home route
@app.route('/')
def home():
    # Get username from session
    username = session.get('username')
    user = None
    if username:
        # Fetch user info if session exists
        user = User.query.filter_by(username=username).first()
        if not user:
            # Debug/logging in case user not found
            flash(f"User not found: {username}")
    return render_template('home.html', username=username, user=user)


# Sign-in (register) route
@app.route('/signin', methods=['GET', 'POST'])
def sign_in():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        tel = request.form.get('tel')

        # Checking username
        if User.query.filter_by(username=username).first():
            flash("نام کاربری تکراری می باشد!", "error")
            return redirect(url_for('sign_in'))

        # Checking existing phone number
        if User.query.filter_by(tel=tel).first():
            flash('شماره تماس تکراری می باشد!', 'error')
            return redirect(url_for('sign_in'))

        # Hashed password
        hashed_pass = generate_password_hash(password)

        # Creating new user
        new_user = User(username=username, password=hashed_pass, tel=tel)
        db.session.add(new_user)
        db.session.commit()

        # Manage session
        session['username'] = username

        flash('ثبت نام با موفقیت انجام شد!', 'success')
        return redirect(url_for('home'))

    return render_template('sign-in.html')


# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # Check if user exists
        user = User.query.filter_by(username=username).first()

        # Verify password hash
        if user and check_password_hash(user.password, password):
            session['username'] = username
            flash('ورود با موفقیت انجام شد!', 'success')
            return redirect(url_for('home'))
        else:
            flash("نام کاربری یا رمز عبور اشتباه است!", "error")
            return redirect(url_for("login"))

    return render_template('login.html')


# Profile route
@app.route('/profile/<username>')
def profile(username):
    # Fetch user by username
    user = User.query.filter_by(username=username).first()
    if not user:
        return 404  # User not found → return error
    return render_template('profile.html', user=user)


# Videos route
@app.route('/videos')
def videos():
    return render_template('videos.html')


# Books route
@app.route('/books')
def books():
    return render_template('books.html')


# Exams route
@app.route('/exams', methods=["GET", "POST"])
def exams():
    score = None
    username = session.get('username')
    user = User.query.filter_by(username=username).first() if username else None

    if not user:
        flash('لطفاً ابتدا وارد شوید!', 'error')
        return redirect(url_for('login'))

    if request.method == "POST":
        score = 0
        # Current questions from session
        current_questions = session.get('current_questions', [])
        for q in current_questions:
            user_answer = request.form.get(f"q{q['id']}")
            if user_answer == q["answer"]:
                score += 1

        # Save score in database
        try:
            user.score = score
            db.session.commit()
            db.session.refresh(user)
        except Exception as e:
            db.session.rollback()
            flash('خطایی در ذخیره نمره رخ داد!', 'error')

        return render_template('exams.html', score=score, total=len(current_questions), questions=current_questions,
                               user=user)

    # Random questions for GET
    selected_questions = random.sample(questions, 10)
    # Saving current questions for POST
    session['current_questions'] = selected_questions
    return render_template('exams.html', score=None, total=len(selected_questions), questions=selected_questions,
                           user=user)


# Favicon route
@app.route('/favicon.ico')
def favicon():
    # Serve favicon.ico from static folder
    return send_from_directory(
        os.path.join(app.root_path, 'static'),
        'favicon.ico',
        mimetype='image/vnd.microsoft.icon'
    )


# Custom error handler for 404
@app.errorhandler(404)
def page_not_found(error):
    return render_template("error-404.html"), 404


# Logout route
@app.route('/logout')
def logout():
    # Remove username from session
    session.pop('username', None)
    return redirect(url_for('login'))


# -------------------- Database Initialization --------------------
with app.app_context():
    # Create tables if they don’t exist
    db.create_all()
