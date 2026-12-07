
import os
import json
import re
import time
import sqlite3
import tomllib

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)
from google import genai


# --------------------------------------------------
# FLASK CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)
app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    "development-secret-change-this"
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "quiz_history.db")

QUIZ_DURATION = 30 * 60
MODEL_NAME = "gemini-3.5-flash-lite"


# --------------------------------------------------
# GEMINI API CONFIGURATION
# --------------------------------------------------

def get_gemini_client():

    secrets_path = os.path.join(
        BASE_DIR,
        ".streamlit",
        "secrets.toml"
    )

    if not os.path.exists(secrets_path):
        raise FileNotFoundError(
            "Gemini API key file was not found."
        )

    with open(secrets_path, "rb") as file:
        secrets = tomllib.load(file)

    api_key = secrets.get("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing.")

    return genai.Client(api_key=api_key)


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_db_connection():

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    return connection


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def init_db():

    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            questions TEXT NOT NULL,
            answers TEXT,
            score INTEGER DEFAULT 0,
            total_questions INTEGER NOT NULL,
            status TEXT DEFAULT 'ready',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            started_at INTEGER,
            deadline INTEGER
        )
    """)

    connection.commit()
    connection.close()


# --------------------------------------------------
# GEMINI QUIZ GENERATION
# --------------------------------------------------

def generate_questions(topic, num_questions, difficulty):

    client = get_gemini_client()

    prompt = f"""
    Create {num_questions} multiple-choice quiz questions.

    Topic: {topic}
    Difficulty: {difficulty}

    Requirements:
    1. Every question must have exactly four options.
    2. Options must be labelled A, B, C and D.
    3. Only one option must be correct.
    4. Provide a short explanation for every answer.
    5. Return valid JSON only.
    6. Do not include Markdown formatting.

    Use this exact JSON structure:

    {{
        "questions": [
            {{
                "question": "Question text",
                "options": {{
                    "A": "Option A",
                    "B": "Option B",
                    "C": "Option C",
                    "D": "Option D"
                }},
                "answer": "A",
                "explanation": "Explanation"
            }}
        ]
    }}

    Generate exactly {num_questions} questions.
    """

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    response_text = response.text.strip()

    # Remove Markdown code fences if Gemini includes them.
    response_text = re.sub(
        r"^```(?:json)?\s*",
        "",
        response_text,
        flags=re.IGNORECASE
    )

    response_text = re.sub(
        r"\s*```$",
        "",
        response_text
    )

    data = json.loads(response_text)

    questions = data.get("questions", [])

    if len(questions) != num_questions:
        raise ValueError(
            f"Gemini generated {len(questions)} questions instead of {num_questions}."
        )

    cleaned_questions = []

    for question in questions:

        options = question.get("options", {})

        if isinstance(options, list):
            if len(options) != 4:
                raise ValueError("A question must have exactly four options.")

            options = {
                "A": options[0],
                "B": options[1],
                "C": options[2],
                "D": options[3]
            }

        answer = str(question.get("answer", "")).strip().upper()

        if (
            not question.get("question")
            or not isinstance(options, dict)
            or any(letter not in options for letter in ["A", "B", "C", "D"])
            or answer not in ["A", "B", "C", "D"]
        ):
            raise ValueError("Gemini returned an invalid question format.")

        cleaned_questions.append({
            "question": question["question"],
            "options": {
                "A": options["A"],
                "B": options["B"],
                "C": options["C"],
                "D": options["D"]
            },
            "answer": answer,
            "explanation": question.get(
                "explanation",
                "No explanation provided."
            )
        })

    return cleaned_questions


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():

    return render_template("index.html")


# --------------------------------------------------
# QUIZ HISTORY PAGE
# --------------------------------------------------

@app.route("/history")
def history():

    connection = get_db_connection()

    attempts = connection.execute("""
        SELECT *
        FROM attempts
        ORDER BY id DESC
    """).fetchall()

    connection.close()

    return render_template(
        "history.html",
        attempts=attempts
    )


# --------------------------------------------------
# GENERATE QUIZ
# --------------------------------------------------

@app.route("/generate", methods=["POST"])
def generate():

    topic = request.form.get("topic", "").strip()
    difficulty = request.form.get("difficulty", "Medium")

    try:
        num_questions = int(
            request.form.get("num_questions", 5)
        )
    except ValueError:
        flash("Please select a valid number of questions.")
        return redirect(url_for("home"))

    if not topic:
        flash("Please enter a quiz topic.")
        return redirect(url_for("home"))

    if num_questions not in [5, 10, 15, 20]:
        flash("Please select a valid number of questions.")
        return redirect(url_for("home"))

    if difficulty not in ["Easy", "Medium", "Hard"]:
        flash("Please select a valid difficulty.")
        return redirect(url_for("home"))

    try:

        questions = generate_questions(
            topic,
            num_questions,
            difficulty
        )

        connection = get_db_connection()

        cursor = connection.execute("""
            INSERT INTO attempts (
                topic,
                difficulty,
                questions,
                answers,
                score,
                total_questions,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            topic,
            difficulty,
            json.dumps(questions),
            json.dumps({}),
            0,
            num_questions,
            "ready"
        ))

        attempt_id = cursor.lastrowid

        connection.commit()
        connection.close()

        session["attempt_id"] = attempt_id

        return redirect(
            url_for("quiz", attempt_id=attempt_id)
        )

    except Exception as error:

        print("QUIZ GENERATION ERROR:", error)

        flash(
            "Unable to generate the quiz. Please try again."
        )

        return redirect(url_for("home"))


# --------------------------------------------------
# QUIZ PAGE
# --------------------------------------------------

@app.route("/quiz/<int:attempt_id>")
def quiz(attempt_id):

    connection = get_db_connection()

    attempt = connection.execute(
        "SELECT * FROM attempts WHERE id = ?",
        (attempt_id,)
    ).fetchone()

    connection.close()

    if attempt is None:
        return "Quiz not found.", 404

    if attempt["status"] == "submitted":
        return redirect(
            url_for("results", attempt_id=attempt_id)
        )

    questions = json.loads(attempt["questions"])

    remaining_seconds = QUIZ_DURATION

    if attempt["status"] == "started":

        remaining_seconds = max(
            0,
            int(attempt["deadline"]) - int(time.time())
        )

        if remaining_seconds <= 0:
            return redirect(
                url_for("submit_quiz", attempt_id=attempt_id)
            )

    return render_template(
        "quiz.html",
        attempt=attempt,
        questions=questions,
        remaining_seconds=remaining_seconds
    )


# --------------------------------------------------
# START QUIZ BUTTON
# --------------------------------------------------

@app.route("/start/<int:attempt_id>", methods=["POST"])
def start_quiz(attempt_id):

    connection = get_db_connection()

    attempt = connection.execute(
        "SELECT * FROM attempts WHERE id = ?",
        (attempt_id,)
    ).fetchone()

    if attempt is None:
        connection.close()
        return "Quiz not found.", 404

    if attempt["status"] == "ready":

        current_time = int(time.time())

        deadline = current_time + QUIZ_DURATION

        connection.execute("""
            UPDATE attempts
            SET status = ?,
                started_at = ?,
                deadline = ?
            WHERE id = ?
        """, (
            "started",
            current_time,
            deadline,
            attempt_id
        ))

        connection.commit()

    connection.close()

    return redirect(
        url_for("quiz", attempt_id=attempt_id)
    )


# --------------------------------------------------
# SUBMIT QUIZ
# --------------------------------------------------

@app.route(
    "/submit/<int:attempt_id>",
    methods=["POST", "GET"]
)
def submit_quiz(attempt_id):

    connection = get_db_connection()

    attempt = connection.execute(
        "SELECT * FROM attempts WHERE id = ?",
        (attempt_id,)
    ).fetchone()

    if attempt is None:
        connection.close()
        return "Quiz not found.", 404

    if attempt["status"] == "submitted":

        connection.close()

        return redirect(
            url_for("results", attempt_id=attempt_id)
        )

    if attempt["status"] != "started":

        connection.close()

        return redirect(
            url_for("quiz", attempt_id=attempt_id)
        )

    questions = json.loads(attempt["questions"])

    submitted_answers = {}

    current_time = int(time.time())

    deadline = attempt["deadline"]

    # Accept answers only if submitted before the deadline.
    if request.method == "POST" and current_time <= deadline:

        for index in range(len(questions)):

            answer = request.form.get(
                f"question_{index}",
                ""
            ).strip().upper()

            if answer in ["A", "B", "C", "D"]:
                submitted_answers[str(index)] = answer

    score = 0

    for index, question in enumerate(questions):

        user_answer = submitted_answers.get(
            str(index),
            ""
        )

        if user_answer == question["answer"]:
            score += 1

    connection.execute("""
        UPDATE attempts
        SET answers = ?,
            score = ?,
            status = ?
        WHERE id = ?
    """, (
        json.dumps(submitted_answers),
        score,
        "submitted",
        attempt_id
    ))

    connection.commit()
    connection.close()

    return redirect(
        url_for("results", attempt_id=attempt_id)
    )


# --------------------------------------------------
# RESULTS PAGE
# --------------------------------------------------

@app.route("/results/<int:attempt_id>")
def results(attempt_id):

    connection = get_db_connection()

    attempt = connection.execute(
        "SELECT * FROM attempts WHERE id = ?",
        (attempt_id,)
    ).fetchone()

    connection.close()

    if attempt is None:
        return "Quiz not found.", 404

    if attempt["status"] != "submitted":
        return redirect(
            url_for("quiz", attempt_id=attempt_id)
        )

    questions = json.loads(attempt["questions"])

    answers = json.loads(
        attempt["answers"] or "{}"
    )

    review = []

    for index, question in enumerate(questions):

        user_answer = answers.get(
            str(index),
            ""
        )

        correct_answer = question["answer"]

        review.append({
            "question": question["question"],
            "options": question["options"],
            "user_answer": user_answer,
            "correct_answer": correct_answer,
            "explanation": question["explanation"],
            "is_correct": user_answer == correct_answer
        })

    total_questions = len(questions)

    score = attempt["score"]

    percentage = (
        round((score / total_questions) * 100)
        if total_questions > 0
        else 0
    )

    return render_template(
        "results.html",
        attempt=attempt,
        review=review,
        score=score,
        total_questions=total_questions,
        percentage=percentage
    )


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    init_db()

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )
