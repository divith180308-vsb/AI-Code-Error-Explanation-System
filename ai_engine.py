
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


def explain_code_error(code, language):

    if not API_KEY or API_KEY == "YOUR_API_KEY_HERE":
        raise ValueError(
            "Gemini API key is missing. Configure GEMINI_API_KEY in .env."
        )

    prompt = f"""
You are an expert programming teacher and code debugging assistant.

Analyze the submitted {language} code carefully.

Provide your response in these sections:

1. ERROR STATUS
State whether an obvious error was found.

2. ERROR TYPE
Identify syntax, runtime, logical, or other errors.

3. ERROR LINE NUMBER
Give line numbers only when identifiable. Do not invent them.

4. ERROR EXPLANATION
Explain the problem in simple English.

5. WHY THE ERROR OCCURRED
Explain the root cause.

6. CORRECTED CODE
Provide the complete corrected code in a fenced code block.

7. STEP-BY-STEP SOLUTION
Give numbered correction steps.

8. IMPROVEMENT SUGGESTIONS
Suggest useful improvements.

9. PREVENTION TIPS
Explain how to avoid similar errors.

Rules:
- Preserve the original programming language.
- Do not invent compiler or runtime output.
- Clearly distinguish confirmed errors from possible issues.
- If the code is correct, say that no obvious error was found.
- Never execute the submitted code.
- Explain in beginner-friendly English.

Programming Language:
{language}

Submitted Code:
{code}
"""

    client = None

    try:
        client = genai.Client(api_key=API_KEY)

        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=5000
            )
        )

        result = response.text

        if not result:
            raise RuntimeError("Gemini returned an empty response.")

        return result

    except Exception as error:
        raise RuntimeError(
            "Gemini analysis failed: " + str(error)
        ) from error

    finally:
        if client is not None:
            client.close()
