"""
Valorant Meta Context - Patch 9.12 (Jan 2025)
Provides current S-tier agents, counter matchups, and map tier lists.
"""

from typing import Dict, List

# S-Tier Agents (Patch 9.12 - Jan 2025 Meta)
S_TIER_AGENTS = {
    "Duelist": ["Jett", "Raze", "Neon"],
    "Initiator": ["Sova", "Gekko", "Fade"],
    "Controller": ["Omen", "Clove", "Viper"],
    "Sentinel": ["Cypher", "Killjoy", "Vyse"]
}

# Common Agent Counter Matrix (Matchup-specific)
# Who counters whom and why
AGENT_COUNTERS = {
    "Cypher": [
        {"counter": "Raze", "reason": "Paint Shells and Blast Pack clear trips effortlessly"},
        {"counter": "Sova", "reason": "Shock Bolts and Owl Drone can clear/bypass utility"}
    ],
    "Killjoy": [
        {"counter": "KAY/O", "reason": "NULL/cmd and ZERO/point disable entire setups"},
        {"counter": "Sova", "reason": "Shock Bolts destroy Ult and Turret from safety"}
    ],
    "Neon": [
        {"counter": "Cypher", "reason": "Trapwires are the hardest stop for high-speed entries"},
        {"counter": "KAY/O", "reason": "Suppression removes her speed and slide mobility"}
    ],
    "Jett": [
        {"counter": "KAY/O", "reason": "Suppression prevents Dash escape after aggressive peeks"},
        {"counter": "Breach", "reason": "Fault Line and Flashpoint force her off power positions"}
    ],
    "Omen": [
        {"counter": "Fade", "reason": "Prowlers and Haunt track him through his own smokes"},
        {"counter": "Sova", "reason": "Recon Bolt reveals him if he tries to play inside smokes"}
    ],
    "Viper": [
        {"counter": "Gekko", "reason": "Wingman can plant/defuse while Viper tries to play lineups"},
        {"counter": "Raze", "reason": "Nades force her out of her Pit/smokes"}
    ],
    "Vyse": [
        {"counter": "Sova", "reason": "Recon and Shock Bolts clear her metal vines/utility from range"},
        {"counter": "Breach", "reason": "Rolling Thunder and Aftershock clear her anchor spots"}
    ]
}

# Map Tier List (Current Meta)
MAP_TIER_LIST = {
    "S": ["Abyss", "Ascent", "Haven"],
    "A": ["Bind", "Lotus", "Sunset"],
    "B": ["Pearl", "Fracture"]
}

def get_s_tier_by_role(role: str) -> List[str]:
    return S_TIER_AGENTS.get(role, [])

def get_counters_for(agent: str) -> List[Dict[str, str]]:
    return AGENT_COUNTERS.get(agent, [])

def get_map_tier(map_name: str) -> str:
    for tier, maps in MAP_TIER_LIST.items():
        if map_name in maps:
            return tier
    return "C"
