
import google.generativeai as genai
import os

# Your key from app.py
GOOGLE_API_KEY = 'AIzaSyDaW7ohaqCfxsaCiIm8XEJ4z-RHwloldcs'

try:
    genai.configure(api_key=GOOGLE_API_KEY)
    print("Fetching available models...")
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(f"- {m.name}")
except Exception as e:
    print(f"Error: {e}")
