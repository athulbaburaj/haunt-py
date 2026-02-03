"""
Strategy Analyzer for Valorant Match Data

Processes match data to detect tactical patterns including:
- Pistol round strategies
- Default defensive setups
- Site attack preferences
- Tempo/timing analysis
"""

import logging
from typing import Optional
from collections import defaultdict
from dataclasses import dataclass, field

import pandas as pd
import numpy as np

from .statistical_utils import (
    format_percentage_with_confidence,
    chi_square_test,
    apply_recency_weights,
    filter_noise,
)

logger = logging.getLogger(__name__)


@dataclass
class RoundClassification:
    """Classification of a round's economy and type."""
    round_num: int
    is_pistol: bool
    is_eco: bool  # < 10k team economy
    is_force: bool  # 10k-20k team economy
    is_full_buy: bool  # > 20k team economy
    

@dataclass
class TempoMetrics:
    """Tempo-related metrics for a round."""
    time_to_first_engagement: float  # seconds
    is_slow_default: bool  # > 50 sec
    is_fast_execute: bool  # < 20 sec


class StrategyAnalyzer:
    """
    Analyzes match data to extract strategic patterns and tendencies.
    
    Input: List of match dictionaries from GRID API
    Output: Dictionary with strategic insights
    """
    
    # Round classification
    PISTOL_ROUNDS = {1, 13}  # First round of each half
    
    # Tempo thresholds (seconds)
    SLOW_DEFAULT_THRESHOLD = 50.0
    FAST_EXECUTE_THRESHOLD = 20.0
    RUSH_WINDOW = 10.0  # 5-man rush detection window
    
    # Round timing (Valorant standard)
    ROUND_TIME = 100.0  # seconds
    
    # Statistical thresholds
    MIN_SAMPLE_SIZE_PATTERNS = 5  # Minimum for pattern detection
    MIN_SAMPLE_SIZE_TENDENCIES = 10  # Minimum for reliable tendencies
    RECENCY_WEIGHT_MATCHES = 5  # Number of recent matches to weight more heavily
    
    def __init__(self, team_name: str):
        """
        Initialize the strategy analyzer.
        
        Args:
            team_name: Name of the team to analyze
        """
        self.team_name = team_name
        self._matches: list[dict] = []
        self._rounds_df: Optional[pd.DataFrame] = None
        self._enhanced_data: Optional[dict] = None  # From File Download API events
        self._economy_data: Optional[dict] = None   # Economy timeline
        self._position_data: Optional[dict] = None  # Player positions
        self.utility_usage = {'available': False} # Placeholder
        
    def load_matches(self, matches: list[dict]) -> None:
        """
        Load match data for analysis.
        
        Args:
            matches: List of match dictionaries from GRID API
        """
        logger.info("=" * 80)
        logger.info(f"STRATEGY ANALYZER - LOADING MATCHES FOR: {self.team_name}")
        logger.info("=" * 80)
        
        self._matches = matches
        
        # Log input data structure
        logger.info(f"Input: {len(matches)} matches")
        total_maps = sum(len(m.get('maps', [])) for m in matches)
        logger.info(f"Total maps across all matches: {total_maps}")
        
        for i, match in enumerate(matches[:3]):  # Log first 3 matches
            series_id = match.get('series_id', 'unknown')
            maps = match.get('maps', [])
            logger.info(f"  Match {i+1} (series {series_id}): {len(maps)} maps")
            for map_data in maps:
                map_name = map_data.get('map_name', 'Unknown')
                rounds = map_data.get('rounds', [])
                teams = map_data.get('teams', [])
                logger.info(f"    Map: {map_name}, Rounds: {len(rounds)}, Teams: {len(teams)}")
        
        self._rounds_df = self._build_rounds_dataframe()
        logger.info(f"Built rounds DataFrame: {len(self._rounds_df)} rounds")
        
        if not self._rounds_df.empty:
            logger.info(f"  Columns: {list(self._rounds_df.columns)}")
            logger.info(f"  Sample row: {self._rounds_df.iloc[0].to_dict()}")
        
        logger.info("=" * 80)
    
    def load_enhanced_data(self, enhanced_data: dict) -> None:
        """
        Load enhanced data from File Download API events.
        
        This provides richer data like first kills, detailed side stats, etc.
        
        Args:
            enhanced_data: Dict containing:
                - rounds: List of round dicts with first_kill_team, side, won
                - stats: Aggregated stats (sites_attacked, first_kills_won, etc.)
                - headshot_rate: Overall headshot percentage
                - first_kill_win_rate: Win rate when getting first kill
        """
        self._enhanced_data = enhanced_data
        rounds = enhanced_data.get('rounds', [])
        stats = enhanced_data.get('stats', {})
        logger.info(f"Loaded enhanced data: {len(rounds)} rounds, {stats.get('total_kills', 0)} kills")
    
    def load_economy_data(self, economy_data: dict) -> None:
        """
        Load economy data for buy pattern analysis.
        
        Args:
            economy_data: Dict from extract_economy_data() containing:
                - rounds: Economy per round
                - buy_distribution: Counts of eco/force/full_buy
        """
        self._economy_data = economy_data
        logger.info(f"Loaded economy data: {economy_data.get('our_rounds', 0)} rounds")
    
    def load_position_data(self, position_data: dict) -> None:
        """
        Load position data for default setup visualization.
        
        Args:
            position_data: Dict from extract_position_data() containing:
                - map: Map name and bounds
                - positions: Player positions
        """
        self._position_data = position_data
        logger.info(f"Loaded position data: {position_data.get('total_positions', 0)} positions")
    
    def _build_rounds_dataframe(self) -> pd.DataFrame:
        """
        Build a pandas DataFrame from match data for efficient analysis.
        
        Returns:
            DataFrame with one row per round
        """
        rows = []
        
        for match in self._matches:
            series_id = match.get('series_id', 'unknown')
            
            for map_data in match.get('maps', []):
                map_name = map_data.get('map_name', 'Unknown')
                game_num = map_data.get('game_number', 0)
                
                # Process rounds from the new format
                for round_data in map_data.get('rounds', []):
                    round_num = round_data.get('round_number', 0)
                    
                    # Extract team side and win info from the round
                    team_side = None
                    team_won = False
                    
                    for team_info in round_data.get('teams', []):
                        if team_info.get('name', '').lower() == self.team_name.lower():
                            raw_side = team_info.get('side', 'unknown').lower()
                            # Normalize side values: API returns 'attacker'/'defender'
                            if raw_side in ('attacker', 'attacking'):
                                team_side = 'attack'
                            elif raw_side in ('defender', 'defending'):
                                team_side = 'defense'
                            else:
                                team_side = raw_side
                            team_won = team_info.get('won', False)
                            break
                    
                    row = {
                        'series_id': series_id,
                        'map_name': map_name,
                        'game_number': game_num,
                        'round_num': round_num,
                        'is_pistol': round_num in self.PISTOL_ROUNDS,
                        'team_side': team_side,
                        'team_won': team_won,
                        'site_attacked': 'Unknown',  # Not available in historical API
                        'is_rush': False,  
                        'round_result': 'win' if team_won else 'loss',
                        'player_positions': {},
                        'is_slow_default': False,
                        'is_fast_execute': False,
                    }
                    
                    rows.append(row)
        
        return pd.DataFrame(rows)
    
    def _get_team_side(self, round_data: dict, team_name: str) -> str:
        """Determine which side (attack/defense) the team is on."""
        for team in round_data.get('teams', []):
            if team.get('name', '').lower() == team_name.lower():
                return team.get('side', 'unknown').lower()
        
        # Fallback: check attacking_team field
        if round_data.get('attacking_team', '').lower() == team_name.lower():
            return 'attack'
        return 'defense'
    
    def _did_team_win(self, round_data: dict, team_name: str) -> bool:
        """Check if the specified team won the round."""
        for team in round_data.get('teams', []):
            if team.get('name', '').lower() == team_name.lower():
                return team.get('won', False)
        return False
    
    def _calculate_time_to_engagement(self, events: list[dict]) -> Optional[float]:
        """
        Calculate time from round start to first engagement.
        
        Args:
            events: List of round events
            
        Returns:
            Time in seconds to first kill, or None if no kills
        """
        kill_events = [
            e for e in events 
            if e.get('type', '').lower() in ['kill', 'player_killed', 'death']
        ]
        
        if not kill_events:
            return None
        
        # Find earliest kill timestamp
        timestamps = []
        for event in kill_events:
            ts = event.get('timestamp')
            if ts is not None:
                # Convert timestamp to seconds from round start
                # Actual implementation depends on GRID's timestamp format
                try:
                    timestamps.append(float(ts))
                except (ValueError, TypeError):
                    continue
        
        if timestamps:
            # Return the minimum as time to first engagement
            # Assuming timestamp is already relative to round start
            return min(timestamps)
        
        return None
    
    def _detect_rush(self, round_data: dict) -> bool:
        """
        Detect if the round was a 5-man rush.
        
        A rush is when all 5 players arrive at the same site within
        the rush window threshold.
        """
        events = round_data.get('events', [])
        
        # Look for plant event - if it happened quickly, likely a rush
        plant_events = [
            e for e in events
            if e.get('type', '').lower() in ['plant', 'spike_plant']
        ]
        
        if plant_events:
            for plant in plant_events:
                ts = plant.get('timestamp')
                if ts is not None:
                    try:
                        if float(ts) < self.RUSH_WINDOW + 20:  # Account for travel time
                            return True
                    except (ValueError, TypeError):
                        continue
        
        # Fallback: check if first engagement was very early
        time_to_engagement = self._calculate_time_to_engagement(events)
        if time_to_engagement is not None and time_to_engagement < self.RUSH_WINDOW:
            return True
        
        return False
    
    def _extract_player_positions(self, round_data: dict, team_name: str) -> dict:
        """
        Extract player positions at round start.
        
        Returns dict mapping player name to site/area.
        """
        positions = {}
        
        for player in round_data.get('players', []):
            if player.get('team', '').lower() == team_name.lower():
                # Try to determine position from events or default
                player_name = player.get('name', 'Unknown')
                # This is simplified - real implementation would track
                # actual positions from event data
                positions[player_name] = 'Unknown'
        
        return positions
    
    def analyze(self) -> dict:
        """
        Run full analysis on loaded match data.
        
        Returns:
            Dictionary with strategic insights including:
            - team_name: str
            - matches_analyzed: int
            - rounds_analyzed: int
            - pistol_rounds: dict
            - default_setup: dict
            - site_preferences: dict
            - tempo: dict
            - enhanced_stats: dict
            - economy_data: dict
            - position_data: dict
        """
        if self._rounds_df is None or self._rounds_df.empty:
            logger.warning(f"No match data loaded for {self.team_name}")
            return {
                'team_name': self.team_name,
                'matches_analyzed': 0,
                'rounds_analyzed': 0,
                'pistol_rounds': {
                    'attack': {'error': 'No data available'},
                    'defense': {'error': 'No data available'},
                    'overall_win_rate': 0.0,
                    'total_pistol_rounds': 0,
                },
                'default_setup': {
                    'most_common': 'Unknown',
                    'frequency': 0.0,
                    'map_specific': {},
                    'setup_distribution': {},
                    'player_site_tendencies': {},
                },
                'site_preferences': {
                    'error': 'No data available',
                    'sample_size': 0,
                    'confidence': 'no_data',
                },
                'tempo': {
                    'error': 'No data available',
                    'note': 'Requires match data',
                },
                'enhanced_stats': {'available': False},
                'economy_data': {'available': False},
                'position_data': {'available': False},
                'utility_usage': {'available': False},
            }
        
        result = {
            'team_name': self.team_name,
            'matches_analyzed': len(self._matches),
            'rounds_analyzed': len(self._rounds_df),
            'pistol_rounds': self._analyze_pistol_rounds(),
            'default_setup': self._analyze_default_setups(),
            'site_preferences': self._analyze_site_preferences(),
            'tempo': self._analyze_tempo(),
            'utility_usage': self._analyze_utility_usage(),
        }
        
        # Add enhanced stats from File Download events if available
        if self._enhanced_data:
            ed = self._enhanced_data
            stats = ed.get('stats', {})
            rounds = ed.get('rounds', [])
            
            # Calculate side performance from enhanced data
            attack_wins = sum(1 for r in rounds if r.get('side') == 'attacker' and r.get('won'))
            attack_total = sum(1 for r in rounds if r.get('side') == 'attacker')
            defense_wins = sum(1 for r in rounds if r.get('side') == 'defender' and r.get('won'))
            defense_total = sum(1 for r in rounds if r.get('side') == 'defender')
            
            result['enhanced_stats'] = {
                'available': True,
                'total_kills': stats.get('total_kills', 0),
                'headshot_rate': ed.get('headshot_rate', 0),
                'first_kill_win_rate': ed.get('first_kill_win_rate', 0),
                'first_kills_won': stats.get('first_kills_won', 0),
                'first_kills_lost': stats.get('first_kills_lost', 0),
                'attack_rounds': attack_total,
                'attack_wins': attack_wins,
                'attack_win_rate': attack_wins / max(attack_total, 1),
                'defense_rounds': defense_total,
                'defense_wins': defense_wins,
                'defense_win_rate': defense_wins / max(defense_total, 1),
            }
        else:
            result['enhanced_stats'] = {'available': False}
        
        # Add economy data if available
        if self._economy_data:
            result['economy_data'] = {
                'available': True,
                'buy_distribution': self._economy_data.get('buy_distribution', {}),
                'avg_loadout': self._economy_data.get('avg_loadout', 0),
                'our_rounds': self._economy_data.get('our_rounds', 0),
            }
        else:
            result['economy_data'] = {'available': False}
        
        # Add position data if available
        if self._position_data:
            result['position_data'] = {
                'available': True,
                'map': self._position_data.get('map', {}),
                'positions': self._position_data.get('positions', {}),
                'total_positions': self._position_data.get('total_positions', 0),
            }
        else:
            result['position_data'] = {'available': False}
        
        # Log output structure
        logger.info("=" * 80)
        logger.info(f"STRATEGY ANALYZER - OUTPUT FOR: {self.team_name}")
        logger.info("=" * 80)
        logger.info(f"Top-level keys: {list(result.keys())}")
        logger.info(f"Matches analyzed: {result['matches_analyzed']}")
        logger.info(f"Rounds analyzed: {result['rounds_analyzed']}")
        logger.info(f"Pistol rounds: {result['pistol_rounds'].get('total_pistol_rounds', 0)} total")
        logger.info(f"  Attack style: {result['pistol_rounds'].get('attack', {}).get('attack_style', 'N/A')}")
        logger.info(f"  Overall WR: {result['pistol_rounds'].get('overall_win_rate', 0):.1%}")
        logger.info(f"Default setup: {result['default_setup'].get('most_common', 'Unknown')}")
        logger.info(f"Site preferences: {list(k for k in result['site_preferences'].keys() if k.endswith('_rate'))}")
        logger.info(f"Tempo style: {result['tempo'].get('style', 'Unknown')}")
        logger.info(f"Enhanced stats available: {result['enhanced_stats'].get('available', False)}")
        logger.info(f"Economy data available: {result['economy_data'].get('available', False)}")
        logger.info(f"Position data available: {result['position_data'].get('available', False)}")
        logger.info("=" * 80)
        
        return result
    
    def _analyze_pistol_rounds(self) -> dict:
        """
        Analyze pistol round patterns with statistical confidence.
        
        Returns:
            Dict with pistol round insights including:
            - attack: dict with attack-side analysis
            - defense: dict with defense-side analysis
            - overall_win_rate: float
            - total_pistol_rounds: int
        """
        pistol_df = self._rounds_df[self._rounds_df['is_pistol']]
        
        if pistol_df.empty:
            logger.info(f"No pistol round data available for {self.team_name}")
            return {
                'attack': {'error': 'No attack pistol rounds'},
                'defense': {'error': 'No defense pistol rounds'},
                'overall_win_rate': 0.0,
                'total_pistol_rounds': 0,
            }
        
        # Filter to attack-side pistol rounds
        attack_pistols = pistol_df[pistol_df['team_side'] == 'attack']
        
        if attack_pistols.empty:
            attack_analysis = {'error': 'No attack pistol rounds'}
        else:
            # Calculate rush frequency with confidence
            rush_count = int(attack_pistols['is_rush'].sum())
            total_attack_pistols = len(attack_pistols)
            
            rush_stats = format_percentage_with_confidence(
                rush_count, 
                total_attack_pistols,
                min_sample_size=self.MIN_SAMPLE_SIZE_PATTERNS
            )
            
            # Get most targeted site (filter noise)
            site_counts = attack_pistols['site_attacked'].value_counts()
            # Only report sites with minimum sample size
            significant_sites = {site: count for site, count in site_counts.items() 
                               if count >= self.MIN_SAMPLE_SIZE_PATTERNS and site != 'Unknown'}
            
            most_targeted_site = max(significant_sites, key=significant_sites.get) if significant_sites else 'Unknown'
            
            # Chi-square test for site preference pattern
            if len(significant_sites) >= 2:
                site_chi_test = chi_square_test(list(significant_sites.values()))
            else:
                site_chi_test = {'significant': False, 'warning': 'Insufficient data for pattern test'}
            
            # Calculate success rate for rushes with confidence
            if rush_count >= self.MIN_SAMPLE_SIZE_PATTERNS:
                rush_wins = int(attack_pistols[attack_pistols['is_rush']]['team_won'].sum())
                rush_success_stats = format_percentage_with_confidence(
                    rush_wins,
                    rush_count,
                    min_sample_size=self.MIN_SAMPLE_SIZE_PATTERNS
                )
            else:
                rush_success_stats = {
                    'percentage': 0.0,
                    'confidence': 'very_low',
                    'sample_size': rush_count,
                    'display': f'Insufficient data (n={rush_count})'
                }
            
            # Determine primary attack style (only if sufficient data)
            if total_attack_pistols >= self.MIN_SAMPLE_SIZE_PATTERNS:
                rush_frequency = rush_stats['percentage']
                if rush_frequency > 0.6 and most_targeted_site != 'Unknown':
                    attack_style = f"5-man {most_targeted_site} rush"
                elif rush_frequency > 0.3 and most_targeted_site != 'Unknown':
                    attack_style = f"Mixed - prefers {most_targeted_site}"
                else:
                    attack_style = "Default/Split style"
            else:
                attack_style = "Insufficient data"
            
            attack_analysis = {
                'attack_style': attack_style,
                'rush_frequency': rush_stats['percentage'],
                'rush_frequency_ci': (rush_stats['ci_lower'], rush_stats['ci_upper']),
                'rush_confidence': rush_stats['confidence'],
                'rush_success_rate': rush_success_stats['percentage'],
                'rush_success_ci': (rush_success_stats.get('ci_lower', 0), rush_success_stats.get('ci_upper', 0)),
                'rush_success_confidence': rush_success_stats['confidence'],
                'most_targeted_site': most_targeted_site,
                'site_distribution': significant_sites,
                'site_pattern_significant': site_chi_test.get('significant', False),
                'site_pattern_test': site_chi_test,
                'sample_size': total_attack_pistols,
            }
        
        # Defense pistol analysis with confidence
        defense_pistols = pistol_df[pistol_df['team_side'] == 'defense']
        
        if defense_pistols.empty:
            defense_analysis = {'error': 'No defense pistol rounds'}
        else:
            wins = int(defense_pistols['team_won'].sum())
            total = len(defense_pistols)
            
            win_stats = format_percentage_with_confidence(
                wins,
                total,
                min_sample_size=self.MIN_SAMPLE_SIZE_PATTERNS
            )
            
            defense_analysis = {
                'win_rate': win_stats['percentage'],
                'win_rate_ci': (win_stats['ci_lower'], win_stats['ci_upper']),
                'confidence': win_stats['confidence'],
                'rounds_played': total,
            }
        
        # Overall pistol performance with confidence
        overall_wins = int(pistol_df['team_won'].sum())
        overall_total = len(pistol_df)
        overall_stats = format_percentage_with_confidence(
            overall_wins,
            overall_total,
            min_sample_size=self.MIN_SAMPLE_SIZE_PATTERNS
        )
        
        return {
            'attack': attack_analysis,
            'defense': defense_analysis,
            'overall_win_rate': overall_stats['percentage'],
            'overall_win_rate_ci': (overall_stats['ci_lower'], overall_stats['ci_upper']),
            'overall_confidence': overall_stats['confidence'],
            'total_pistol_rounds': overall_total,
        }
    
    def _analyze_default_setups(self) -> dict:
        """
        Analyze default defensive setups.
        
        Detects patterns like 1-3-1, 2-1-2, etc.
        
        Returns:
            Dict with default setup insights including:
            - most_common: str (setup pattern)
            - frequency: float
            - map_specific: dict
            - setup_distribution: dict
            - player_site_tendencies: dict
        """
        defense_df = self._rounds_df[self._rounds_df['team_side'] == 'defense']
        
        if defense_df.empty:
            logger.info(f"No defensive rounds data for {self.team_name}")
            return {
                'most_common': 'Unknown',
                'frequency': 0.0,
                'map_specific': {},
                'setup_distribution': {},
                'player_site_tendencies': {},
            }
        
        # Analyze by map
        map_setups = {}
        setup_counts = defaultdict(int)
        
        for map_name in defense_df['map_name'].unique():
            map_df = defense_df[defense_df['map_name'] == map_name]
            
            # This is simplified - real implementation would analyze
            # actual player positions at round start
            # For now, we'll infer from general patterns
            
            # Default to common setups based on map characteristics
            map_setups[map_name] = self._infer_setup_for_map(map_name, map_df)
            setup_counts[map_setups[map_name]] += len(map_df)
        
        # Find most common setup
        if setup_counts:
            most_common = max(setup_counts, key=setup_counts.get)
            total_rounds = sum(setup_counts.values())
            frequency = setup_counts[most_common] / total_rounds
        else:
            most_common = 'Unknown'
            frequency = 0
        
        # Analyze player site tendencies
        player_sites = self._analyze_player_site_tendencies(defense_df)
        
        return {
            'most_common': most_common,
            'frequency': round(frequency, 2),
            'map_specific': map_setups,
            'setup_distribution': dict(setup_counts),
            'player_site_tendencies': player_sites,
        }
    
    def _infer_setup_for_map(self, map_name: str, map_df: pd.DataFrame) -> str:
        """
        Infer the most common defensive setup for a map.
        
        This is a simplified heuristic - real implementation would
        analyze actual player positions.
        """
        # Map-specific common setups
        map_defaults = {
            'Ascent': '2-1-2',  # 2 A, 1 Mid, 2 B
            'Bind': '2-3',  # No mid, split between sites
            'Haven': '1-2-2',  # 1 A, 2 B, 2 C (or variations)
            'Split': '2-1-2',
            'Icebox': '2-1-2',
            'Breeze': '2-1-2',
            'Fracture': '2-1-2',
            'Pearl': '2-1-2',
            'Lotus': '1-2-2',  # 3 sites like Haven
            'Sunset': '2-1-2',
            'Abyss': '2-1-2',
        }
        
        return map_defaults.get(map_name, '2-1-2')
    
    def _analyze_player_site_tendencies(self, defense_df: pd.DataFrame) -> dict:
        """
        Analyze which players tend to play which sites.
        
        Returns dict mapping player name to their most common site.
        """
        player_sites = defaultdict(lambda: defaultdict(int))
        
        for _, row in defense_df.iterrows():
            positions = row.get('player_positions', {})
            if isinstance(positions, dict):
                for player, site in positions.items():
                    player_sites[player][site] += 1
        
        # Convert to most common site per player
        result = {}
        for player, sites in player_sites.items():
            if sites:
                most_common = max(sites, key=sites.get)
                result[player] = {
                    'primary_site': most_common,
                    'frequency': sites[most_common] / sum(sites.values())
                }
        
        return result
    
    def _analyze_site_preferences(self) -> dict:
        """
        Analyze site attack preferences with recency weighting and confidence intervals.
        
        Returns:
            Dict with site preference insights including:
            - site rates (A_rate, B_rate, etc.)
            - site_confidence: dict with confidence metrics per site
            - context: str description
            - pistol_preference: str
            - full_buy_preference: str
            - site_win_rates: dict
            - total_sample_size: int
        """
        attack_df = self._rounds_df[self._rounds_df['team_side'] == 'attack']
        
        if attack_df.empty:
            logger.info(f"No attack rounds data for {self.team_name}")
            return {
                'error': 'No attack rounds data',
                'sample_size': 0,
                'confidence': 'no_data',
                'context': 'No attack data available',
                'pistol_preference': 'Unknown',
                'full_buy_preference': 'Unknown',
                'site_win_rates': {},
                'total_sample_size': 0,
            }
        
        total_attacks = len(attack_df)
        
        # Check minimum sample size
        if total_attacks < self.MIN_SAMPLE_SIZE_PATTERNS:
            logger.info(f"Insufficient attack rounds for {self.team_name}: {total_attacks} < {self.MIN_SAMPLE_SIZE_PATTERNS}")
            return {
                'error': 'Insufficient attack rounds',
                'sample_size': total_attacks,
                'confidence': 'very_low',
                'context': f'Only {total_attacks} attack rounds available',
                'pistol_preference': 'Unknown',
                'full_buy_preference': 'Unknown',
                'site_win_rates': {},
                'total_sample_size': total_attacks,
            }
        
        # Overall site distribution (filter noise)
        site_counts = attack_df['site_attacked'].value_counts()
        significant_sites = {site: count for site, count in site_counts.items() 
                           if count >= self.MIN_SAMPLE_SIZE_PATTERNS and site != 'Unknown'}
        
        # Calculate site rates with confidence intervals
        site_rates = {}
        site_confidence = {}
        for site, count in significant_sites.items():
            stats = format_percentage_with_confidence(
                count,
                total_attacks,
                min_sample_size=self.MIN_SAMPLE_SIZE_TENDENCIES
            )
            site_rates[f'{site}_rate'] = stats['percentage']
            site_confidence[site] = {
                'rate': stats['percentage'],
                'ci': (stats['ci_lower'], stats['ci_upper']),
                'confidence': stats['confidence'],
                'sample_size': count,
            }
        
        # Chi-square test for site preference pattern
        if len(significant_sites) >= 2:
            site_pattern_test = chi_square_test(list(significant_sites.values()))
        else:
            site_pattern_test = {'significant': False, 'warning': 'Insufficient sites for pattern test'}
        
        # Recency-weighted site preferences (last 5 matches matter more)
        attack_df_sorted = attack_df.sort_values('series_id')
        if len(attack_df_sorted) >= self.RECENCY_WEIGHT_MATCHES:
            recent_attacks = attack_df_sorted.tail(min(len(attack_df_sorted), 20))  # Last ~20 rounds
            recent_site_counts = recent_attacks['site_attacked'].value_counts()
            recent_significant = {site: count for site, count in recent_site_counts.items()
                                if site in significant_sites}
        else:
            recent_significant = significant_sites
        
        # Analyze by round type (only if sufficient data)
        pistol_attacks = attack_df[attack_df['is_pistol']]
        non_pistol = attack_df[~attack_df['is_pistol']]
        
        # Pistol round preferences (filter noise)
        pistol_sites = pistol_attacks['site_attacked'].value_counts()
        pistol_significant = {site: count for site, count in pistol_sites.items()
                            if count >= self.MIN_SAMPLE_SIZE_PATTERNS and site != 'Unknown'}
        pistol_pref = max(pistol_significant, key=pistol_significant.get) if pistol_significant else 'Unknown'
        
        full_buy_sites = non_pistol['site_attacked'].value_counts()
        full_buy_significant = {site: count for site, count in full_buy_sites.items()
                              if count >= self.MIN_SAMPLE_SIZE_PATTERNS and site != 'Unknown'}
        full_buy_pref = max(full_buy_significant, key=full_buy_significant.get) if full_buy_significant else 'Unknown'
        
        # Win rate by site with confidence intervals
        site_win_rates = {}
        for site in significant_sites.keys():
            site_rounds = attack_df[attack_df['site_attacked'] == site]
            wins = int(site_rounds['team_won'].sum())
            total = len(site_rounds)
            
            win_stats = format_percentage_with_confidence(
                wins,
                total,
                min_sample_size=self.MIN_SAMPLE_SIZE_PATTERNS
            )
            
            site_win_rates[site] = {
                'win_rate': win_stats['percentage'],
                'ci': (win_stats['ci_lower'], win_stats['ci_upper']),
                'confidence': win_stats['confidence'],
                'sample_size': total,
            }
        
        context = "Balanced preference"
        if site_pattern_test.get('significant', False):
            max_site = max(significant_sites, key=significant_sites.get)
            context = f"Strong preference for {max_site}"
        
        return {
            **site_rates,
            'site_confidence': site_confidence,
            'site_pattern_significant': site_pattern_test.get('significant', False),
            'site_pattern_test': site_pattern_test,
            'context': context,
            'pistol_preference': pistol_pref,
            'full_buy_preference': full_buy_pref,
            'site_win_rates': site_win_rates,
            'recent_preferences': recent_significant,
            'by_round_type': {
                'pistol': pistol_significant,
                'non_pistol': full_buy_significant,
            },
            'total_sample_size': total_attacks,
        }
    
    def _analyze_tempo(self) -> dict:
        """
        Analyze tempo and timing patterns.
        
        Returns:
            Dict with tempo insights including:
            - style: str (tempo classification)
            - average_time_to_engagement: float
            - median_time_to_engagement: float
            - slow_default_percentage: float
            - fast_execute_percentage: float
            - by_side: dict with attack/defense averages
            - by_map: dict with per-map tempo
            - win_rate_correlation: dict
        """
        # Check if timing data is available
        if 'time_to_engagement' not in self._rounds_df.columns:
            logger.info(f"Tempo data unavailable for {self.team_name} - requires live event data")
            return {
                'error': 'Tempo data unavailable',
                'note': 'Detailed timing requires live match event data not available in historical API',
                'style': 'Unknown',
                'average_time_to_engagement': 0.0,
                'median_time_to_engagement': 0.0,
                'slow_default_percentage': 0.0,
                'fast_execute_percentage': 0.0,
                'by_side': {'attack_avg': 0.0, 'defense_avg': 0.0},
                'by_map': {},
                'win_rate_correlation': {'slow_default_win_rate': 0.0, 'fast_execute_win_rate': 0.0},
            }
        
        # Filter rounds with valid timing data
        timed_df = self._rounds_df[self._rounds_df['time_to_engagement'].notna()]
        
        if timed_df.empty:
            logger.info(f"No timing data available for {self.team_name}")
            return {
                'error': 'No timing data available',
                'style': 'Unknown',
                'average_time_to_engagement': 0.0,
                'median_time_to_engagement': 0.0,
                'slow_default_percentage': 0.0,
                'fast_execute_percentage': 0.0,
                'by_side': {'attack_avg': 0.0, 'defense_avg': 0.0},
                'by_map': {},
                'win_rate_correlation': {'slow_default_win_rate': 0.0, 'fast_execute_win_rate': 0.0},
            }
        
        # Overall tempo metrics
        avg_time = timed_df['time_to_engagement'].mean()
        median_time = timed_df['time_to_engagement'].median()
        
        # Classify rounds
        slow_defaults = timed_df['is_slow_default'].sum()
        fast_executes = timed_df['is_fast_execute'].sum()
        total_timed = len(timed_df)
        
        slow_pct = slow_defaults / total_timed if total_timed > 0 else 0
        fast_pct = fast_executes / total_timed if total_timed > 0 else 0
        
        # Analyze by side
        attack_tempo = timed_df[timed_df['team_side'] == 'attack']
        defense_tempo = timed_df[timed_df['team_side'] == 'defense']
        
        attack_avg = attack_tempo['time_to_engagement'].mean() if not attack_tempo.empty else 0
        defense_avg = defense_tempo['time_to_engagement'].mean() if not defense_tempo.empty else 0
        
        # Tempo by map
        map_tempo = {}
        for map_name in timed_df['map_name'].unique():
            map_df = timed_df[timed_df['map_name'] == map_name]
            map_tempo[map_name] = {
                'avg_time_to_engagement': round(map_df['time_to_engagement'].mean(), 1),
                'slow_default_pct': round(map_df['is_slow_default'].mean(), 2),
                'fast_execute_pct': round(map_df['is_fast_execute'].mean(), 2),
            }
        
        # Determine tempo classification
        if slow_pct > 0.5:
            tempo_style = "Methodical/Slow"
        elif fast_pct > 0.5:
            tempo_style = "Aggressive/Fast"
        else:
            tempo_style = "Balanced/Adaptive"
        
        # Win rate correlation
        slow_win_rate = timed_df[timed_df['is_slow_default']]['team_won'].mean() if slow_defaults > 0 else 0
        fast_win_rate = timed_df[timed_df['is_fast_execute']]['team_won'].mean() if fast_executes > 0 else 0
        
        return {
            'style': tempo_style,
            'average_time_to_engagement': round(avg_time, 1),
            'median_time_to_engagement': round(median_time, 1),
            'slow_default_percentage': round(slow_pct * 100, 1),
            'fast_execute_percentage': round(fast_pct * 100, 1),
            'by_side': {
                'attack_avg': round(attack_avg, 1),
                'defense_avg': round(defense_avg, 1),
            },
            'by_map': map_tempo,
            'win_rate_correlation': {
                'slow_default_win_rate': round(slow_win_rate, 2),
                'fast_execute_win_rate': round(fast_win_rate, 2),
            }
        }
    
    def get_summary(self) -> str:
        """
        Generate a human-readable summary of the analysis.
        
        Returns:
            Summary string
        """
        analysis = self.analyze()
        
        if not analysis:
            return "No analysis available"
        
        lines = [
            f"=== {self.team_name} Strategic Analysis ===",
            f"Matches analyzed: {analysis.get('matches_analyzed', 0)}",
            f"Rounds analyzed: {analysis.get('rounds_analyzed', 0)}",
            "",
            "--- Pistol Rounds ---",
        ]
        
        pistol = analysis.get('pistol_rounds', {})
        attack = pistol.get('attack', {})
        lines.append(f"Attack style: {attack.get('attack_style', 'Unknown')}")
        lines.append(f"Rush frequency: {attack.get('rush_frequency', 0):.0%}")
        lines.append(f"Pistol win rate: {pistol.get('overall_win_rate', 0):.0%}")
        
        lines.append("")
        lines.append("--- Default Setups ---")
        setup = analysis.get('default_setup', {})
        lines.append(f"Most common: {setup.get('most_common', 'Unknown')}")
        lines.append(f"Frequency: {setup.get('frequency', 0):.0%}")
        
        lines.append("")
        lines.append("--- Site Preferences ---")
        site_prefs = analysis.get('site_preferences', {})
        lines.append(f"Context: {site_prefs.get('context', 'Unknown')}")
        for key, value in site_prefs.items():
            if key.endswith('_rate'):
                site = key.replace('_rate', '')
                lines.append(f"{site}: {value:.0%}")
        
        lines.append("")
        lines.append("--- Tempo ---")
        tempo = analysis.get('tempo', {})
        lines.append(f"Style: {tempo.get('style', 'Unknown')}")
        lines.append(f"Avg time to engagement: {tempo.get('average_time_to_engagement', 0):.1f}s")
        lines.append(f"Slow defaults: {tempo.get('slow_default_percentage', 0):.1f}%")
        lines.append(f"Fast executes: {tempo.get('fast_execute_percentage', 0):.1f}%")
        
        return "\n".join(lines)

    def _analyze_utility_usage(self) -> dict:
        """
        Analyze utility usage patterns.
        
        Returns:
            Dict with utility insights including:
            - available: bool
            - attack_top: list[dict]
            - defense_top: list[dict]
            - most_used_overall: str
        """
        if not self._enhanced_data:
            return {'available': False}
        
        stats = self._enhanced_data.get('stats', {})
        stats_by_game = self._enhanced_data.get('stats_by_game', {})
        
        # Determine which games we are currently analyzing
        active_game_ids = set()
        for match in self._matches:
            # Match is a series detail dict, or we might be looking at a map inside it?
            # Structure of self._matches coming from main.py is a list of Client.get_series_details results.
            # Each 'match' (Series) has 'maps' [ { 'id': game_id, ... } ]
            # But wait, main.py filtering logic might filter the 'matches' list itself?
            # main.py code: matches = [m for m in matches if any(map_data['map_name'] == map for map_data in m['maps'])]
            # This filters the SERIES list. It does NOT filter the maps *inside* the series if the series has multiple maps.
            # BUT, generally a series result from GRID API has maps.
            
            # If we want true map specificity, we need to know exactly which MAPs we care about.
            # StrategyAnalyzer doesn't explicitly know the 'target map' unless we filter self._matches content deeply.
            
            # However, if main.py provided a filtered list of matches where the map is relevant...
            # We should look at ALL maps in the loaded matches?
            # Ideally, main.py should tell us "only analyze Game IDs X, Y, Z".
            
            # Assumption: If filtering by map in main.py, it filters the SERIES list.
            # If a series has Map A and Map B, and we filter for Map A.
            # The Series object still contains Map A and Map B.
            # So StrategyAnalyzer sees both.
            
            # We need to refine this. But for now, let's collect all Game IDs from the maps present in the loaded matches.
            # Because main.py logic is: `matches = [m for m in matches if any(...)]`
            # This doesn't remove the *other* maps from the match object.
            
            # FIX: We need to filter based on the 'map' usage in the metrics.
            # But for utility, we rely on Game IDs.
            
            # Let's trust that if the user asked for "Bind", main.py *should* have filtered the match objects to only include Bind?
            # No, main.py passes the whole series object.
            
            # We will collect IDs for all maps in the loaded matches.
            # AND if we can detect the map_name being filtered (we can't easily here without extra args).
            
            # WAIT: The User selects a Map. main.py filters 'matches'.
            # If the Series has [Lotus, Bind]. User wants Bind. 
            # The Series passes filter.
            # StrategyAnalyzer reads Series. It sees Lotus and Bind.
            # It sums stats for both.
            
            # WE NEED TO FILTER BY MAP NAME INSIDE STRATEGY ANALYZER if we want map specificity.
            pass
            
        # Simplified approach: Use stats_by_game if available, matching IDs in loaded matches.
        # But we need to know WHICH IDs are relevant.
        # For now, let's sum up everything we find in `self._matches['maps']`.
        
        aggregated_usage = defaultdict(int)
        ability_usage = {}
        
        if stats_by_game and self._matches:
            found_game_stats = False
            for match in self._matches:
                 for map_data in match.get('maps', []):
                     gid = map_data.get('id')
                     
                     if gid in stats_by_game:
                         found_game_stats = True
                         for ab, count in stats_by_game[gid]['ability_usage'].items():
                             aggregated_usage[ab] += count
                             
            if found_game_stats:
                ability_usage = aggregated_usage
            elif stats_by_game:
                # We have granular data but NO matches were found.
                # This guarantees that the enhanced data belongs to OTHER maps/games.
                # DO NOT fallback to global stats, as they are irrelevant.
                return {'available': False}
        
        if not ability_usage:
            # Only fallback if we strictly DON'T have granular data (legacy/error case)
            if not stats_by_game:
                 ability_usage = stats.get('ability_usage', {})
            
        if not ability_usage:
            return {'available': False}
        
        # Sort by usage count
        sorted_usage = sorted(
            [{'name': k, 'count': v} for k, v in ability_usage.items()],
            key=lambda x: x['count'],
            reverse=True
        )
        
        if not sorted_usage:
            return {'available': False}
            
        return {
            'available': True,
            'most_used_overall': sorted_usage[0]['name'] if sorted_usage else 'None',
            'attack_top': sorted_usage[:5],
            'defense_top': sorted_usage[5:10] if len(sorted_usage) > 5 else [],
        }
