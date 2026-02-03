"""
Player Analyzer for Valorant Match Data

Analyzes individual player performance including:
- Agent pool and preferences
- Role tendencies and aggression
- Positional patterns
- Weapon preferences
- Statistical outliers
"""

import logging
from typing import Optional
from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .statistical_utils import (
    format_percentage_with_confidence,
    chi_square_test,
    apply_recency_weights,
)

logger = logging.getLogger(__name__)


@dataclass
class AgentStats:
    """Statistics for a player on a specific agent."""
    agent: str
    games_played: int = 0
    wins: int = 0
    total_kills: int = 0
    total_deaths: int = 0
    total_assists: int = 0
    first_bloods: int = 0


@dataclass
class PlayerStats:
    """Aggregated statistics for a player."""
    name: str
    team: str
    total_games: int = 0
    total_rounds: int = 0
    total_kills: int = 0
    total_deaths: int = 0
    total_assists: int = 0
    total_first_bloods: int = 0
    total_headshots: int = 0
    total_damage: int = 0
    agent_stats: dict = field(default_factory=dict)  # agent_name -> AgentStats


class PlayerAnalyzer:
    """
    Analyzes individual player performance from match data.
    
    Calculates agent pools, role tendencies, positional patterns,
    and identifies statistical outliers.
    """
    
    # Minimum sample size for meaningful stats
    MIN_GAMES_FOR_AGENT_STATS = 1  # Lowered for demo/small sample support
    MIN_GAMES_FOR_TENDENCIES = 1   # Lowered for demo/small sample support
    RECENCY_WEIGHT_GAMES = 5  # Number of recent games to weight more heavily
    
    # Agent role classifications
    AGENT_ROLES = {
        # Duelists
        'Jett': 'Duelist', 'Raze': 'Duelist', 'Reyna': 'Duelist',
        'Phoenix': 'Duelist', 'Yoru': 'Duelist', 'Neon': 'Duelist',
        'Iso': 'Duelist', 'Waylay': 'Duelist',
        # Initiators
        'Sova': 'Initiator', 'Breach': 'Initiator', 'Skye': 'Initiator',
        'KAY/O': 'Initiator', 'Fade': 'Initiator', 'Gekko': 'Initiator',
        # Controllers
        'Brimstone': 'Controller', 'Omen': 'Controller', 'Viper': 'Controller',
        'Astra': 'Controller', 'Harbor': 'Controller', 'Clove': 'Controller',
        # Sentinels
        'Cypher': 'Sentinel', 'Killjoy': 'Sentinel', 'Sage': 'Sentinel',
        'Chamber': 'Sentinel', 'Deadlock': 'Sentinel', 'Vyse': 'Sentinel',
    }
    
    # Lowercase lookup for case-insensitive matching
    AGENT_ROLES_LOWER = {k.lower(): v for k, v in AGENT_ROLES.items()}
    
    # Proper capitalization mapping
    AGENT_NAME_MAP = {k.lower(): k for k in AGENT_ROLES.keys()}
    
    # Weapon classifications
    PRIMARY_WEAPONS = {
        'Rifles': ['Vandal', 'Phantom', 'Guardian', 'Bulldog'],
        'SMGs': ['Spectre', 'Stinger'],
        'Shotguns': ['Bucky', 'Judge'],
        'Snipers': ['Operator', 'Marshal', 'Outlaw'],
        'LMGs': ['Ares', 'Odin'],
    }
    
    def __init__(self, team_name: str):
        """
        Initialize the player analyzer.
        
        Args:
            team_name: Name of the team to analyze
        """
        self.team_name = team_name
        self._matches: list[dict] = []
        self._player_stats: dict[str, PlayerStats] = {}
        self._team_averages: dict = {}
        
    def load_matches(self, matches: list[dict]) -> None:
        """
        Load match data for analysis.
        
        Args:
            matches: List of match dictionaries from GRID API
        """
        logger.info("=" * 80)
        logger.info(f"PLAYER ANALYZER - LOADING MATCHES FOR: {self.team_name}")
        logger.info("=" * 80)
        
        self._matches = matches
        logger.info(f"Input: {len(matches)} matches")
        
        # Log sample match structure
        if matches:
            sample = matches[0]
            maps = sample.get('maps', [])
            logger.info(f"Sample match has {len(maps)} maps")
            if maps:
                sample_map = maps[0]
                teams = sample_map.get('teams', [])
                logger.info(f"  Sample map has {len(teams)} teams")
                for team in teams:
                    players = team.get('players', [])
                    logger.info(f"    Team '{team.get('name')}': {len(players)} players")
                    if players:
                        p = players[0]
                        logger.info(f"      Sample player: {p.get('name')} - Agent: {p.get('agent', 'Unknown')}, K/D/A: {p.get('kills', 0)}/{p.get('deaths', 0)}/{p.get('assists', 0)}")
        
        self._aggregate_player_stats()
        self._calculate_team_averages()
        logger.info(f"Aggregated stats for {len(self._player_stats)} players")
        logger.info(f"Team averages calculated: avg_kd={self._team_averages.get('avg_kd', 0):.2f}")
        logger.info("=" * 80)
    
    def load_first_bloods(self, first_blood_data: dict) -> None:
        """
        Load first blood data from File Download API events.
        
        Args:
            first_blood_data: Dict from extract_first_bloods_per_player() containing:
                - first_bloods: Dict of player_name -> count
                - total_first_bloods: Total count
        """
        fb_by_player = first_blood_data.get('first_bloods', {})
        
        for player_name, count in fb_by_player.items():
            if player_name in self._player_stats:
                self._player_stats[player_name].total_first_bloods = count
                logger.info(f"Added {count} first bloods to {player_name}")
        
        # Recalculate team averages with new data
        self._calculate_team_averages()
        logger.info(f"Loaded first blood data: {first_blood_data.get('total_first_bloods', 0)} total")
    
    def _aggregate_player_stats(self) -> None:
        """Aggregate statistics for each player across all matches."""
        self._player_stats.clear()
        
        for match in self._matches:
            series_id = match.get('series_id', 'unknown')
            
            # Process game-level player stats from maps (includes agent data)
            for map_data in match.get('maps', []):
                map_name = map_data.get('map_name', 'Unknown')
                
                for team_data in map_data.get('teams', []):
                    team_name = team_data.get('name', 'Unknown')
                    team_won = team_data.get('won', False)
                    
                    # Check if this is our team
                    if team_name.lower() != self.team_name.lower():
                        continue
                    
                    # Process each player in this game
                    for player in team_data.get('players', []):
                        self._process_game_player(player, map_name, team_won, series_id)
    
    def _process_game_player(self, player: dict, map_name: str, team_won: bool, series_id: str) -> None:
        """Process player stats from game-level data (per map)."""
        player_name = player.get('name', 'Unknown')
        agent = player.get('agent', 'Unknown')
        
        # Initialize player if not seen before
        if player_name not in self._player_stats:
            self._player_stats[player_name] = PlayerStats(
                name=player_name,
                team=self.team_name
            )
        
        stats = self._player_stats[player_name]
        
        # Increment game count (each map = 1 game)
        stats.total_games += 1
        
        # Add stats
        stats.total_kills += player.get('kills', 0)
        stats.total_deaths += player.get('deaths', 0)
        stats.total_assists += player.get('assists', 0)
        
        # Track agent stats
        if agent and agent != 'Unknown':
            if agent not in stats.agent_stats:
                stats.agent_stats[agent] = AgentStats(agent=agent)
            
            agent_stat = stats.agent_stats[agent]
            agent_stat.games_played += 1
            agent_stat.total_kills += player.get('kills', 0)
            agent_stat.total_deaths += player.get('deaths', 0)
            agent_stat.total_assists += player.get('assists', 0)
            
            # Track wins for this agent
            if team_won:
                agent_stat.wins += 1
    
    def _process_round_player(self, player: dict, map_name: str, round_data: dict) -> None:
        """Process player stats from round-level data."""
        player_name = player.get('name', 'Unknown')
        
        if player_name not in self._player_stats:
            self._player_stats[player_name] = PlayerStats(
                name=player_name,
                team=self.team_name
            )
        
        stats = self._player_stats[player_name]
        stats.total_rounds += 1
        
        # Check for first blood in this round
        events = round_data.get('events', [])
        first_kill = self._find_first_kill(events)
        
        if first_kill and first_kill.get('actor') == player_name:
            stats.total_first_bloods += 1
            
            # Update agent-specific first blood count
            agent = player.get('agent', 'Unknown')
            if agent in stats.agent_stats:
                stats.agent_stats[agent].first_bloods += 1
    
    def _find_first_kill(self, events: list[dict]) -> Optional[dict]:
        """Find the first kill event in a round."""
        kill_events = [
            e for e in events
            if e.get('type', '').lower() in ['kill', 'player_killed', 'death']
        ]
        
        if not kill_events:
            return None
        
        # Sort by timestamp and return first
        sorted_kills = sorted(
            kill_events,
            key=lambda e: e.get('timestamp', float('inf'))
        )
        
        return sorted_kills[0] if sorted_kills else None
    
    def _calculate_team_averages(self) -> None:
        """Calculate team-wide average statistics for comparison."""
        if not self._player_stats:
            return
        
        all_kd = []
        all_kills = []
        all_deaths = []
        all_fb = []
        all_aggression = []
        
        for player in self._player_stats.values():
            if player.total_games > 0:
                avg_kills = player.total_kills / player.total_games
                avg_deaths = player.total_deaths / player.total_games
                kd = player.total_kills / max(player.total_deaths, 1)
                fb_per_match = player.total_first_bloods / player.total_games
                aggression = self._calculate_aggression_score(
                    player.total_kills,
                    player.total_deaths,
                    player.total_first_bloods
                )
                
                all_kills.append(avg_kills)
                all_deaths.append(avg_deaths)
                all_kd.append(kd)
                all_fb.append(fb_per_match)
                all_aggression.append(aggression)
        
        self._team_averages = {
            'avg_kills': np.mean(all_kills) if all_kills else 0,
            'avg_deaths': np.mean(all_deaths) if all_deaths else 0,
            'avg_kd': np.mean(all_kd) if all_kd else 0,
            'avg_first_bloods': np.mean(all_fb) if all_fb else 0,
            'avg_aggression': np.mean(all_aggression) if all_aggression else 0,
            'std_kills': np.std(all_kills) if all_kills else 0,
            'std_deaths': np.std(all_deaths) if all_deaths else 0,
            'std_kd': np.std(all_kd) if all_kd else 0,
            'std_first_bloods': np.std(all_fb) if all_fb else 0,
            'std_aggression': np.std(all_aggression) if all_aggression else 0,
        }
    
    def _calculate_aggression_score(
        self,
        kills: int,
        deaths: int,
        first_bloods: int
    ) -> float:
        """
        Calculate aggression score for a player.
        
        Formula: (first_bloods * 2 + kills) / (deaths + 1)
        Higher score = more aggressive playstyle
        """
        return (first_bloods * 2 + kills) / (deaths + 1)
    
    def analyze_player(self, player_name: str) -> dict:
        """
        Analyze a specific player with statistical confidence.
        
        Args:
            player_name: Name of the player to analyze
            
        Returns:
            Dict with player analysis results including:
            - player_name: str
            - team: str
            - games_analyzed: int
            - rounds_analyzed: int
            - data_confidence: str
            - agent_pool: list
            - primary_role: str
            - stats: dict
            - role_tendencies: dict
            - notable: dict or str
            - comparison_to_team: dict
        """
        if player_name not in self._player_stats:
            logger.warning(f"Player {player_name} not found in {self.team_name}")
            return {
                'error': f'Player {player_name} not found',
                'player_name': player_name,
                'team': self.team_name,
                'games_analyzed': 0,
                'rounds_analyzed': 0,
                'data_confidence': 'no_data',
                'agent_pool': [],
                'primary_role': 'Unknown',
                'stats': {
                    'avg_kills': 0.0,
                    'avg_deaths': 0.0,
                    'avg_assists': 0.0,
                    'kd_ratio': 0.0,
                    'first_bloods_per_match': 0.0,
                    'aggression_score': 0.0,
                    'headshot_percentage': None,
                    'average_damage_per_round': None,
                },
                'role_tendencies': {
                    'primary_role': 'Unknown',
                    'role_distribution': {},
                    'is_entry_player': False,
                    'is_anchor_player': False,
                    'first_blood_rate': 0.0,
                    'playstyle': 'Unknown',
                },
                'notable': {'summary': 'No data available', 'traits': [], 'confidence': 'no_data'},
                'comparison_to_team': {},
            }
        
        stats = self._player_stats[player_name]
        
        if stats.total_games == 0:
            logger.warning(f"No games found for {player_name} in {self.team_name}")
            return {
                'error': f'No games found for {player_name}',
                'player_name': player_name,
                'team': stats.team,
                'games_analyzed': 0,
                'rounds_analyzed': 0,
                'data_confidence': 'no_data',
                'agent_pool': [],
                'primary_role': 'Unknown',
                'stats': {
                    'avg_kills': 0.0,
                    'avg_deaths': 0.0,
                    'avg_assists': 0.0,
                    'kd_ratio': 0.0,
                    'first_bloods_per_match': 0.0,
                    'aggression_score': 0.0,
                    'headshot_percentage': None,
                    'average_damage_per_round': None,
                },
                'role_tendencies': {
                    'primary_role': 'Unknown',
                    'role_distribution': {},
                    'is_entry_player': False,
                    'is_anchor_player': False,
                    'first_blood_rate': 0.0,
                    'playstyle': 'Unknown',
                },
                'notable': {'summary': 'No data available', 'traits': [], 'confidence': 'no_data'},
                'comparison_to_team': {},
            }
        
        # Check minimum sample size for reliable analysis
        data_confidence = 'sufficient' if stats.total_games >= self.MIN_GAMES_FOR_TENDENCIES else 'low'
        
        # Calculate derived stats
        avg_kills = stats.total_kills / stats.total_games
        avg_deaths = stats.total_deaths / stats.total_games
        avg_assists = stats.total_assists / stats.total_games
        kd_ratio = stats.total_kills / max(stats.total_deaths, 1)
        fb_per_match = stats.total_first_bloods / stats.total_games
        aggression_score = self._calculate_aggression_score(
            stats.total_kills,
            stats.total_deaths,
            stats.total_first_bloods
        )
        
        # Agent pool analysis (filters noise internally)
        agent_pool = self._analyze_agent_pool(stats)
        
        # Role tendencies
        role_tendencies = self._analyze_role_tendencies(stats, agent_pool)
        
        # Statistical outliers (with confidence)
        notable = self._identify_notable_traits(
            avg_kills, avg_deaths, kd_ratio, fb_per_match, aggression_score, agent_pool
        )
        
        return {
            'player_name': player_name,
            'team': stats.team,
            'games_analyzed': stats.total_games,
            'rounds_analyzed': stats.total_rounds,
            'data_confidence': data_confidence,
            'agent_pool': agent_pool,
            'primary_role': role_tendencies.get('primary_role', 'Flex'),
            'stats': {
                'avg_kills': round(avg_kills, 1),
                'avg_deaths': round(avg_deaths, 1),
                'avg_assists': round(avg_assists, 1),
                'kd_ratio': round(kd_ratio, 2),
                'first_bloods_per_match': round(fb_per_match, 1),
                'aggression_score': round(aggression_score, 1),
                'headshot_percentage': self._calculate_hs_percentage(stats),
                'average_damage_per_round': self._calculate_adr(stats),
            },
            'role_tendencies': role_tendencies,
            'notable': notable,
            'comparison_to_team': self._compare_to_team(
                avg_kills, avg_deaths, kd_ratio, fb_per_match, aggression_score
            ),
        }
    
    def _analyze_agent_pool(self, stats: PlayerStats) -> list[dict]:
        """
        Analyze a player's agent pool with confidence intervals.
        
        Returns top agents with pick rate, win rate, and confidence metrics.
        """
        agent_data = []
        
        for agent_name, agent_stats in stats.agent_stats.items():
            # Filter out agents with insufficient data
            if agent_stats.games_played < self.MIN_GAMES_FOR_AGENT_STATS:
                continue
            
            pick_rate = agent_stats.games_played / stats.total_games
            
            # Calculate win rate with confidence interval
            win_stats = format_percentage_with_confidence(
                agent_stats.wins,
                agent_stats.games_played,
                min_sample_size=self.MIN_GAMES_FOR_TENDENCIES
            )
            
            # Calculate per-game stats on this agent
            if agent_stats.games_played > 0:
                avg_kills = agent_stats.total_kills / agent_stats.games_played
                avg_deaths = agent_stats.total_deaths / agent_stats.games_played
                kd = agent_stats.total_kills / max(agent_stats.total_deaths, 1)
            else:
                avg_kills = avg_deaths = kd = 0
            
            # Normalize agent name for display
            display_name = self.AGENT_NAME_MAP.get(agent_name.lower(), agent_name)
            
            agent_data.append({
                'agent': display_name,
                'role': self.AGENT_ROLES_LOWER.get(agent_name.lower(), 'Unknown'),
                'games_played': agent_stats.games_played,
                'pick_rate': round(pick_rate, 3),
                'win_rate': win_stats['percentage'],
                'win_rate_ci': (win_stats['ci_lower'], win_stats['ci_upper']),
                'win_rate_confidence': win_stats['confidence'],
                'avg_kills': round(avg_kills, 1),
                'kd_ratio': round(kd, 2),
                'first_bloods': agent_stats.first_bloods,
            })
        
        # Sort by pick rate and return top 3
        agent_data.sort(key=lambda x: x['pick_rate'], reverse=True)
        return agent_data[:3]
    
    def _analyze_role_tendencies(self, stats: PlayerStats, agent_pool: list[dict]) -> dict:
        """
        Analyze role tendencies based on agent pool and stats.
        """
        # Count role occurrences weighted by games played
        role_weights = defaultdict(float)
        
        for agent_name, agent_stats in stats.agent_stats.items():
            role = self.AGENT_ROLES_LOWER.get(agent_name.lower(), 'Unknown')
            role_weights[role] += agent_stats.games_played
        
        # Normalize
        total_games = sum(role_weights.values())
        role_distribution = {}
        
        for role, weight in role_weights.items():
            role_distribution[role] = round(weight / total_games, 2) if total_games > 0 else 0
        
        # Determine primary role
        primary_role = max(role_weights, key=role_weights.get) if role_weights else 'Flex'
        
        # Calculate playstyle indicators
        fb_rate = stats.total_first_bloods / stats.total_rounds if stats.total_rounds > 0 else 0
        
        is_entry = fb_rate > 0.15  # High first blood rate
        is_anchor = stats.total_deaths / stats.total_rounds < 0.4 if stats.total_rounds > 0 else False
        
        return {
            'primary_role': primary_role,
            'role_distribution': role_distribution,
            'is_entry_player': is_entry,
            'is_anchor_player': is_anchor,
            'first_blood_rate': round(fb_rate, 3),
            'playstyle': self._determine_playstyle(fb_rate, is_anchor, primary_role),
        }
    
    def _determine_playstyle(self, fb_rate: float, is_anchor: bool, primary_role: str) -> str:
        """Determine player's overall playstyle descriptor."""
        if fb_rate > 0.20:
            return "Aggressive Entry"
        elif fb_rate > 0.12:
            return "Entry Fragger"
        elif is_anchor and primary_role == 'Sentinel':
            return "Site Anchor"
        elif primary_role == 'Controller':
            return "Support/Smokes"
        elif primary_role == 'Initiator':
            return "Info Gatherer"
        elif is_anchor:
            return "Passive/Trade"
        else:
            return "Balanced/Flex"
    
    def _calculate_hs_percentage(self, stats: PlayerStats) -> Optional[float]:
        """Calculate headshot percentage."""
        if stats.total_kills == 0:
            return None
        return round((stats.total_headshots / stats.total_kills) * 100, 1)
    
    def _calculate_adr(self, stats: PlayerStats) -> Optional[float]:
        """Calculate average damage per round."""
        if stats.total_rounds == 0:
            return None
        return round(stats.total_damage / stats.total_rounds, 1)
    
    def _identify_notable_traits(
        self,
        avg_kills: float,
        avg_deaths: float,
        kd_ratio: float,
        fb_per_match: float,
        aggression_score: float,
        agent_pool: list[dict]
    ) -> dict:
        """
        Identify notable traits that make this player stand out.
        
        Returns dict with traits and confidence levels.
        """
        traits = []
        confidence_flags = []
        
        # Check against team averages (only if sufficient data)
        if self._team_averages:
            # High first blood rate (needs statistical significance)
            if fb_per_match > self._team_averages['avg_first_bloods'] + self._team_averages['std_first_bloods']:
                traits.append("Extremely high first blood rate - plays for opening duels")
                confidence_flags.append('high')
            
            # High K/D
            if kd_ratio > self._team_averages['avg_kd'] + self._team_averages['std_kd']:
                traits.append("Exceptional K/D ratio - high impact player")
                confidence_flags.append('high')
            
            # Low deaths
            if avg_deaths < self._team_averages['avg_deaths'] - self._team_averages['std_deaths']:
                traits.append("Very low death count - plays safe/trades well")
                confidence_flags.append('high')
            
            # High aggression
            if aggression_score > self._team_averages['avg_aggression'] + self._team_averages['std_aggression']:
                traits.append("Highly aggressive playstyle")
                confidence_flags.append('high')
        
        # Check agent versatility (only if sufficient games)
        if len(agent_pool) >= 3:
            pick_rates = [a['pick_rate'] for a in agent_pool]
            # All agents have sufficient sample size (filtered in _analyze_agent_pool)
            if max(pick_rates) < 0.5:
                traits.append("Versatile agent pool - true flex player")
                confidence_flags.append('sufficient')
        elif agent_pool and len(agent_pool) > 0:
            # Check if one-trick (only if sufficient games on that agent)
            top_agent = agent_pool[0]
            if top_agent['pick_rate'] > 0.8 and top_agent['games_played'] >= self.MIN_GAMES_FOR_TENDENCIES:
                traits.append(f"One-trick {top_agent['agent']} specialist")
                confidence_flags.append('sufficient')
        
        # Determine overall confidence
        if not traits:
            overall_confidence = 'insufficient'
            summary = "Insufficient data for notable trait identification"
        elif all(c in ['high', 'sufficient'] for c in confidence_flags):
            overall_confidence = 'high'
            summary = " | ".join(traits)
        else:
            overall_confidence = 'moderate'
            summary = " | ".join(traits)
        
        return {
            'summary': summary,
            'traits': traits,
            'confidence': overall_confidence,
        }
    
    def _compare_to_team(
        self,
        avg_kills: float,
        avg_deaths: float,
        kd_ratio: float,
        fb_per_match: float,
        aggression_score: float
    ) -> dict:
        """
        Compare player stats to team averages.
        
        Returns dict with comparison metrics.
        """
        if not self._team_averages:
            return {}
        
        def z_score(value: float, mean: float, std: float) -> float:
            if std == 0:
                return 0
            return (value - mean) / std
        
        return {
            'kills_vs_team': round(z_score(
                avg_kills,
                self._team_averages['avg_kills'],
                self._team_averages['std_kills']
            ), 2),
            'deaths_vs_team': round(z_score(
                avg_deaths,
                self._team_averages['avg_deaths'],
                self._team_averages['std_deaths']
            ), 2),
            'kd_vs_team': round(z_score(
                kd_ratio,
                self._team_averages['avg_kd'],
                self._team_averages['std_kd']
            ), 2),
            'first_bloods_vs_team': round(z_score(
                fb_per_match,
                self._team_averages['avg_first_bloods'],
                self._team_averages['std_first_bloods']
            ), 2),
            'aggression_vs_team': round(z_score(
                aggression_score,
                self._team_averages['avg_aggression'],
                self._team_averages['std_aggression']
            ), 2),
        }
    
    def analyze_all_players(self) -> list[dict]:
        """
        Analyze all players on the team.
        
        Returns:
            List of player analysis dicts (empty list if no valid player data)
        """
        if not self._player_stats:
            logger.warning(f"No player stats available for {self.team_name}")
            return []
        
        results = []
        
        for player_name in self._player_stats:
            analysis = self.analyze_player(player_name)
            if 'error' not in analysis:
                results.append(analysis)
        
        if not results:
            logger.warning(f"No valid player analyses generated for {self.team_name}")
        else:
            logger.info(f"Analyzed {len(results)} players for {self.team_name}")
        
        # Sort by aggression score (highest first)
        results.sort(
            key=lambda x: x.get('stats', {}).get('aggression_score', 0),
            reverse=True
        )
        
        # Log output structure
        logger.info("=" * 80)
        logger.info(f"PLAYER ANALYZER - OUTPUT FOR: {self.team_name}")
        logger.info("=" * 80)
        logger.info(f"Total players analyzed: {len(results)}")
        
        for i, player in enumerate(results[:3]):  # Log first 3 players
            logger.info(f"\nPlayer {i+1}: {player.get('player_name', 'Unknown')}")
            logger.info(f"  Role: {player.get('primary_role', 'Unknown')}")
            logger.info(f"  Games: {player.get('games_analyzed', 0)}")
            stats = player.get('stats', {})
            logger.info(f"  K/D: {stats.get('kd_ratio', 0):.2f}, Aggression: {stats.get('aggression_score', 0):.1f}")
            agent_pool = player.get('agent_pool', [])
            logger.info(f"  Agent pool: {len(agent_pool)} agents")
            if agent_pool:
                logger.info(f"    Top agent: {agent_pool[0].get('agent', 'Unknown')} ({agent_pool[0].get('pick_rate', 0):.0%})")
            notable = player.get('notable', {})
            if isinstance(notable, dict):
                logger.info(f"  Notable: {notable.get('summary', 'N/A')[:80]}")
        
        logger.info("=" * 80)
        
        return results
    
    def get_team_composition_summary(self) -> dict:
        """
        Get a summary of the team's overall composition.
        
        Returns:
            Dict with team-wide insights including:
            - team_name: str
            - players_analyzed: int
            - role_distribution: dict
            - star_player: dict
            - entry_player: dict
            - anchor_player: dict
            - team_averages: dict
        """
        all_analyses = self.analyze_all_players()
        
        if not all_analyses:
            logger.warning(f"No player data available for team composition summary of {self.team_name}")
            return {
                'error': 'No player data available',
                'team_name': self.team_name,
                'players_analyzed': 0,
                'role_distribution': {},
                'star_player': {'name': None, 'aggression_score': None},
                'entry_player': {'name': None, 'first_bloods_per_match': None},
                'anchor_player': {'name': None, 'avg_deaths': None},
                'team_averages': {},
            }
        
        # Count primary roles
        role_counts = defaultdict(int)
        for player in all_analyses:
            role = player.get('primary_role', 'Unknown')
            role_counts[role] += 1
        
        # Identify star player (highest aggression)
        star_player = all_analyses[0] if all_analyses else None
        
        # Identify entry player (highest first bloods)
        entry_player = max(
            all_analyses,
            key=lambda x: x.get('stats', {}).get('first_bloods_per_match', 0)
        )
        
        # Identify anchor (lowest deaths)
        anchor_player = min(
            all_analyses,
            key=lambda x: x.get('stats', {}).get('avg_deaths', float('inf'))
        )
        
        return {
            'team_name': self.team_name,
            'players_analyzed': len(all_analyses),
            'role_distribution': dict(role_counts),
            'star_player': {
                'name': star_player['player_name'] if star_player else None,
                'aggression_score': star_player.get('stats', {}).get('aggression_score') if star_player else None,
            },
            'entry_player': {
                'name': entry_player['player_name'],
                'first_bloods_per_match': entry_player.get('stats', {}).get('first_bloods_per_match'),
            },
            'anchor_player': {
                'name': anchor_player['player_name'],
                'avg_deaths': anchor_player.get('stats', {}).get('avg_deaths'),
            },
            'team_averages': self._team_averages,
        }
    
    def get_player_names(self) -> list[str]:
        """Get list of all player names in the dataset."""
        return list(self._player_stats.keys())
