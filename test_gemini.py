import os
from dotenv import load_dotenv
from google import genai

# Load the API key from .env
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("API key not found. Check your .env file.")
else:
    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents="Reply with: Gemini connection successful!"
        )

        print("SUCCESS! Gemini is connected.")
        print("Gemini response:", response.text)

    except Exception as error:
        print("Gemini connection failed.")
        print("Error:", error)