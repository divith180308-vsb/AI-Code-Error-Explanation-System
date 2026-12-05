
import os
import sqlite3
from datetime import datetime

from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from google import genai

# Load .env for local development
load_dotenv()

# Flask application
app = Flask(__name__, static_folder=None)

# Gemini settings
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

# Database: Vercel temporary storage
if os.getenv("VERCEL"):
    DATABASE = "/tmp/history.db"
else:
    DATABASE = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "history.db"
    )


# -------------------------------
# DATABASE
# -------------------------------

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


# -------------------------------
# GEMINI AI
# -------------------------------

def analyze_code(code, language):

    if not GEMINI_API_KEY:
        raise ValueError("Gemini API key is not configured.")

    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = f"""
You are an expert programming error explanation assistant.

Analyze this {language} code:

{code}

Give the answer using these headings:

1. Error Detection
2. Error Location
3. Simple Explanation
4. Reason for the Error
5. Complete Corrected Code
6. Step-by-Step Fix
7. Prevention Tips

Use simple English suitable for beginners.

If no obvious error is found, clearly mention that.
Do not execute the submitted code.
Preserve the original program's intended functionality.
"""

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response.")

    return response.text


# -------------------------------
# HOME PAGE
# -------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# -------------------------------
# ANALYZE CODE
# -------------------------------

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
                "message": "Code is too long."
            }), 400

        result = analyze_code(code, language)

        connection = get_db()

        cursor = connection.execute("""
            INSERT INTO history
            (language, code, result, created_at)
            VALUES (?, ?, ?, ?)
        """, (
            language,
            code,
            result,
            datetime.utcnow().isoformat()
        ))

        connection.commit()
        record_id = cursor.lastrowid
        connection.close()

        return jsonify({
            "success": True,
            "result": result,
            "id": record_id
        })

    except Exception as error:

        app.logger.exception("Analysis failed")

        return jsonify({
            "success": False,
            "message": str(error)
        }), 500


# -------------------------------
# GET HISTORY
# -------------------------------

@app.route("/history", methods=["GET"])
def history():

    try:
        connection = get_db()

        records = connection.execute("""
            SELECT * FROM history
            ORDER BY id DESC
        """).fetchall()

        connection.close()

        return jsonify({
            "success": True,
            "history": [
                dict(record) for record in records
            ]
        })

    except Exception:
        app.logger.exception("History loading failed")

        return jsonify({
            "success": False,
            "message": "Unable to load history."
        }), 500


# -------------------------------
# DELETE ONE HISTORY
# -------------------------------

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
            "message": "Record not found."
        }), 404

    return jsonify({
        "success": True,
        "message": "History deleted."
    })


# -------------------------------
# CLEAR ALL HISTORY
# -------------------------------

@app.route("/history/clear", methods=["DELETE"])
def clear_history():

    connection = get_db()

    connection.execute("DELETE FROM history")

    connection.commit()
    connection.close()

    return jsonify({
        "success": True,
        "message": "All history cleared."
    })


# -------------------------------
# HEALTH CHECK
# -------------------------------

@app.route("/health")
def health():

    return jsonify({
        "success": True,
        "message": "AI Code Error Explanation System is running",
        "AI": "Google Gemini"
    })


# Initialize database
init_database()


# Local development only
if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
