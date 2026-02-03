# Data Flow Checklist - Valorant Scout Pipeline

This document traces the complete data flow from API fetch to final report output, showing which fields exist at each stage.

---

## Pipeline Overview

```
API Fetch (GRID API) 
    ↓
Data Transformation (grid_api.py)
    ↓
Analysis Stage (4 Analyzers)
    ├── Strategy Analyzer
    ├── Player Analyzer
    ├── Composition Analyzer
    └── Counter-Strategy Generator
    ↓
Report Generation (report_generator.py)
    ↓
Response (HTML/JSON to Frontend)
```

---

## Stage 1: API Fetch (GRID API)

**Location**: `backend/services/grid_api.py` - `get_series_details()`

**Raw API Response Structure**:
```
seriesState {
  id: string
  started: boolean
  finished: boolean
  teams: [
    {
      name: string
      score: int
      players: [
        {
          name: string
          kills: int
          deaths: int
          killAssistsReceived: int
        }
      ]
    }
  ]
  games: [
    {
      sequenceNumber: int
      map: { name: string }
      segments: [
        {
          id: string
          type: string (e.g., "round")
          sequenceNumber: int
          teams: [
            {
              name: string
              side: string ("attacker"/"defender")
              won: boolean
            }
          ]
        }
      ]
      teams: [
        {
          name: string
          score: int
          won: boolean
          players: [
            {
              name: string
              character: { id: string, name: string }
              kills: int
              deaths: int
              killAssistsReceived: int
            }
          ]
        }
      ]
    }
  ]
}
```

**Logging**: 
- `"API DATA TRANSFORMATION - SERIES STATE"`
- Shows: teams count, games count, team names

---

## Stage 2: Data Transformation

**Location**: `backend/services/grid_api.py` - `_transform_series_data()`

**Transformed Data Structure**:
```python
{
  'series_id': string,
  'started': boolean,
  'finished': boolean,
  'teams': [team_name1, team_name2],
  'team_details': [
    {
      'name': string,
      'score': int,
      'players': [
        {
          'name': string,
          'kills': int,
          'deaths': int,
          'assists': int
        }
      ]
    }
  ],
  'maps': [
    {
      'map_name': string (normalized),
      'game_number': int,
      'teams': [
        {
          'name': string,
          'score': int,
          'won': boolean,
          'players': [
            {
              'name': string,
              'agent': string (normalized),
              'kills': int,
              'deaths': int,
              'assists': int
            }
          ]
        }
      ],
      'player_agents': {player_name: agent_name},
      'rounds': [
        {
          'round_number': int,
          'teams': [
            {
              'name': string,
              'side': string ('attack'/'defense'),
              'won': boolean
            }
          ]
        }
      ]
    }
  ],
  'total_rounds': int,
  'round_stats': {
    'pistol_rounds': {'played': int, 'won': int},
    'attack_rounds': {'played': int, 'won': int},
    'defense_rounds': {'played': int, 'won': int}
  }
}
```

**Key Transformations**:
- Agent names normalized (e.g., "Jett" → "Jett")
- Map names normalized (e.g., "Ascent" → "Ascent")
- Side values normalized ("attacker" → "attack", "defender" → "defense")
- Round-by-round data extracted from segments
- Player-agent mapping created

**Logging**:
- `"TRANSFORMED DATA SUMMARY"`
- Shows: series ID, teams, total maps, total rounds, round stats
- Per-map details: rounds count, teams count, players per team, agents list, sample player stats

---

## Stage 3: Analysis - Strategy Analyzer

**Location**: `backend/analysis/strategy_analyzer.py`

**Input** (from `load_matches()`):
- List of match dictionaries (transformed format from Stage 2)

**Output** (from `analyze()`):
```python
{
  'team_name': string,
  'matches_analyzed': int,
  'rounds_analyzed': int,
  'pistol_rounds': {
    'attack': {
      'attack_style': string,
      'rush_frequency': float,
      'rush_frequency_ci': (float, float),
      'rush_confidence': string,
      'rush_success_rate': float,
      'rush_success_ci': (float, float),
      'rush_success_confidence': string,
      'most_targeted_site': string,
      'site_distribution': {site: count},
      'site_pattern_significant': boolean,
      'site_pattern_test': dict,
      'sample_size': int
    },
    'defense': {
      'win_rate': float,
      'win_rate_ci': (float, float),
      'confidence': string,
      'rounds_played': int
    },
    'overall_win_rate': float,
    'overall_win_rate_ci': (float, float),
    'overall_confidence': string,
    'total_pistol_rounds': int
  },
  'default_setup': {
    'most_common': string,
    'frequency': float,
    'map_specific': {map_name: setup_pattern},
    'setup_distribution': {pattern: count},
    'player_site_tendencies': {player: {primary_site, frequency}}
  },
  'site_preferences': {
    'A_rate': float,
    'B_rate': float,
    'site_confidence': {site: {rate, ci, confidence}},
    'context': string,
    'pistol_preference': string,
    'full_buy_preference': string,
    'site_win_rates': {site: float},
    'total_sample_size': int
  },
  'tempo': {
    'style': string,
    'average_time_to_engagement': float,
    'median_time_to_engagement': float,
    'slow_default_percentage': float,
    'fast_execute_percentage': float,
    'by_side': {attack_avg, defense_avg},
    'win_rate_correlation': {slow_default_win_rate, fast_execute_win_rate}
  },
  'enhanced_stats': {
    'available': boolean,
    'total_kills': int,
    'headshot_rate': float,
    'first_kill_win_rate': float,
    'first_kills_won': int,
    'first_kills_lost': int,
    'attack_rounds': int,
    'attack_wins': int,
    'attack_win_rate': float,
    'defense_rounds': int,
    'defense_wins': int,
    'defense_win_rate': float
  },
  'economy_data': {
    'available': boolean,
    'buy_distribution': dict,
    'avg_loadout': float,
    'our_rounds': int
  },
  'position_data': {
    'available': boolean,
    'map': dict,
    'positions': dict,
    'total_positions': int
  }
}
```

**Logging**:
- Input: `"STRATEGY ANALYZER - LOADING MATCHES"`
  - Shows: matches count, total maps, per-match structure (maps/rounds/teams)
  - DataFrame columns and sample row
- Output: `"STRATEGY ANALYZER - OUTPUT"`
  - Shows: matches/rounds analyzed, pistol rounds total, attack style, overall WR, default setup, site preferences, tempo style, enhanced/economy/position data availability

---

## Stage 4: Analysis - Player Analyzer

**Location**: `backend/analysis/player_analyzer.py`

**Input** (from `load_matches()`):
- List of match dictionaries (same as Strategy Analyzer)

**Output** (from `analyze_all_players()`):
```python
[
  {
    'player_name': string,
    'team': string,
    'games_analyzed': int,
    'rounds_analyzed': int,
    'data_confidence': string ('sufficient'/'low'/'no_data'),
    'agent_pool': [
      {
        'agent': string,
        'role': string,
        'games_played': int,
        'pick_rate': float,
        'win_rate': float,
        'win_rate_ci': (float, float),
        'win_rate_confidence': string,
        'avg_kills': float,
        'kd_ratio': float,
        'first_bloods': int
      }
    ],
    'primary_role': string,
    'stats': {
      'avg_kills': float,
      'avg_deaths': float,
      'avg_assists': float,
      'kd_ratio': float,
      'first_bloods_per_match': float,
      'aggression_score': float,
      'headshot_percentage': float or None,
      'average_damage_per_round': float or None
    },
    'role_tendencies': {
      'primary_role': string,
      'role_distribution': {role: float},
      'is_entry_player': boolean,
      'is_anchor_player': boolean,
      'first_blood_rate': float,
      'playstyle': string
    },
    'notable': {
      'summary': string,
      'traits': [string],
      'confidence': string
    },
    'comparison_to_team': {
      'kills_vs_team': float (z-score),
      'deaths_vs_team': float,
      'kd_vs_team': float,
      'first_bloods_vs_team': float,
      'aggression_vs_team': float
    }
  }
]
```

**Logging**:
- Input: `"PLAYER ANALYZER - LOADING MATCHES"`
  - Shows: matches count, sample match structure (maps/teams/players/agents/K/D/A)
  - Aggregated player stats count, team averages (avg_kd)
- Output: `"PLAYER ANALYZER - OUTPUT"`
  - Shows: total players analyzed, top 3 players with role/games/K/D/aggression/agent pool/notable traits

---

## Stage 5: Analysis - Composition Analyzer

**Location**: `backend/analysis/comp_analyzer.py`

**Input** (from `load_matches()`):
- List of match dictionaries (same as previous analyzers)

**Output** (from `analyze()`):
```python
{
  'team_name': string,
  'total_games_analyzed': int,
  'unique_compositions': int,
  'most_played': [
    {
      'comp': [agent1, agent2, agent3, agent4, agent5],
      'maps': [map_names],
      'games_played': int,
      'pick_rate': float,
      'pick_rate_ci': (float, float),
      'pick_confidence': string,
      'win_rate': float,
      'win_rate_ci': (float, float),
      'win_confidence': string,
      'role_breakdown': {role: count}
    }
  ],
  'map_specific': {
    map_name: {
      'comp': [agents],
      'times_played': int,
      'pick_rate': float,
      'pick_rate_ci': (float, float),
      'pick_confidence': string,
      'win_rate': float,
      'win_confidence': string,
      'role_breakdown': {role: count},
      'total_map_games': int
    }
  },
  'role_distribution': {
    'by_role': {
      role: {
        'average': float,
        'min': int,
        'max': int,
        'most_common': int
      }
    },
    'standard_deviation': {role: float}
  },
  'unusual_comps': [
    {
      'comp': [agents],
      'role_breakdown': {role: count},
      'games_played': int,
      'win_rate': float,
      'win_rate_ci': (float, float),
      'win_confidence': string,
      'issues': [string],
      'classification': string
    }
  ],
  'trends': {
    'new_compositions': [comp],
    'dropped_compositions': [comp],
    'new_agents': [agent],
    'dropped_agents': [agent],
    'map_specific_changes': dict,
    'is_experimenting': boolean,
    'meta_shift_detected': boolean,
    'summary': string
  }
}
```

**Logging**:
- Input: `"COMP ANALYZER - LOADING MATCHES"`
  - Shows: matches count, unique compositions extracted, total games analyzed
  - Top 3 compositions with agents, games played, win rate
- Output: `"COMP ANALYZER - OUTPUT"`
  - Shows: total games, unique comps, most played comps details, map-specific comps (top 3 maps), unusual comps count, trends summary

---

## Stage 6: Analysis - Counter-Strategy Generator

**Location**: `backend/analysis/counter_strategy.py`

**Input** (from `load_analysis()`):
- Strategy analysis dict (from Stage 3)
- Player analyses list (from Stage 4)
- Composition analysis dict (from Stage 5)

**Output** (from `generate()`):
```python
{
  'team_name': string,
  'total_suggestions': int,
  'high_priority': [
    {
      'priority': 'high',
      'category': string ('pattern'/'agent'/'player'/'tempo'/'economy'),
      'suggestion': string,
      'reasoning': string,
      'confidence': float
    }
  ],
  'map_strategy': {
    'ban': string (map name with threat %),
    'pick': string (map name with opponent WR %),
    'reasoning': string
  },
  'ban_priorities': [
    {
      'type': string ('map_ban'/'player_focus'),
      'target': string,
      'priority': string ('High'/'Medium'),
      'reason': string
    }
  ],
  'counter_picks': [
    {
      'agent': string,
      'reason': string,
      'counters': int
    }
  ],
  'sample_size': int
}
```

**Logging**:
- Input: `"COUNTER-STRATEGY GENERATOR - LOADING ANALYSIS"`
  - Shows: strategy data (matches/rounds), player data count with top player K/D, composition data (unique comps/games) with most played comp
- Output: `"COUNTER-STRATEGY GENERATOR - OUTPUT"`
  - Shows: sample size, total high-priority suggestions with details, map strategy (ban/pick), ban priorities count with top 3, counter-picks count with top 3

---

## Stage 7: Report Generation

**Location**: `backend/report/report_generator.py`

**Input** (from `load_data()`):
- Strategy analysis dict
- Player analyses list
- Composition analysis dict
- Counter-strategies dict

**Logging**:
- `"REPORT GENERATOR - LOADING DATA"`
- Shows: strategy (matches/rounds/keys), players (count/sample keys), compositions (games/unique comps/most played), counter-strategies (suggestions/high priority/keys)

**Output** (from `generate_html_report()`):
- Complete HTML string with embedded Tailwind CSS and Chart.js
- Sections: Header, Quick Stats, Key Strategies, Player Analysis, Team Compositions, Counter-Strategies

---

## Stage 8: Response to Frontend

**Location**: `main.py` - Various endpoints

**Response Formats**:

### GET `/api/generate-report`:
- Returns: HTML body content (extracted from `<body>` tag)

### POST `/api/generate-report`:
```python
{
  'status': 'success',
  'team_name': string,
  'num_matches': int,
  'generated_at': ISO timestamp,
  'report_html': string,
  'raw_data': {
    'strategy': dict,
    'players': list,
    'compositions': dict,
    'counters': dict
  }
}
```

### SSE `/api/generate-report-stream`:
- Progress events: `{"step": int, "total_steps": 5, "message": string, "percent": int}`
- Complete event: `{"html": string, "raw_data": dict}`
- Error events: `{"type": string, "message": string, ...}`

**Logging**:
- `log_data_structure()` called after building `analysis_data`
- Shows: top-level keys, nested structure analysis, populated vs empty sections summary

---

## Data Validation Checklist

### ✅ API Fetch Stage
- [ ] Series ID present
- [ ] Teams array has 2 teams
- [ ] Each team has players array
- [ ] Each game has map name
- [ ] Each game has segments (rounds)
- [ ] Each round has teams with side and won fields
- [ ] Each player has character (agent) data
- [ ] Each player has kills/deaths/assists

### ✅ Transformation Stage
- [ ] Agent names normalized
- [ ] Map names normalized
- [ ] Side values normalized to 'attack'/'defense'
- [ ] Rounds extracted from segments
- [ ] Player-agent mapping created
- [ ] Round stats calculated (pistol/attack/defense)

### ✅ Strategy Analysis
- [ ] Rounds DataFrame built successfully
- [ ] Pistol rounds analyzed (attack/defense)
- [ ] Site preferences calculated
- [ ] Tempo metrics computed
- [ ] Default setups identified

### ✅ Player Analysis
- [ ] Player stats aggregated per player
- [ ] Agent pool extracted (min 5 games per agent)
- [ ] Role tendencies calculated
- [ ] Notable traits identified
- [ ] Team averages computed

### ✅ Composition Analysis
- [ ] Compositions extracted from maps
- [ ] Each composition has exactly 5 agents
- [ ] Most played compositions identified
- [ ] Map-specific compositions calculated
- [ ] Role distribution analyzed

### ✅ Counter-Strategy Generation
- [ ] Patterns analyzed from strategy data
- [ ] Player weaknesses identified
- [ ] Agent counters generated
- [ ] Map strategy (ban/pick) determined
- [ ] Ban priorities and counter-picks created

### ✅ Report Generation
- [ ] All analyzer outputs loaded
- [ ] HTML report generated successfully
- [ ] All sections populated (or show appropriate "no data" messages)
- [ ] Response sent to frontend

---

## Common Issues and Solutions

### Issue: Empty Compositions Section
**Symptom**: `most_played` list is empty
**Check**:
1. Are agents being extracted from `map_data['teams'][]['players'][]['agent']`?
2. Are agent names normalized correctly?
3. Are compositions filtered by minimum sample size (5 games)?
**Solution**: Check `_extract_comp_from_map()` logging for agent extraction

### Issue: "No specific recommendations" in Counter-Strategies
**Symptom**: `high_priority` list is empty
**Check**:
1. Is strategy data present with `matches_analyzed` field?
2. Are player analyses present?
3. Are composition data present with `most_played` field?
**Solution**: Check `load_analysis()` logging to verify all inputs are present

### Issue: Missing Player Stats
**Symptom**: Players have 0 kills/deaths
**Check**:
1. Are player stats being extracted from `map_data['teams'][]['players']`?
2. Is the team name matching correctly (case-sensitive)?
**Solution**: Check `_process_game_player()` logging

### Issue: Map Strategy Shows "None"
**Symptom**: `map_strategy['ban']` is "None" or "No data available"
**Check**:
1. Is `map_specific` data present in composition analysis?
2. Are maps being played enough times (min 5 games)?
**Solution**: Check `_generate_map_strategy()` logging for map stats

---

## Logging Summary

All logging follows this pattern:
```
================================================================================
[COMPONENT NAME] - [ACTION] FOR: [team_name]
================================================================================
[Detailed information about data structure]
================================================================================
```

**Components with Logging**:
1. ✅ GRIDAPIClient - `_transform_series_data()`
2. ✅ StrategyAnalyzer - `load_matches()` and `analyze()`
3. ✅ PlayerAnalyzer - `load_matches()` and `analyze_all_players()`
4. ✅ CompAnalyzer - `load_matches()` and `analyze()`
5. ✅ CounterStrategyGenerator - `load_analysis()` and `generate()`
6. ✅ ScoutingReportGenerator - `load_data()`
7. ✅ main.py - `log_data_structure()` after building analysis_data

**To trace a full report generation**:
1. Run the server: `python main.py`
2. Generate a report via the UI or API
3. Check console logs for the complete data flow
4. Each stage will show what data it received and what it produced
