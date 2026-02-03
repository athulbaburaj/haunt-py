"""
Composition Analyzer for Valorant Match Data

Analyzes team compositions across matches including:
- Most played compositions
- Map-specific compositions
- Role distribution patterns
- Recent trend detection
"""

import logging
from typing import Optional
from collections import defaultdict, Counter
from dataclasses import dataclass, field
from datetime import datetime

import numpy as np
import pandas as pd

from .statistical_utils import (
    format_percentage_with_confidence,
    chi_square_test,
    apply_recency_weights,
)

logger = logging.getLogger(__name__)


@dataclass
class CompositionStats:
    """Statistics for a specific 5-agent composition."""
    agents: tuple[str, ...]  # Sorted tuple for consistent hashing
    games_played: int = 0
    wins: int = 0
    maps_played: list = field(default_factory=list)
    match_dates: list = field(default_factory=list)
    
    @property
    def win_rate(self) -> float:
        return self.wins / self.games_played if self.games_played > 0 else 0
    
    def to_dict(self) -> dict:
        return {
            'comp': list(self.agents),
            'games_played': self.games_played,
            'maps': list(set(self.maps_played)),
            'pick_rate': 0,  # Will be calculated later
            'win_rate': round(self.win_rate, 2),
        }


class CompAnalyzer:
    """
    Analyzes team compositions across matches.
    
    Tracks unique 5-agent combinations, map-specific picks,
    role distributions, and recent trends.
    """
    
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
    
    # Standard role distribution
    STANDARD_ROLES = {'Duelist': 1, 'Initiator': 2, 'Controller': 1, 'Sentinel': 1}
    
    # Number of recent matches for trend analysis
    RECENT_MATCH_COUNT = 5
    
    # Statistical thresholds
    MIN_GAMES_FOR_COMP_PATTERN = 1  # Lowered for demo/small sample support
    MIN_GAMES_FOR_TENDENCIES = 1   # Lowered for demo/small sample support
    
    # Lowercase lookup for case-insensitive matching
    AGENT_ROLES_LOWER = {k.lower(): v for k, v in AGENT_ROLES.items()}
    AGENT_NAME_MAP = {k.lower(): k for k in AGENT_ROLES.keys()}
    
    def __init__(self, team_name: str):
        """
        Initialize the composition analyzer.
        
        Args:
            team_name: Name of the team to analyze
        """
        self.team_name = team_name
        self._matches: list[dict] = []
        self._compositions: dict[tuple, CompositionStats] = {}
        self._map_compositions: dict[str, list[tuple]] = defaultdict(list)
        self._games_df: Optional[pd.DataFrame] = None
        
    def load_matches(self, matches: list[dict]) -> None:
        """
        Load match data for analysis.
        
        Args:
            matches: List of match dictionaries from GRID API
        """
        logger.info("=" * 80)
        logger.info(f"COMP ANALYZER - LOADING MATCHES FOR: {self.team_name}")
        logger.info("=" * 80)
        
        self._matches = matches
        logger.info(f"Input: {len(matches)} matches")
        
        self._extract_compositions()
        logger.info(f"Extracted {len(self._compositions)} unique compositions")
        logger.info(f"Total games analyzed: {sum(c.games_played for c in self._compositions.values())}")
        
        # Log top 3 compositions
        sorted_comps = sorted(self._compositions.values(), key=lambda x: x.games_played, reverse=True)
        for i, comp in enumerate(sorted_comps[:3]):
            logger.info(f"  Comp {i+1}: {list(comp.agents)} - {comp.games_played} games, {comp.win_rate:.1%} WR")
        
        logger.info("=" * 80)
    
    def _extract_compositions(self) -> None:
        """Extract all team compositions from matches."""
        self._compositions.clear()
        self._map_compositions.clear()
        
        rows = []
        
        logger.info(f"Starting composition extraction for {self.team_name} from {len(self._matches)} matches")
        
        for match_idx, match in enumerate(self._matches):
            series_id = match.get('series_id', 'unknown')
            start_time = match.get('start_time', '')
            maps_in_match = match.get('maps', [])
            
            logger.info(f"Match {match_idx} (series {series_id}): Found {len(maps_in_match)} maps")
            
            # Extract compositions from maps (where we have game-level player/agent data)
            for map_idx, map_data in enumerate(maps_in_match):
                map_name = map_data.get('map_name', 'Unknown')
                logger.info(f"  Map {map_idx}: {map_name}")
                
                comp = self._extract_comp_from_map(map_data)
                won = self._did_win_map(map_data)
                
                if comp:
                    logger.info(f"    ✓ Extracted composition: {comp}")
                    self._record_composition(comp, map_name, won, start_time, match_idx)
                    rows.append({
                        'match_idx': match_idx,
                        'series_id': series_id,
                        'map_name': map_name,
                        'comp': comp,
                        'won': won,
                        'start_time': start_time,
                    })
                else:
                    logger.warning(f"    ⚠️  Failed to extract composition from {map_name}")
        
        # Build DataFrame for analysis
        self._games_df = pd.DataFrame(rows)
        logger.info(f"Composition extraction complete: {len(self._compositions)} unique compositions, {len(rows)} total games")
    
    def _extract_comp_from_map(self, map_data: dict) -> Optional[tuple]:
        """Extract composition from map game-level data."""
        agents = set()
        
        teams_in_map = map_data.get('teams', [])
        logger.info(f"      Found {len(teams_in_map)} teams in map data")
        
        # Get agents from teams.players in game-level data
        for team_idx, team_data in enumerate(teams_in_map):
            team_name = team_data.get('name', 'Unknown')
            logger.info(f"      Team {team_idx}: {team_name}")
            
            if team_name.lower() == self.team_name.lower():
                logger.info(f"        ✓ Matched target team: {self.team_name}")
                players_in_team = team_data.get('players', [])
                logger.info(f"        Found {len(players_in_team)} players")
                
                for player_idx, player in enumerate(players_in_team):
                    player_name = player.get('name', 'Unknown')
                    agent = player.get('agent', 'Unknown')
                    logger.info(f"          Player {player_idx}: {player_name} on {agent}")
                    
                    if agent and agent != 'Unknown':
                        agents.add(agent)
        
        logger.info(f"      Collected {len(agents)} agents: {agents}")
        
        if len(agents) == 5:
            return tuple(sorted(agents))
        else:
            logger.warning(f"      ⚠️  Expected 5 agents, got {len(agents)}")
            return None
    
    def _did_win_map(self, map_data: dict) -> bool:
        """Check if our team won the map."""
        for team in map_data.get('teams', []):
            if team.get('name', '').lower() == self.team_name.lower():
                return team.get('won', False)
        return False
    
    def _record_composition(
        self, 
        comp: tuple, 
        map_name: str, 
        won: bool, 
        start_time: str,
        match_idx: int
    ) -> None:
        """Record a composition occurrence."""
        if comp not in self._compositions:
            self._compositions[comp] = CompositionStats(agents=comp)
        
        stats = self._compositions[comp]
        stats.games_played += 1
        if won:
            stats.wins += 1
        stats.maps_played.append(map_name)
        stats.match_dates.append((match_idx, start_time))
        
        # Record map-specific composition
        self._map_compositions[map_name].append(comp)
    
    def analyze(self) -> dict:
        """
        Run full composition analysis.
        
        Returns:
            Dictionary with composition insights including:
            - team_name: str
            - total_games_analyzed: int
            - unique_compositions: int
            - most_played: list
            - map_specific: dict
            - role_distribution: dict
            - unusual_comps: list
            - trends: dict
        """
        if not self._compositions:
            logger.warning(f"No composition data loaded for {self.team_name}")
            return {
                'team_name': self.team_name,
                'total_games_analyzed': 0,
                'unique_compositions': 0,
                'most_played': [],
                'map_specific': {},
                'role_distribution': {
                    'by_role': {},
                    'standard_deviation': {},
                },
                'unusual_comps': [],
                'trends': {
                    'new_compositions': [],
                    'dropped_compositions': [],
                    'new_agents': [],
                    'dropped_agents': [],
                    'map_specific_changes': {},
                    'is_experimenting': False,
                    'meta_shift_detected': False,
                    'summary': 'No composition data available',
                },
            }
        
        result = {
            'team_name': self.team_name,
            'total_games_analyzed': sum(c.games_played for c in self._compositions.values()),
            'unique_compositions': len(self._compositions),
            'most_played': self._get_most_played_comps(),
            'map_specific': self._get_map_specific_comps(),
            'role_distribution': self._analyze_role_distribution(),
            'unusual_comps': self._find_unusual_comps(),
            'trends': self._analyze_trends(),
        }
        
        # Log output structure
        logger.info("=" * 80)
        logger.info(f"COMP ANALYZER - OUTPUT FOR: {self.team_name}")
        logger.info("=" * 80)
        logger.info(f"Total games analyzed: {result['total_games_analyzed']}")
        logger.info(f"Unique compositions: {result['unique_compositions']}")
        logger.info(f"Most played compositions: {len(result['most_played'])}")
        for i, comp in enumerate(result['most_played']):
            logger.info(f"  #{i+1}: {comp.get('comp', [])} - {comp.get('games_played', 0)} games, {comp.get('pick_rate', 0):.0%} pick, {comp.get('win_rate', 0):.0%} WR")
        logger.info(f"Map-specific compositions: {len(result['map_specific'])} maps")
        for map_name, comp_data in list(result['map_specific'].items())[:3]:
            logger.info(f"  {map_name}: {comp_data.get('comp', [])} ({comp_data.get('times_played', 0)} games)")
        logger.info(f"Unusual compositions: {len(result['unusual_comps'])}")
        trends = result['trends']
        logger.info(f"Trends: {trends.get('summary', 'N/A')}")
        logger.info("=" * 80)
        
        return result
    
    def _get_most_played_comps(self, top_n: int = 3) -> list[dict]:
        """
        Get the most frequently played compositions with confidence intervals.
        
        Args:
            top_n: Number of top compositions to return
            
        Returns:
            List of top composition dicts with confidence metrics
        """
        total_games = sum(c.games_played for c in self._compositions.values())
        
        # Filter compositions with sufficient sample size
        significant_comps = [
            c for c in self._compositions.values()
            if c.games_played >= self.MIN_GAMES_FOR_COMP_PATTERN
        ]
        
        # Sort by games played
        sorted_comps = sorted(
            significant_comps,
            key=lambda x: x.games_played,
            reverse=True
        )
        
        result = []
        for comp_stats in sorted_comps[:top_n]:
            # Calculate pick rate with confidence
            pick_stats = format_percentage_with_confidence(
                comp_stats.games_played,
                total_games,
                min_sample_size=self.MIN_GAMES_FOR_TENDENCIES
            )
            
            # Calculate win rate with confidence
            win_stats = format_percentage_with_confidence(
                comp_stats.wins,
                comp_stats.games_played,
                min_sample_size=self.MIN_GAMES_FOR_COMP_PATTERN
            )
            
            comp_dict = comp_stats.to_dict()
            comp_dict['pick_rate'] = pick_stats['percentage']
            comp_dict['pick_rate_ci'] = (pick_stats['ci_lower'], pick_stats['ci_upper'])
            comp_dict['pick_confidence'] = pick_stats['confidence']
            comp_dict['win_rate'] = win_stats['percentage']
            comp_dict['win_rate_ci'] = (win_stats['ci_lower'], win_stats['ci_upper'])
            comp_dict['win_confidence'] = win_stats['confidence']
            comp_dict['role_breakdown'] = self._get_role_breakdown(comp_stats.agents)
            result.append(comp_dict)
        
        return result
    
    def _get_role_breakdown(self, agents: tuple) -> dict:
        """Get role distribution for a composition."""
        roles = defaultdict(int)
        for agent in agents:
            role = self.AGENT_ROLES_LOWER.get(agent.lower(), 'Unknown')
            roles[role] += 1
        return dict(roles)
    
    def _get_map_specific_comps(self) -> dict:
        """
        Get the most common composition for each map with confidence intervals.
        
        Returns:
            Dict mapping map name to preferred composition with confidence metrics
        """
        result = {}
        
        for map_name, comps in self._map_compositions.items():
            if not comps:
                continue
            
            total_map_games = len(comps)
            
            # Skip maps with insufficient data
            if total_map_games < self.MIN_GAMES_FOR_COMP_PATTERN:
                continue
            
            # Find most common comp for this map
            comp_counter = Counter(comps)
            most_common = comp_counter.most_common(1)
            
            if most_common:
                top_comp, count = most_common[0]
                
                # Only report if this comp was played enough times
                if count >= self.MIN_GAMES_FOR_COMP_PATTERN:
                    # Calculate pick rate with confidence
                    pick_stats = format_percentage_with_confidence(
                        count,
                        total_map_games,
                        min_sample_size=self.MIN_GAMES_FOR_COMP_PATTERN
                    )
                    
                    # Get win rate for this comp on this map
                    comp_stats = self._compositions.get(top_comp)
                    if comp_stats:
                        # Calculate wins on this specific map
                        map_wins = sum(1 for i, m in enumerate(comp_stats.maps_played) 
                                     if m == map_name and i < len(comp_stats.match_dates))
                        win_stats = format_percentage_with_confidence(
                            map_wins,
                            count,
                            min_sample_size=self.MIN_GAMES_FOR_COMP_PATTERN
                        )
                    else:
                        win_stats = {'percentage': 0, 'confidence': 'no_data'}
                    
                    result[map_name] = {
                        'comp': list(top_comp),
                        'times_played': count,
                        'pick_rate': pick_stats['percentage'],
                        'pick_rate_ci': (pick_stats['ci_lower'], pick_stats['ci_upper']),
                        'pick_confidence': pick_stats['confidence'],
                        'win_rate': win_stats['percentage'],
                        'win_confidence': win_stats.get('confidence', 'no_data'),
                        'role_breakdown': self._get_role_breakdown(top_comp),
                        'total_map_games': total_map_games,
                    }
        
        return result
    
    def _analyze_role_distribution(self) -> dict:
        """
        Analyze role distribution across all compositions.
        
        Returns:
            Dict with role distribution statistics
        """
        role_counts = defaultdict(list)
        
        for comp_stats in self._compositions.values():
            breakdown = self._get_role_breakdown(comp_stats.agents)
            
            for role in ['Duelist', 'Initiator', 'Controller', 'Sentinel']:
                count = breakdown.get(role, 0)
                # Weight by games played
                role_counts[role].extend([count] * comp_stats.games_played)
        
        averages = {}
        for role, counts in role_counts.items():
            if counts:
                averages[role] = {
                    'average': round(np.mean(counts), 2),
                    'min': min(counts),
                    'max': max(counts),
                    'most_common': Counter(counts).most_common(1)[0][0],
                }
        
        return {
            'by_role': averages,
            'standard_deviation': {
                role: round(np.std(counts), 2) if counts else 0
                for role, counts in role_counts.items()
            },
        }
    
    def _find_unusual_comps(self) -> list[dict]:
        """
        Find compositions with unusual role distributions (with sufficient sample size).
        
        Returns:
            List of unusual compositions with explanations and confidence
        """
        unusual = []
        
        for comp_stats in self._compositions.values():
            # Only report unusual comps if played enough times
            if comp_stats.games_played < self.MIN_GAMES_FOR_COMP_PATTERN:
                continue
            
            breakdown = self._get_role_breakdown(comp_stats.agents)
            issues = []
            
            # Check for unusual distributions
            duelists = breakdown.get('Duelist', 0)
            initiators = breakdown.get('Initiator', 0)
            controllers = breakdown.get('Controller', 0)
            sentinels = breakdown.get('Sentinel', 0)
            
            if duelists >= 3:
                issues.append(f"Triple duelist ({duelists})")
            elif duelists == 0:
                issues.append("No duelist")
            
            if controllers == 0:
                issues.append("No controller/smokes")
            elif controllers >= 2:
                issues.append(f"Double controller ({controllers})")
            
            if sentinels == 0:
                issues.append("No sentinel")
            elif sentinels >= 2:
                issues.append(f"Double sentinel ({sentinels})")
            
            if initiators >= 3:
                issues.append(f"Triple initiator ({initiators})")
            elif initiators == 0:
                issues.append("No initiator")
            
            if issues:
                # Calculate win rate with confidence
                win_stats = format_percentage_with_confidence(
                    comp_stats.wins,
                    comp_stats.games_played,
                    min_sample_size=self.MIN_GAMES_FOR_COMP_PATTERN
                )
                
                unusual.append({
                    'comp': list(comp_stats.agents),
                    'role_breakdown': breakdown,
                    'games_played': comp_stats.games_played,
                    'win_rate': win_stats['percentage'],
                    'win_rate_ci': (win_stats['ci_lower'], win_stats['ci_upper']),
                    'win_confidence': win_stats['confidence'],
                    'issues': issues,
                    'classification': self._classify_unusual_comp(breakdown),
                })
        
        return unusual
    
    def _classify_unusual_comp(self, breakdown: dict) -> str:
        """Classify the type of unusual composition."""
        duelists = breakdown.get('Duelist', 0)
        controllers = breakdown.get('Controller', 0)
        
        if duelists >= 3:
            return "Hyper-aggressive"
        elif duelists == 0:
            return "Supportive/Tactical"
        elif controllers >= 2:
            return "Control-heavy"
        elif controllers == 0:
            return "Lurk-based/No smokes"
        else:
            return "Non-standard"
    
    def _analyze_trends(self) -> dict:
        """
        Analyze recent trends vs historical patterns.
        
        Returns:
            Dict with trend analysis including:
            - new_compositions: list
            - dropped_compositions: list
            - new_agents: list
            - dropped_agents: list
            - map_specific_changes: dict
            - is_experimenting: bool
            - meta_shift_detected: bool
            - summary: str
        """
        if self._games_df is None or self._games_df.empty:
            logger.info(f"Insufficient data for trend analysis for {self.team_name}")
            return {
                'error': 'Insufficient data for trend analysis',
                'new_compositions': [],
                'dropped_compositions': [],
                'new_agents': [],
                'dropped_agents': [],
                'map_specific_changes': {},
                'is_experimenting': False,
                'meta_shift_detected': False,
                'summary': 'Insufficient data for trend analysis',
            }
        
        total_games = len(self._games_df)
        
        if total_games < self.RECENT_MATCH_COUNT + 2:
            logger.info(f"Not enough matches for trend comparison for {self.team_name}: {total_games} games")
            return {
                'message': 'Not enough matches for trend comparison',
                'new_compositions': [],
                'dropped_compositions': [],
                'new_agents': [],
                'dropped_agents': [],
                'map_specific_changes': {},
                'is_experimenting': False,
                'meta_shift_detected': False,
                'summary': f'Only {total_games} games available - need at least {self.RECENT_MATCH_COUNT + 2} for trend analysis',
            }
        
        # Split into recent and historical
        df_sorted = self._games_df.sort_values('match_idx', ascending=False)
        recent_df = df_sorted.head(self.RECENT_MATCH_COUNT)
        historical_df = df_sorted.iloc[self.RECENT_MATCH_COUNT:]
        
        # Get compositions in each period
        recent_comps = set(tuple(c) if isinstance(c, list) else c for c in recent_df['comp'])
        historical_comps = set(tuple(c) if isinstance(c, list) else c for c in historical_df['comp'])
        
        # Find new compositions
        new_comps = recent_comps - historical_comps
        dropped_comps = historical_comps - recent_comps
        
        # Analyze agent changes
        recent_agents = set()
        historical_agents = set()
        
        for comp in recent_comps:
            recent_agents.update(comp)
        for comp in historical_comps:
            historical_agents.update(comp)
        
        new_agents = recent_agents - historical_agents
        dropped_agents = historical_agents - recent_agents
        
        # Analyze map-specific changes
        map_trends = {}
        for map_name in self._map_compositions:
            map_df = self._games_df[self._games_df['map_name'] == map_name]
            if len(map_df) >= 3:
                recent_map = map_df.sort_values('match_idx', ascending=False).head(2)
                historical_map = map_df.iloc[2:]
                
                if not recent_map.empty and not historical_map.empty:
                    recent_map_comps = set(recent_map['comp'])
                    historical_map_comps = set(historical_map['comp'])
                    
                    if recent_map_comps != historical_map_comps:
                        map_trends[map_name] = {
                            'recent_comp': list(list(recent_map_comps)[0]) if recent_map_comps else None,
                            'changed_from': list(list(historical_map_comps)[0]) if historical_map_comps else None,
                        }
        
        # Generate trend summary
        trend_summary = self._generate_trend_summary(
            new_comps, dropped_comps, new_agents, dropped_agents, map_trends
        )
        
        return {
            'new_compositions': [list(c) for c in new_comps],
            'dropped_compositions': [list(c) for c in dropped_comps],
            'new_agents': list(new_agents),
            'dropped_agents': list(dropped_agents),
            'map_specific_changes': map_trends,
            'is_experimenting': len(new_comps) > 0 or len(new_agents) > 0,
            'meta_shift_detected': len(new_agents) >= 2 or len(new_comps) >= 2,
            'summary': trend_summary,
        }
    
    def _generate_trend_summary(
        self,
        new_comps: set,
        dropped_comps: set,
        new_agents: set,
        dropped_agents: set,
        map_trends: dict
    ) -> str:
        """Generate a human-readable trend summary."""
        parts = []
        
        if new_agents:
            agents_str = ', '.join(new_agents)
            parts.append(f"Recently added {agents_str} to agent pool")
        
        if dropped_agents:
            agents_str = ', '.join(dropped_agents)
            parts.append(f"Stopped playing {agents_str}")
        
        if map_trends:
            for map_name, changes in map_trends.items():
                if changes.get('recent_comp'):
                    # Find the new agent in recent comp that wasn't in old
                    recent = set(changes['recent_comp'])
                    old = set(changes.get('changed_from', []))
                    new_picks = recent - old
                    if new_picks:
                        parts.append(
                            f"Added {', '.join(new_picks)} to {map_name} comp (last 2 matches)"
                        )
        
        if not parts:
            if new_comps:
                parts.append("Experimenting with new team compositions")
            else:
                parts.append("Consistent composition usage - no major changes")
        
        return " | ".join(parts)
    
    def get_composition_history(self) -> list[dict]:
        """
        Get chronological history of compositions played.
        
        Returns:
            List of compositions in order played
        """
        if self._games_df is None or self._games_df.empty:
            return []
        
        df_sorted = self._games_df.sort_values('match_idx')
        
        history = []
        for _, row in df_sorted.iterrows():
            history.append({
                'match_index': row['match_idx'],
                'map': row['map_name'],
                'comp': list(row['comp']),
                'result': 'Win' if row['won'] else 'Loss',
                'date': row.get('start_time', ''),
            })
        
        return history
    
    def compare_compositions(self, comp1: list[str], comp2: list[str]) -> dict:
        """
        Compare two compositions.
        
        Args:
            comp1: First composition (list of agent names)
            comp2: Second composition (list of agent names)
            
        Returns:
            Comparison dict
        """
        set1 = set(comp1)
        set2 = set(comp2)
        
        shared = set1 & set2
        only_in_1 = set1 - set2
        only_in_2 = set2 - set1
        
        roles1 = self._get_role_breakdown(tuple(comp1))
        roles2 = self._get_role_breakdown(tuple(comp2))
        
        return {
            'shared_agents': list(shared),
            'unique_to_first': list(only_in_1),
            'unique_to_second': list(only_in_2),
            'similarity': len(shared) / 5,
            'role_comparison': {
                'first': roles1,
                'second': roles2,
            }
        }
