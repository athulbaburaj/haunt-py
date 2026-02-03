import requests
import logging
from typing import Dict, Optional, Any

logger = logging.getLogger(__name__)

class ValorantAPIClient:
    """
    Client for the unofficial Valorant API (valorant-api.com).
    Used to fetch static data like agent images, roles, and descriptions.
    """
    
    BASE_URL = "https://valorant-api.com/v1"
    _agents_cache: Optional[Dict[str, Any]] = None
    
    def __init__(self):
        pass
    
    def get_all_agents(self) -> Dict[str, Any]:
        """
        Fetch all agents from the API and cache them.
        Returns a dictionary mapping Agent Name -> Agent Data.
        """
        if ValorantAPIClient._agents_cache:
            return ValorantAPIClient._agents_cache

        try:
            logger.info("Fetching agent data from valorant-api.com...")
            response = requests.get(f"{self.BASE_URL}/agents", params={"isPlayableCharacter": "true"})
            response.raise_for_status()
            data = response.json()
            
            agents_map = {}
            for agent in data.get("data", []):
                name = agent.get("displayName")
                if name:
                    # Normalized mapping
                    agents_map[name] = {
                        "uuid": agent.get("uuid"),
                        "displayName": name,
                        "description": agent.get("description"),
                        "displayIcon": agent.get("displayIcon"),
                        "displayIconSmall": agent.get("displayIconSmall"),
                        "bustPortrait": agent.get("bustPortrait"),
                        "fullPortrait": agent.get("fullPortrait"),
                        "role": {
                            "displayName": agent.get("role", {}).get("displayName"),
                            "displayIcon": agent.get("role", {}).get("displayIcon"),
                        } if agent.get("role") else None,
                        "abilities": agent.get("abilities", [])
                    }
            
            ValorantAPIClient._agents_cache = agents_map
            logger.info(f"Successfully cached {len(agents_map)} agents.")
            return agents_map
            
        except Exception as e:
            logger.error(f"Failed to fetch agent data: {e}")
            return {}

    def get_agent_details(self, agent_name: str) -> Optional[Dict[str, Any]]:
        """
        Get details for a specific agent by name.
        """
        agents = self.get_all_agents()
        # Handle case-insensitive lookup
        for name, data in agents.items():
            if name.lower() == agent_name.lower():
                return data
        
        # Handle specialized names (e.g. KAY/O)
        if agent_name.lower() == "kay/o" or agent_name.lower() == "kayo":
            return agents.get("KAY/O")
            
        return None
