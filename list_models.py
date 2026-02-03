import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")
url = "https://openrouter.ai/api/v1/models"
headers = {"Authorization": f"Bearer {api_key}"}

try:
    response = requests.get(url, headers=headers, timeout=10)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        models = response.json().get('data', [])
        print(f"Found {len(models)} models.")
        # Filter for 'mimo'
        mimo_models = [m['id'] for m in models if 'mimo' in m['id'].lower() or 'flash' in m['id'].lower()]
        print("Matching Models:", mimo_models)
    else:
        print(response.text)
except Exception as e:
    print(f"Error: {e}")
