"""
Veto Analyzer for Valorant Match Data

Analyzes match history to provide map veto recommendations.
Calculates map win rates, play counts, and recent form to suggest Bans and Picks.
"""

import logging
from typing import List, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class VetoAnalyzer:
    """
    Analyzes match data to generate map veto strategies.
    
    Input: List of match dictionaries from GRID API.
    Output: Dictionary with map pool stats and recommendations.
    """
    
    MIN_MATCHES_FOR_REC = 3  # Minimum matches on a map to recommend it
    
    def __init__(self, team_name: str):
        self.team_name = team_name
        self._matches = []
        
    def load_matches(self, matches: List[Dict[str, Any]]) -> None:
        """Load match data for analysis."""
        logger.info(f"VETO ANALYZER - LOADING MATCHES FOR: {self.team_name}")
        self._matches = matches
        logger.info(f"Input: {len(matches)} matches")
        
    def analyze(self) -> Dict[str, Any]:
        """
        Run veto analysis on loaded matches.
        
        Returns:
            Dict containing:
            - matchesAnalyzed: int
            - winRate: int (overall)
            - roundsPlayed: int
            - uniqueMaps: int
            - maps: List[Dict] (per-map stats)
            - banPriority: Dict (recommendation)
            - pickPriority: Dict (recommendation)
        """
        if not self._matches:
            return self._get_empty_result()
            
        map_stats = {}  # map_name -> {wins, losses, matches, form[]}
        total_wins = 0
        total_matches = len(self._matches)
        total_rounds = 0
        
        # Process matches
        # Sort matches by date if available, otherwise assume input order is recent-first or similar
        # GRID API usually returns recent matches. We'll process them to build history.
        
        for match in self._matches:
            # Check who won the series? Or aggregate map wins?
            # Veto is usually about map performance.
            
            for map_data in match.get('maps', []):
                map_name = map_data.get('map_name', 'Unknown')
                if map_name == 'Unknown':
                    continue
                    
                if map_name not in map_stats:
                    map_stats[map_name] = {'wins': 0, 'losses': 0, 'matches': 0, 'form': []}
                
                # Determine winner
                team_won = False
                rounds_count = len(map_data.get('rounds', []))
                total_rounds += rounds_count
                
                for team in map_data.get('teams', []):
                    if team.get('name', '').lower() == self.team_name.lower():
                        if team.get('won', False):
                            team_won = True
                            total_wins += 1 # This adds up map wins, distinct from series wins
                        break
                
                stats = map_stats[map_name]
                stats['matches'] += 1
                if team_won:
                    stats['wins'] += 1
                    stats['form'].append('W')
                else:
                    stats['losses'] += 1
                    stats['form'].append('L')
        
        # Format map data list
        formatted_maps = []
        for name, stats in map_stats.items():
            wins = stats['wins']
            losses = stats['losses']
            matches = stats['matches']
            win_rate = int((wins / matches) * 100) if matches > 0 else 0
            
            # Keep only last 5 form results (most recent)
            # Assuming input matches were processed in order, append adds to end.
            # If matches are essentially random order, this form might be inaccurate without dates.
            # We'll assume the list needs to be reversed for display if we appended chronologically.
            # Let's just take the list as is for now.
            form = stats['form'][-5:] 
            
            formatted_maps.append({
                'name': name,
                'matches': matches,
                'wins': wins,
                'losses': losses,
                'winRate': win_rate,
                'form': form
            })
            
        # Sort maps by matches played (desc) then win rate (desc)
        formatted_maps.sort(key=lambda x: (x['matches'], x['winRate']), reverse=True)
        
        # Calculate overall stats (Series level or Map level? Map level is more useful for veto)
        # We calculated total_wins based on map wins above.
        total_map_matches = sum(m['matches'] for m in formatted_maps)
        overall_win_rate = int((total_wins / total_map_matches) * 100) if total_map_matches > 0 else 0
        
        # Recommendations
        ban_rec = self._get_ban_recommendation(formatted_maps)
        pick_rec = self._get_pick_recommendation(formatted_maps)
        
        return {
            'matchesAnalyzed': total_matches, # Series analyzed
            'winRate': overall_win_rate, # Map Win Rate
            'roundsPlayed': total_rounds,
            'uniqueMaps': len(formatted_maps),
            'maps': formatted_maps,
            'banPriority': ban_rec,
            'pickPriority': pick_rec
        }

    def _get_ban_recommendation(self, maps: List[Dict]) -> Dict:
        """
        Identify the map the opponent is strongest on (High Win Rate + High Play Count).
        """
        candidates = [m for m in maps if m['matches'] >= self.MIN_MATCHES_FOR_REC]
        if not candidates:
            # Fallback to any map with highest win rate if sample size is small
            candidates = maps
            
        if not candidates:
            return self._get_empty_rec()
            
        # Sort by Win Rate (desc), then Matches (desc)
        candidates.sort(key=lambda x: (x['winRate'], x['matches']), reverse=True)
        best = candidates[0]
        
        return {
            'map': best['name'],
            'winRate': best['winRate'],
            'record': f"{best['wins']} wins, {best['losses']} losses ({best['matches']} matches)",
            'reason': f"Their strongest map with {best['winRate']}% win rate.",
            'confidence': min(5, best['matches']) # Simple confidence based on sample size
        }

    def _get_pick_recommendation(self, maps: List[Dict]) -> Dict:
        """
        Identify the map the opponent is weakest on (Low Win Rate).
        """
        candidates = [m for m in maps if m['matches'] >= self.MIN_MATCHES_FOR_REC]
        if not candidates:
            candidates = maps
            
        if not candidates:
            return self._get_empty_rec()
            
        # Sort by Win Rate (asc), then Matches (desc)
        candidates.sort(key=lambda x: (x['winRate'], -x['matches']))
        worst = candidates[0]
        
        return {
            'map': worst['name'],
            'winRate': worst['winRate'],
            'record': f"{worst['wins']} wins, {worst['losses']} losses ({worst['matches']} matches)",
            'reason': f"Their weakest map. Only {worst['winRate']}% success rate.",
            'confidence': min(5, worst['matches'])
        }

    def _get_empty_result(self):
        return {
            'matchesAnalyzed': 0,
            'winRate': 0,
            'roundsPlayed': 0,
            'uniqueMaps': 0,
            'maps': [],
            'banPriority': self._get_empty_rec(),
            'pickPriority': self._get_empty_rec()
        }

    def _get_empty_rec(self):
        return {
            'map': 'N/A',
            'winRate': 0,
            'record': '0 matches',
            'reason': 'Insufficient data',
            'confidence': 0
        }
    def simulate_veto(self, opponent_ban: str = None, our_ban: str = None, match_format: str = 'bo3') -> Dict[str, Any]:
        """
        Simulate the veto phase to predict opponent's pick.
        """
        analysis = self.analyze()
        all_maps = analysis.get('maps', [])
        
        # Filter available maps
        available_maps = [
            m for m in all_maps 
            if m['name'] != opponent_ban and m['name'] != our_ban
        ]
        
        if not available_maps:
            return {'error': 'No maps remaining'}
            
        # Calculate scores for opponent pick probability
        # Factors: Win Rate (0-100), Play Count (Matches)
        # Algorithm: Score = WinRate * (Log(Matches) + 1)
        
        candidates = []
        for m in available_maps:
            # Simple heuristic score
            # Weight win rate heavily, but play experience matters
            score = m['winRate'] * (1 + (m['matches'] / 20)) # Normalize slightly
            candidates.append({
                'map': m['name'],
                'winRate': m['winRate'],
                'matches': m['matches'],
                'score': score,
                'form': m['form']
            })
            
        # Sort by score (descending)
        candidates.sort(key=lambda x: x['score'], reverse=True)
        
        # Normalize probabilities for top 3
        total_score = sum(c['score'] for c in candidates)
        if total_score > 0:
            for c in candidates:
                c['probability'] = round((c['score'] / total_score) * 100, 1)
        else:
             for c in candidates:
                c['probability'] = 0
                
        return {
            'scenarios': candidates
        }
