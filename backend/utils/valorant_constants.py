"""
Valorant Constants

Contains all game-related constants including agents, maps, and role classifications.
Updated for Episode 8 / Act 1.
"""

from typing import Dict, List, Set
from enum import Enum


class AgentRole(str, Enum):
    """Valorant agent role classifications."""
    DUELIST = "Duelist"
    INITIATOR = "Initiator"
    CONTROLLER = "Controller"
    SENTINEL = "Sentinel"


# All Valorant agents with their roles
AGENT_ROLES: Dict[str, str] = {
    # Duelists - Entry fraggers, self-sufficient, aggressive
    "Jett": AgentRole.DUELIST,
    "Phoenix": AgentRole.DUELIST,
    "Reyna": AgentRole.DUELIST,
    "Raze": AgentRole.DUELIST,
    "Yoru": AgentRole.DUELIST,
    "Neon": AgentRole.DUELIST,
    "Iso": AgentRole.DUELIST,
    
    # Initiators - Intel gatherers, execute supporters
    "Breach": AgentRole.INITIATOR,
    "Sova": AgentRole.INITIATOR,
    "Skye": AgentRole.INITIATOR,
    "KAY/O": AgentRole.INITIATOR,
    "Fade": AgentRole.INITIATOR,
    "Gekko": AgentRole.INITIATOR,
    
    # Controllers - Smoke/area denial specialists
    "Brimstone": AgentRole.CONTROLLER,
    "Omen": AgentRole.CONTROLLER,
    "Viper": AgentRole.CONTROLLER,
    "Astra": AgentRole.CONTROLLER,
    "Harbor": AgentRole.CONTROLLER,
    "Clove": AgentRole.CONTROLLER,
    
    # Sentinels - Defensive anchors, intel/lockdown
    "Sage": AgentRole.SENTINEL,
    "Cypher": AgentRole.SENTINEL,
    "Killjoy": AgentRole.SENTINEL,
    "Chamber": AgentRole.SENTINEL,
    "Deadlock": AgentRole.SENTINEL,
    "Vyse": AgentRole.SENTINEL,
}

# List of all agent names
AGENTS: List[str] = list(AGENT_ROLES.keys())

# Agents grouped by role
AGENT_BY_ROLE: Dict[str, List[str]] = {
    AgentRole.DUELIST: [
        "Jett", "Phoenix", "Reyna", "Raze", "Yoru", "Neon", "Iso"
    ],
    AgentRole.INITIATOR: [
        "Breach", "Sova", "Skye", "KAY/O", "Fade", "Gekko"
    ],
    AgentRole.CONTROLLER: [
        "Brimstone", "Omen", "Viper", "Astra", "Harbor", "Clove"
    ],
    AgentRole.SENTINEL: [
        "Sage", "Cypher", "Killjoy", "Chamber", "Deadlock", "Vyse"
    ],
}

# All Valorant maps (competitive pool + other)
MAPS: Dict[str, Dict] = {
    # Current competitive pool
    "Bind": {
        "type": "competitive",
        "sites": ["A", "B"],
        "callouts": ["Showers", "Hookah", "Garden", "Elbow", "Lamps", "U-Hall"],
        "teleporters": True,
    },
    "Haven": {
        "type": "competitive",
        "sites": ["A", "B", "C"],
        "callouts": ["Long", "Short", "Garage", "Window", "Sewers", "Connector"],
        "teleporters": False,
    },
    "Split": {
        "type": "competitive",
        "sites": ["A", "B"],
        "callouts": ["Mid", "Ropes", "Heaven", "Rafters", "Mail", "Screens"],
        "teleporters": False,
    },
    "Ascent": {
        "type": "competitive",
        "sites": ["A", "B"],
        "callouts": ["Mid", "Market", "Catwalk", "Tree", "Tiles", "Garden"],
        "teleporters": False,
    },
    "Icebox": {
        "type": "competitive",
        "sites": ["A", "B"],
        "callouts": ["Tube", "Kitchen", "Boiler", "Belt", "Orange", "Green"],
        "teleporters": False,
    },
    "Breeze": {
        "type": "competitive",
        "sites": ["A", "B"],
        "callouts": ["Mid Doors", "Cave", "Pyramid", "Elbow", "Hall", "Shop"],
        "teleporters": False,
    },
    "Fracture": {
        "type": "competitive",
        "sites": ["A", "B"],
        "callouts": ["Dish", "Arcade", "Sandy", "Rope", "Tower", "Canteen"],
        "teleporters": False,
        "spawn_sides": "both",  # Attackers spawn on both sides
    },
    "Pearl": {
        "type": "competitive",
        "sites": ["A", "B"],
        "callouts": ["Art", "Gallery", "Mid", "Flowers", "Plaza", "Dugout"],
        "teleporters": False,
    },
    "Lotus": {
        "type": "competitive",
        "sites": ["A", "B", "C"],
        "callouts": ["Rubble", "Tree", "Mound", "Waterfall", "Drop", "Root"],
        "teleporters": False,
        "doors": True,  # Rotating doors
    },
    "Sunset": {
        "type": "competitive",
        "sites": ["A", "B"],
        "callouts": ["Boba", "Market", "Elbow", "Alley", "Courtyard", "Tiles"],
        "teleporters": False,
    },
    "Abyss": {
        "type": "competitive",
        "sites": ["A", "B"],
        "callouts": ["Bridge", "Pit", "Haven", "Door", "Link", "High Rise"],
        "teleporters": False,
        "fall_zones": True,  # No walls, can fall off
    },
}

# Competitive map pool (for veto analysis)
COMPETITIVE_MAPS: List[str] = [
    name for name, data in MAPS.items() if data["type"] == "competitive"
]

# Role colors for UI
ROLE_COLORS: Dict[str, str] = {
    AgentRole.DUELIST: "#ff4655",      # Valorant red
    AgentRole.INITIATOR: "#4ade80",    # Green
    AgentRole.CONTROLLER: "#60a5fa",   # Blue
    AgentRole.SENTINEL: "#fbbf24",     # Yellow/Gold
}

# Agent signature abilities (for ability usage analysis)
AGENT_ABILITIES: Dict[str, Dict[str, str]] = {
    "Jett": {
        "C": "Cloudburst",
        "Q": "Updraft",
        "E": "Tailwind",
        "X": "Blade Storm",
    },
    "Phoenix": {
        "C": "Blaze",
        "Q": "Curveball",
        "E": "Hot Hands",
        "X": "Run It Back",
    },
    "Reyna": {
        "C": "Leer",
        "Q": "Devour",
        "E": "Dismiss",
        "X": "Empress",
    },
    "Raze": {
        "C": "Boom Bot",
        "Q": "Blast Pack",
        "E": "Paint Shells",
        "X": "Showstopper",
    },
    "Yoru": {
        "C": "Fakeout",
        "Q": "Blindside",
        "E": "Gatecrash",
        "X": "Dimensional Drift",
    },
    "Neon": {
        "C": "Fast Lane",
        "Q": "Relay Bolt",
        "E": "High Gear",
        "X": "Overdrive",
    },
    "Iso": {
        "C": "Contingency",
        "Q": "Undercut",
        "E": "Double Tap",
        "X": "Kill Contract",
    },
    "Breach": {
        "C": "Aftershock",
        "Q": "Flashpoint",
        "E": "Fault Line",
        "X": "Rolling Thunder",
    },
    "Sova": {
        "C": "Owl Drone",
        "Q": "Shock Bolt",
        "E": "Recon Bolt",
        "X": "Hunter's Fury",
    },
    "Skye": {
        "C": "Regrowth",
        "Q": "Trailblazer",
        "E": "Guiding Light",
        "X": "Seekers",
    },
    "KAY/O": {
        "C": "FRAG/MENT",
        "Q": "FLASH/DRIVE",
        "E": "ZERO/POINT",
        "X": "NULL/CMD",
    },
    "Fade": {
        "C": "Prowler",
        "Q": "Seize",
        "E": "Haunt",
        "X": "Nightfall",
    },
    "Gekko": {
        "C": "Mosh Pit",
        "Q": "Wingman",
        "E": "Dizzy",
        "X": "Thrash",
    },
    "Brimstone": {
        "C": "Stim Beacon",
        "Q": "Incendiary",
        "E": "Sky Smoke",
        "X": "Orbital Strike",
    },
    "Omen": {
        "C": "Shrouded Step",
        "Q": "Paranoia",
        "E": "Dark Cover",
        "X": "From the Shadows",
    },
    "Viper": {
        "C": "Snake Bite",
        "Q": "Poison Cloud",
        "E": "Toxic Screen",
        "X": "Viper's Pit",
    },
    "Astra": {
        "C": "Gravity Well",
        "Q": "Nova Pulse",
        "E": "Nebula",
        "X": "Cosmic Divide",
    },
    "Harbor": {
        "C": "Cascade",
        "Q": "Cove",
        "E": "High Tide",
        "X": "Reckoning",
    },
    "Clove": {
        "C": "Pick-Me-Up",
        "Q": "Meddle",
        "E": "Ruse",
        "X": "Not Dead Yet",
    },
    "Sage": {
        "C": "Barrier Orb",
        "Q": "Slow Orb",
        "E": "Healing Orb",
        "X": "Resurrection",
    },
    "Cypher": {
        "C": "Trapwire",
        "Q": "Cyber Cage",
        "E": "Spycam",
        "X": "Neural Theft",
    },
    "Killjoy": {
        "C": "Nanoswarm",
        "Q": "Alarmbot",
        "E": "Turret",
        "X": "Lockdown",
    },
    "Chamber": {
        "C": "Trademark",
        "Q": "Headhunter",
        "E": "Rendezvous",
        "X": "Tour De Force",
    },
    "Deadlock": {
        "C": "GravNet",
        "Q": "Sonic Sensor",
        "E": "Barrier Mesh",
        "X": "Annihilation",
    },
    "Vyse": {
        "C": "Shear",
        "Q": "Arc Rose",
        "E": "Razorvine",
        "X": "Steel Garden",
    },
}

# Team composition templates (meta comps)
META_COMPOSITIONS: Dict[str, List[str]] = {
    "Standard": ["Duelist", "Duelist", "Initiator", "Controller", "Sentinel"],
    "Double Controller": ["Duelist", "Initiator", "Controller", "Controller", "Sentinel"],
    "Double Initiator": ["Duelist", "Initiator", "Initiator", "Controller", "Sentinel"],
    "No Duelist": ["Initiator", "Initiator", "Controller", "Sentinel", "Sentinel"],
    "Triple Initiator": ["Duelist", "Initiator", "Initiator", "Initiator", "Controller"],
}

# Known pro teams (for team name validation/suggestions)
KNOWN_TEAMS: Set[str] = {
    # Americas
    "Sentinels", "100 Thieves", "Cloud9", "NRG", "Evil Geniuses",
    "LOUD", "FURIA", "MIBR", "Leviatán", "KRU Esports",
    # EMEA
    "Fnatic", "Team Liquid", "Team Vitality", "Karmine Corp", "NAVI",
    "Team Heretics", "Giants Gaming", "FUT Esports", "BBL Esports",
    # Pacific
    "Paper Rex", "DRX", "T1", "ZETA DIVISION", "DetonatioN FocusMe",
    "Gen.G", "Team Secret", "Talon Esports", "Global Esports",
    # China
    "Edward Gaming", "FunPlus Phoenix", "Bilibili Gaming", "Trace Esports",
}


def get_agent_role(agent_name: str) -> str:
    """Get the role of a specific agent."""
    return AGENT_ROLES.get(agent_name, "Unknown")


def get_agents_by_role(role: str) -> List[str]:
    """Get all agents of a specific role."""
    role_enum = AgentRole(role) if isinstance(role, str) else role
    return AGENT_BY_ROLE.get(role_enum, [])


def is_valid_agent(name: str) -> bool:
    """Check if an agent name is valid."""
    return name in AGENT_ROLES


def is_valid_map(name: str) -> bool:
    """Check if a map name is valid."""
    return name in MAPS


def normalize_agent_name(name: str) -> str:
    """Normalize agent name to proper casing."""
    name_lower = name.lower()
    for agent in AGENTS:
        if agent.lower() == name_lower:
            return agent
    return name


def normalize_map_name(name: str) -> str:
    """Normalize map name to proper casing."""
    name_lower = name.lower()
    for map_name in MAPS.keys():
        if map_name.lower() == name_lower:
            return map_name
    return name


def get_map_sites(map_name: str) -> List[str]:
    """Get the site names for a map."""
    map_data = MAPS.get(map_name, {})
    return map_data.get("sites", ["A", "B"])


def validate_composition(agents: List[str]) -> Dict:
    """
    Validate a team composition and return analysis.
    
    Returns:
        Dict with validation results and role breakdown
    """
    if len(agents) != 5:
        return {"valid": False, "error": f"Expected 5 agents, got {len(agents)}"}
    
    roles = {}
    for agent in agents:
        if not is_valid_agent(agent):
            return {"valid": False, "error": f"Unknown agent: {agent}"}
        role = get_agent_role(agent)
        roles[role] = roles.get(role, 0) + 1
    
    # Check for meta compliance
    has_duelist = roles.get(AgentRole.DUELIST, 0) >= 1
    has_controller = roles.get(AgentRole.CONTROLLER, 0) >= 1
    has_initiator = roles.get(AgentRole.INITIATOR, 0) >= 1
    has_sentinel = roles.get(AgentRole.SENTINEL, 0) >= 1
    
    warnings = []
    if not has_controller:
        warnings.append("No controller - limited smoke coverage")
    if roles.get(AgentRole.DUELIST, 0) >= 3:
        warnings.append("Triple duelist - high risk, low utility")
    if not has_initiator:
        warnings.append("No initiator - limited site execute options")
    
    return {
        "valid": True,
        "agents": agents,
        "role_breakdown": dict(roles),
        "has_standard_roles": has_duelist and has_controller and has_initiator and has_sentinel,
        "warnings": warnings,
    }
