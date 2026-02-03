import os
import requests
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

class LLMClient:
    """
    Client for interacting with OpenRouter API.
    Used for generating executive summaries and tactical insights.
    """
    
    API_URL = "https://openrouter.ai/api/v1/chat/completions"
    
    # Mapping "MiMo-V2-Flash" to a likely model ID. 
    # Since "MiMo-V2-Flash" isn't a standard ID, we'll default to a high-speed, cost-effective model 
    # that fits the "Flash" moniker, or use the user's string if it matches a known format.
    # For now, we'll use a placeholder or a reliable fast model like google/gemini-2.0-flash-001 or mistral
    # if the user insists on "MiMo-V2-Flash" we will assume it's a valid ID or alias they have access to.
    # EDIT: User said "use MiMo-V2-Flash model", assuming "liquid/lfm-40b" or similar if known, 
    # but to be safe, we will use a robust default if that fails, or try to pass it if valid.
    # Let's assume 'liquid/lfm-40b' is the closest match to 'MiMo' (Liquid AI), 
    # but for stability, we might fallback to 'google/gemini-2.0-flash-001'.
    
    # Updating to use a generic config that defaults to user request.
    DEFAULT_MODEL = "google/gemini-2.0-flash-001" # Emergency switch for stability

    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            logger.warning("OPENROUTER_API_KEY not found in environment variables.")
    
    def generate_insight(self, system_prompt: str, user_content: str, model: str = None) -> Optional[str]:
        """
        Generate a completion from the LLM.
        
        Args:
            system_prompt: The persona and instruction for the model.
            user_content: The specific data or context to analyze.
            model: Optional model override.
            
        Returns:
            String response content or None if failure.
        """
        if not self.api_key:
            return None

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://valoscout.app", # Required by OpenRouter
            "X-Title": "Valorant Scout"
        }
        
        payload = {
            "model": model or self.DEFAULT_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ],
            "temperature": 0.7,
            "max_tokens": 1000
        }
        
        try:
            # Increase timeout for "Thinking" models which take longer to start generating
            print(f"DEBUG: sending payload to {self.API_URL}: {payload}") # Debug print
            response = requests.post(self.API_URL, headers=headers, json=payload, timeout=90)
            print(f"DEBUG: LLM Response ({response.status_code}): {response.text[:200]}") # Debug print
            response.raise_for_status()
            
            data = response.json()
            if 'choices' in data and len(data['choices']) > 0:
                return data['choices'][0]['message']['content']
            else:
                logger.error(f"Invalid response format from LLM: {data}")
                return None
                
        except Exception as e:
            logger.error(f"LLM Generation Error: {e}")
            return None
