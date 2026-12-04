
import os
from dotenv import load_dotenv
from google import genai

load_dotenv(override=True)

api_key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

if not api_key:
    print("API KEY MISSING")
    raise SystemExit(1)

try:
    print("Connecting to Gemini...")

    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model=model,
        contents="Reply only: Gemini connection successful"
    )

    print("SUCCESS!")
    print(response.text)

    client.close()

except Exception as error:
    print("CONNECTION FAILED!")
    print(type(error).__name__)
    print(str(error))
