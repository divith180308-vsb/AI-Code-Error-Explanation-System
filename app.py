
import os
import sqlite3
from datetime import datetime, timezone

from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from google import genai

# Load environment variables
load_dotenv(override=True)

# Flask application
app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 100 * 1024

# Gemini configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

# Database configuration
DATABASE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "history.db"
)


# --------------------------------
# DATABASE CONNECTION
# --------------------------------

def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_database():

    connection = get_db()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            language TEXT NOT NULL,
            code TEXT NOT NULL,
            result TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


# --------------------------------
# GEMINI AI ANALYSIS
# --------------------------------

def analyze_with_gemini(code, language):

    if not GEMINI_API_KEY:
        raise ValueError(
            "Gemini API key is missing. Configure GEMINI_API_KEY."
        )

    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = f"""
You are an expert programming assistant.

Analyze the following {language} program.

USER CODE:
{code}

Provide the response using these sections:

1. ERROR DETECTION
Identify syntax errors, runtime errors, logical errors,
or confirm if no obvious error is found.

2. ERROR LOCATION
Mention the relevant line number if identifiable.

3. SIMPLE EXPLANATION
Explain the problem in beginner-friendly English.

4. REASON
Explain why the error occurs.

5. CORRECTED CODE
Provide the complete corrected code in a code block.

6. STEP-BY-STEP FIX
Explain how to correct the problem.

7. PREVENTION TIPS
Give useful tips to avoid similar errors.

Important:
- Do not execute the submitted code.
- Never assume an error exists if the code appears correct.
- Clearly mention uncertainty when the exact error cannot be determined.
- Preserve the original program's intended functionality.
"""

    try:

        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt
        )

        if not response.text:
            raise ValueError("Gemini returned an empty response.")

        return response.text

    finally:
        client.close()


# --------------------------------
# SAVE HISTORY
# --------------------------------

def save_history(language, code, result):

    connection = get_db()

    created_at = datetime.now(
        timezone.utc
    ).strftime("%Y-%m-%d %H:%M:%S UTC")

    cursor = connection.execute("""
        INSERT INTO history
        (language, code, result, created_at)
        VALUES (?, ?, ?, ?)
    """, (language, code, result, created_at))

    connection.commit()

    record_id = cursor.lastrowid

    connection.close()

    return record_id


# --------------------------------
# HOME PAGE
# --------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# --------------------------------
# ANALYZE CODE API
# --------------------------------

@app.route("/analyze", methods=["POST"])
def analyze():

    try:

        data = request.get_json(silent=True) or {}

        code = data.get("code", "").strip()
        language = data.get("language", "Python").strip()

        if not code:
            return jsonify({
                "success": False,
                "message": "Please enter your code."
            }), 400

        if len(code) > 50000:
            return jsonify({
                "success": False,
                "message": "Code is too long. Maximum 50000 characters."
            }), 400

        if not language:
            return jsonify({
                "success": False,
                "message": "Please select a programming language."
            }), 400

        result = analyze_with_gemini(code, language)

        record_id = save_history(
            language,
            code,
            result
        )

        return jsonify({
            "success": True,
            "result": result,
            "id": record_id
        })

    except Exception as error:

        app.logger.exception("Code analysis failed")

        return jsonify({
            "success": False,
            "message": str(error)
        }), 500


# --------------------------------
# GET ANALYSIS HISTORY
# --------------------------------

@app.route("/history", methods=["GET"])
def get_history():

    connection = get_db()

    records = connection.execute("""
        SELECT id, language, code, result, created_at
        FROM history
        ORDER BY id DESC
    """).fetchall()

    connection.close()

    history = []

    for record in records:

        history.append({
            "id": record["id"],
            "language": record["language"],
            "code": record["code"],
            "result": record["result"],
            "created_at": record["created_at"]
        })

    return jsonify({
        "success": True,
        "history": history
    })


# --------------------------------
# DELETE SINGLE HISTORY
# --------------------------------

@app.route("/history/<int:record_id>", methods=["DELETE"])
def delete_history(record_id):

    connection = get_db()

    cursor = connection.execute(
        "DELETE FROM history WHERE id = ?",
        (record_id,)
    )

    connection.commit()
    connection.close()

    if cursor.rowcount == 0:
        return jsonify({
            "success": False,
            "message": "History record not found."
        }), 404

    return jsonify({
        "success": True,
        "message": "History deleted successfully."
    })


# --------------------------------
# CLEAR ALL HISTORY
# --------------------------------

@app.route("/history/clear", methods=["DELETE"])
def clear_history():

    connection = get_db()

    connection.execute("DELETE FROM history")

    connection.commit()
    connection.close()

    return jsonify({
        "success": True,
        "message": "All history cleared successfully."
    })


# --------------------------------
# HEALTH CHECK
# --------------------------------

@app.route("/health", methods=["GET"])
def health():

    return jsonify({
        "success": True,
        "application": "AI Code Error Explanation System",
        "ai_provider": "Google Gemini",
        "model": GEMINI_MODEL
    })


# --------------------------------
# APPLICATION START
# --------------------------------

init_database()


if __name__ == "__main__":

    port = int(os.environ.get("PORT", 5000))

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )
