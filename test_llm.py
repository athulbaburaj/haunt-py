import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")
print(f"API Key present: {bool(api_key)}")

url = "https://openrouter.ai/api/v1/chat/completions"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json",
    "HTTP-Referer": "https://valoscout.app",
    "X-Title": "Valorant Scout"
}
payload = {
    "model": "liquid/lfm-2.5-1.2b-thinking:free", # Try free model
    "messages": [{"role": "user", "content": "Test"}],
}

print(f"Testing URL: {url}")
try:
    response = requests.post(url, headers=headers, json=payload, timeout=10)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
