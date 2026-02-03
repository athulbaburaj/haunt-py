# GRID API Client Implementation Guide

This document describes the implementation of the `GRIDAPIClient` class in `backend/services/grid_api.py`, which interfaces with the GRID Esports API to fetch Valorant match data.

## Overview

The client uses a hybrid approach to fetch data:
1.  **Central Data API (GraphQL)**: Used for searching teams and finding their series (matches).
2.  **Series State API (GraphQL)**: Used for fetching detailed Series metadata (score, players, game results).
3.  **File Download API (REST)**: Used for downloading granular event logs (kills, bomb plants, positions) for deep analysis.

## Authentication

The client requires a valid GRID API Key.
-   **Env Var**: `GRID_API_KEY`
-   **Header**: `x-api-key`

## Key Capabilities

### 1. Team & Series Lookup

**Method**: `get_team_series(team_name, limit=10)`

1.  **Team Lookup**: Uses `get_team_id` to search for the team by name using a GraphQL query.
    *   *Note*: The search is filtered by `titleId: "6"` (Valorant).
    *   *Match Logic*: Tries exact match first, then falls back to the first partial match.
    *   *Caching*: Team IDs are cached to minimize API calls.
2.  **Series Fetch**: Once the Team ID is found, it queries `allSeries` to get recent matches.

### 2. Series Details

**Method**: `get_series_details(series_id)`

Fetches the high-level match state including:
-   Final scores and winner.
-   Player K/D/A stats for the series.
-   Round-by-round results (won/loss, side).
-   Agent selection (from `character` fields).

### 3. Deep Analysis (Event Data)

**Method**: `download_events(series_id)`

Downloads a ZIP file containing JSONL logs of every event in the match (movement, kills, ability usage). This is parsed by `parse_events_zip` into a flat list of events.

#### Data Extraction Modules

The client implements specific extractors to process this raw event stream:

**A. Economy Analysis** (`extract_economy_data`)
-   **Input**: `team-won-round` events (contain game state snapshots).
-   **Extraction**: Reads `loadoutValue`, `money`, and `netWorth`.
-   **Logic**: Classifies rounds into buy types:
    -   **Eco**: < 5,000 credits loadout
    -   **Force**: 5,000 - 15,000 credits loadout
    -   **Full Buy**: > 15,000 credits loadout
-   **Filtering**: Uses flexible string matching to filter by `team_name`.

**B. Player Positioning** (`extract_position_data`)
-   **Input**: `team-won-round` events (end-of-round state).
-   **Extraction**: Captures X, Y coordinates of all players.
-   **Context**: captures Map bounds and name from `game-started-round`.
-   **Filtering**: STRICTLY filters players by `team_name` using substring matching to avoid showing enemy positions.

**C. Round Strategy** (`extract_round_data_from_events`)
-   **Input**: Various events (`game-started-round`, `player-killed-player`, `team-won-round`).
-   **Extraction**:
    -   **Segments**: Identifies round boundaries.
    -   **First Kills (Team)**: Identifies which *team* got the first kill.
    -   **Win Type**: How the round was won (Elimination, Bomb Detonated, Defused, Time).
    -   **Sides**: Tracks Attacker/Defender side swaps.

**D. First Bloods Per Player** (`extract_first_bloods_per_player`)
-   **Input**: `player-killed-player` events.
-   **Logic**:
    -   Identifies the *first* kill event in each round.
    -   Checks if the killer belongs to the target team.
    -   Increments the specific *player's* first blood counter.
-   **Output**: Dictionary mapping player names to their total First Blood count.

## Usage Example

```python
from backend.services import GRIDAPIClient

client = GRIDAPIClient(api_key="your_key")

# 1. Find Series
series_list = client.get_team_series("Sentinels", limit=1)
if not series_list:
    return

series_id = series_list[0]['series_id']

# 2. Get Events
events_zip = client.download_events(series_id)
events = client.parse_events_zip(events_zip)

# 3. Extract Analytics
# Economy
economy = client.extract_economy_data(events, "Sentinels")
print(f"Full Buys: {economy['buy_distribution']['full_buy']}")

# Positions
positions = client.extract_position_data(events, "Sentinels")
print(f"Tracked {positions['total_positions']} positions on {positions['map']['name']}")

# First Bloods
fb_stats = client.extract_first_bloods_per_player(events, "Sentinels")
print(f"Zellsis First Bloods: {fb_stats['first_bloods'].get('Zellsis', 0)}")
```
