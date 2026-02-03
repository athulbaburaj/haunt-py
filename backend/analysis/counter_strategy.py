"""
Counter-Strategy Generator for Valorant Scouting

Generates actionable counter-suggestions based on analyzed data including:
- Exploiting predictable patterns
- Agent counter-picks
- Statistical weakness exploitation
- Map pool strategy
"""

import logging
from typing import Optional
from dataclasses import dataclass
from collections import defaultdict

from backend.utils.meta_context import get_counters_for, get_map_tier, S_TIER_AGENTS

logger = logging.getLogger(__name__)


# Ability-heavy agents that KAY/O specifically counters (kept for general logic)
ABILITY_DEPENDENT_AGENTS = {
    "Jett", "Chamber", "Reyna", "Raze", "Sage",
    "Astra", "Viper", "Omen", "Killjoy", "Cypher"
}

# Agents that rely heavily on intel
INTEL_AGENTS = {"Sova", "Cypher", "Fade", "Killjoy", "Gekko"}

# Flash-heavy agents
FLASH_AGENTS = {"Skye", "Breach", "Phoenix", "Reyna", "KAY/O", "Gekko"}


@dataclass
class CounterSuggestion:
    """A counter-strategy suggestion."""
    priority: str  # "high", "medium", "low"
    category: str  # "pattern", "agent", "weakness", "map"
    suggestion: str
    reasoning: str
    confidence: float  # 0-1
    
    def to_dict(self) -> dict:
        return {
            'priority': self.priority,
            'category': self.category,
            'suggestion': self.suggestion,
            'reasoning': self.reasoning,
            'confidence': round(self.confidence, 2),
        }


class CounterStrategyGenerator:
    """
    Generates actionable counter-strategies based on analyzed data.
    
    Takes results from StrategyAnalyzer, PlayerAnalyzer, and CompAnalyzer
    to produce prioritized recommendations.
    """
    
    # Thresholds for pattern detection
    HIGH_PATTERN_THRESHOLD = 0.70
    MEDIUM_PATTERN_THRESHOLD = 0.55
    
    # Win rate thresholds
    WEAK_WIN_RATE = 0.40
    STRONG_WIN_RATE = 0.60
    
    # Player stat thresholds
    ONE_TRICK_THRESHOLD = 0.75
    LOW_KD_THRESHOLD = 1.0
    HIGH_KD_THRESHOLD = 1.3

    # Validation thresholds
    MIN_SAMPLE_SIZE = 5
    AGENT_PICK_THRESHOLD = 0.30
    
    def __init__(self, team_name: str):
        """
        Initialize the counter-strategy generator.
        
        Args:
            team_name: Name of the team being analyzed
        """
        self.team_name = team_name
        self._strategy_data: Optional[dict] = None
        self._player_data: Optional[list] = None
        self._comp_data: Optional[dict] = None
        self._suggestions: list[CounterSuggestion] = []
    
    def load_analysis(
        self,
        strategy_analysis: dict,
        player_analyses: list[dict],
        comp_analysis: dict
    ) -> None:
        """
        Load analysis results from other analyzers.
        
        Args:
            strategy_analysis: Results from StrategyAnalyzer
            player_analyses: Results from PlayerAnalyzer (all players)
            comp_analysis: Results from CompAnalyzer
        """
        logger.info("=" * 80)
        logger.info(f"COUNTER-STRATEGY GENERATOR - LOADING ANALYSIS FOR: {self.team_name}")
        logger.info("=" * 80)
        
        self._strategy_data = strategy_analysis
        self._player_data = player_analyses
        self._comp_data = comp_analysis
        self._suggestions.clear()
        
        # Log input data structure
        logger.info(f"Strategy data: {strategy_analysis.get('matches_analyzed', 0)} matches, {strategy_analysis.get('rounds_analyzed', 0)} rounds")
        logger.info(f"Player data: {len(player_analyses)} players")
        if player_analyses:
            logger.info(f"  Top player: {player_analyses[0].get('player_name', 'Unknown')} (K/D: {player_analyses[0].get('stats', {}).get('kd_ratio', 0):.2f})")
        logger.info(f"Composition data: {comp_analysis.get('unique_compositions', 0)} unique comps, {comp_analysis.get('total_games_analyzed', 0)} games")
        most_played = comp_analysis.get('most_played', [])
        if most_played:
            logger.info(f"  Most played comp: {most_played[0].get('comp', [])} ({most_played[0].get('games_played', 0)} games)")
        
        logger.info("=" * 80)
    
    def generate(self) -> dict:
        """
        Generate counter-strategy suggestions.
        
        Returns:
            Dict with prioritized suggestions including:
            - team_name: str
            - total_suggestions: int
            - high_priority: list
            - map_strategy: dict
            - ban_priorities: list
            - counter_picks: list
            - sample_size: int
        """
        if not self._strategy_data and not self._player_data and not self._comp_data:
            logger.warning(f"No analysis data loaded for counter-strategy generation for {self.team_name}")
            return {
                'error': 'No analysis data loaded',
                'team_name': self.team_name,
                'total_suggestions': 0,
                'high_priority': [],
                'map_strategy': {
                    'ban': 'Unknown',
                    'pick': 'Unknown',
                    'reasoning': 'No data available for map strategy',
                },
                'ban_priorities': [],
                'counter_picks': [],
                'sample_size': 0,
            }

        # Validation: Minimum sample size check
        total_matches = self._strategy_data.get('matches_analyzed', 0) if self._strategy_data else 0
        if total_matches < self.MIN_SAMPLE_SIZE:
            logger.warning(f"Low sample size ({total_matches} matches) for {self.team_name}")
            # We still proceed but suggestions should reflect low confidence
        
        logger.info(f"Generating counter-strategies for {self.team_name} with {total_matches} matches analyzed")
        
        # Generate suggestions from each category
        self._analyze_patterns()
        self._analyze_player_weaknesses()
        self._analyze_agent_counters()
        self._analyze_map_strategy()
        self._analyze_tempo_weaknesses()
        self._analyze_economy_patterns()
        
        # Filter suggestions to exactly 3 high-priority ones
        all_suggestions = sorted(self._suggestions, key=lambda x: x.confidence, reverse=True)
        
        logger.info(f"Generated {len(all_suggestions)} total suggestions for {self.team_name}")
        
        high_priority = []
        for s in all_suggestions:
            if len(high_priority) >= 3:
                break
            # Promote to high priority if it's strong
            s.priority = 'high'
            high_priority.append(s.to_dict())
            logger.info(f"  High priority #{len(high_priority)}: {s.suggestion} (confidence: {s.confidence:.2f})")
        
        # Map strategy (Veto)
        map_strategy = self._generate_map_strategy()
        
        # Ban data (focus targets and counters)
        ban_data = self._generate_ban_priorities()
        
        logger.info(f"Counter-strategy generation complete for {self.team_name}: {len(high_priority)} recommendations, {len(ban_data.get('ban_priorities', []))} ban priorities, {len(ban_data.get('counter_picks', []))} counter-picks")
        
        result = {
            'team_name': self.team_name,
            'total_suggestions': len(high_priority),
            'high_priority': high_priority,
            'map_strategy': map_strategy,
            'ban_priorities': ban_data.get('ban_priorities', []),
            'counter_picks': ban_data.get('counter_picks', []),
            'sample_size': total_matches
        }
        
        # Log output structure
        logger.info("=" * 80)
        logger.info(f"COUNTER-STRATEGY GENERATOR - OUTPUT FOR: {self.team_name}")
        logger.info("=" * 80)
        logger.info(f"Sample size: {total_matches} matches")
        logger.info(f"Total high-priority suggestions: {len(high_priority)}")
        for i, sugg in enumerate(high_priority):
            logger.info(f"  #{i+1}: {sugg.get('suggestion', 'N/A')} (confidence: {sugg.get('confidence', 0):.0%})")
        logger.info(f"Map strategy:")
        logger.info(f"  Ban: {map_strategy.get('ban', 'Unknown')}")
        logger.info(f"  Pick: {map_strategy.get('pick', 'Unknown')}")
        logger.info(f"Ban priorities: {len(ban_data.get('ban_priorities', []))}")
        for priority in ban_data.get('ban_priorities', [])[:3]:
            logger.info(f"  {priority.get('type', 'unknown')}: {priority.get('target', 'N/A')}")
        logger.info(f"Counter-picks: {len(ban_data.get('counter_picks', []))}")
        for pick in ban_data.get('counter_picks', [])[:3]:
            logger.info(f"  {pick.get('agent', 'Unknown')}: {pick.get('reason', 'N/A')}")
        logger.info("=" * 80)
        
        return result
    
    def _analyze_patterns(self) -> None:
        """Analyze predictable patterns from strategy data."""
        if not self._strategy_data:
            logger.info(f"No strategy data for pattern analysis for {self.team_name}")
            return
        
        logger.info(f"Analyzing patterns for {self.team_name}")
        
        # Pistol round patterns
        pistol = self._strategy_data.get('pistol_rounds', {})
        attack = pistol.get('attack', {})
        
        site_dist = attack.get('site_distribution', {})
        most_targeted = attack.get('most_targeted_site', 'Unknown')
        
        if site_dist:
            total = sum(site_dist.values())
            for site, count in site_dist.items():
                if site and site != 'Unknown' and total > 0:
                    rate = count / total
                    if rate >= self.HIGH_PATTERN_THRESHOLD:
                        self._suggestions.append(CounterSuggestion(
                            priority='high',
                            category='pattern',
                            suggestion=f"Heavy {site} bias on pistol - Stack it",
                            reasoning=f"In {total} pistol rounds, they've hit {site} {count} times ({rate:.0%} frequency). Load up the site.",
                            confidence=rate
                        ))
        
        # Rush patterns
        rush_freq = attack.get('rush_frequency', 0)
        if rush_freq >= self.HIGH_PATTERN_THRESHOLD:
            self._suggestions.append(CounterSuggestion(
                priority='high',
                category='pattern',
                suggestion=f"Brace for the rush on {most_targeted}",
                reasoning=f"They go for fast executes {rush_freq:.0%} of the time on pistols. Hold your utility for the contact.",
                confidence=rush_freq
            ))
        
        # Site preference patterns
        site_prefs = self._strategy_data.get('site_preferences', {})
        for key, value in site_prefs.items():
            if key.endswith('_rate') and isinstance(value, (int, float)):
                site = key.replace('_rate', '')
                if value >= self.HIGH_PATTERN_THRESHOLD:
                    self._suggestions.append(CounterSuggestion(
                        priority='medium',
                        category='pattern',
                        suggestion=f"Heavy {site} leaning - Anchor extra player",
                        reasoning=f"Stats show a {value:.0%} preference for {site} across all rounds. Don't get caught over-rotating.",
                        confidence=value
                    ))
    
    def _analyze_player_weaknesses(self) -> None:
        """Identify exploitable player weaknesses."""
        if not self._player_data:
            logger.info(f"No player data for weakness analysis for {self.team_name}")
            return
        
        logger.info(f"Analyzing player weaknesses for {self.team_name} ({len(self._player_data)} players)")
        
        # Sort players by KD ratio
        sorted_by_kd = sorted(
            self._player_data,
            key=lambda x: x.get('stats', {}).get('kd_ratio', 999)
        )
        
        # Target lowest KD player
        if sorted_by_kd:
            weakest = sorted_by_kd[0]
            kd = weakest.get('stats', {}).get('kd_ratio', 0)
            name = weakest.get('player_name', 'Unknown')
            
            if kd < self.LOW_KD_THRESHOLD:
                self._suggestions.append(CounterSuggestion(
                    priority='medium',
                    category='player',
                    suggestion=f"Exploit {name}'s sector",
                    reasoning=f"This player is currently the weak link with a {kd:.2f} KD. Force duels here to open up the round.",
                    confidence=min(1.0 - kd, 0.9)
                ))
        
        # Identify predictable aggressive players
        for player in self._player_data:
            name = player.get('player_name', 'Unknown')
            stats = player.get('stats', {})
            role = player.get('role_tendencies', {})
            
            # High first blood rate = predictable aggression
            fb_rate = role.get('first_blood_rate', 0)
            if fb_rate > 0.20:
                self._suggestions.append(CounterSuggestion(
                    priority='medium',
                    category='player',
                    suggestion=f"Punish {name}'s aggression",
                    reasoning=f"They're looking for blood in {fb_rate:.0%} of rounds. Set a trap or double-swing to trade them out.",
                    confidence=fb_rate
                ))
            
            # One-trick players
            agent_pool = player.get('agent_pool', [])
            if agent_pool:
                top_agent = agent_pool[0]
                pick_rate = top_agent.get('pick_rate', 0)
                agent_name = top_agent.get('agent', 'Unknown')
                
                if pick_rate >= self.ONE_TRICK_THRESHOLD:
                    self._suggestions.append(CounterSuggestion(
                        priority='high',
                        category='player',
                        suggestion=f"Counter {name} on {agent_name}",
                        reasoning=f"They are a {agent_name} specialist ({pick_rate:.0%} pick rate). If we shut down their comfort, the whole team falls apart.",
                        confidence=pick_rate
                    ))
    
    def _analyze_agent_counters(self) -> None:
        """Generate agent counter-pick suggestions."""
        if not self._comp_data:
            logger.info(f"No composition data for agent counter analysis for {self.team_name}")
            return
        
        # Extract agent pick rates from most_played compositions
        most_played_comps = self._comp_data.get('most_played', [])
        
        if not most_played_comps:
            logger.info(f"No most_played compositions available for {self.team_name}")
            return
        
        # Count agent appearances across all compositions weighted by pick rate
        agent_pick_rates = defaultdict(float)
        total_games = self._comp_data.get('total_games_analyzed', 0)
        
        for comp_data in most_played_comps:
            agents = comp_data.get('comp', [])
            games_played = comp_data.get('games_played', 0)
            
            # Each agent in this comp gets credit for these games
            for agent in agents:
                if total_games > 0:
                    agent_pick_rates[agent] += games_played / total_games
        
        logger.info(f"Extracted agent pick rates for {self.team_name}: {dict(agent_pick_rates)}")
        
        # Generate counter suggestions for frequently picked agents
        for agent, pick_rate in agent_pick_rates.items():
            if pick_rate >= self.AGENT_PICK_THRESHOLD:
                counters = get_counters_for(agent)
                if counters:
                    top_counter = counters[0]
                    self._suggestions.append(CounterSuggestion(
                        priority='medium',
                        category='agent',
                        suggestion=f"Lock in {top_counter['counter']} to shut down their {agent}",
                        reasoning=f"They lean on {agent} heavily ({pick_rate:.0%} pick rate). {top_counter['reason']}.",
                        confidence=pick_rate
                    ))
                    logger.info(f"Added counter suggestion: {top_counter['counter']} vs {agent}")
        
        # High-level composition counters
        if most_played_comps:
            agents = most_played_comps[0].get('comp', [])
            
            # Ability-heavy counter logic
            ability_count = sum(1 for a in agents if a in ABILITY_DEPENDENT_AGENTS)
            if ability_count >= 4:
                self._suggestions.append(CounterSuggestion(
                    priority='medium',
                    category='agent',
                    suggestion="Bring a KAY/O to neutralize their ability-heavy setup",
                    reasoning=f"Their primary comp runs {ability_count} ability-reliant agents. Suppression will break their executes.",
                    confidence=ability_count / 5
                ))
                logger.info(f"Added KAY/O suggestion for ability-heavy comp ({ability_count}/5 agents)")
    
    def _analyze_map_strategy(self) -> None:
        """Analyze map-specific weaknesses."""
        if not self._comp_data:
            return
        
        map_specific = self._comp_data.get('map_specific', {})
        
        # Look for maps with low consistency or performance
        for map_name, data in map_specific.items():
            pick_rate = data.get('pick_rate', 0)
            win_rate = data.get('win_rate', 0)
            
            # Low win rate on a map they play sometimes
            if 0 < win_rate < 0.4 and pick_rate > 0.1:
                self._suggestions.append(CounterSuggestion(
                    priority='low',
                    category='map',
                    suggestion=f"Punish them on {map_name}",
                    reasoning=f"They have a poor {win_rate:.0%} win rate here. If it gets through the veto, we should feel extremely confident.",
                    confidence=1 - win_rate
                ))
    
    def _analyze_tempo_weaknesses(self) -> None:
        """Analyze tempo-based weaknesses."""
        if not self._strategy_data:
            logger.info(f"No strategy data for tempo analysis for {self.team_name}")
            return
        
        logger.info(f"Analyzing tempo weaknesses for {self.team_name}")
        tempo = self._strategy_data.get('tempo', {})
        
        # Counter slow teams with aggression
        slow_pct = tempo.get('slow_default_percentage', 0)
        fast_pct = tempo.get('fast_execute_percentage', 0)
        
        if slow_pct > 50:
            self._suggestions.append(CounterSuggestion(
                priority='medium',
                category='tempo',
                suggestion="Pressure their slow defaults",
                reasoning=f"They play slow in {slow_pct:.1f}% of rounds. Use early aggression to disrupt their setup before they can execute.",
                confidence=slow_pct / 100
            ))
        
        if fast_pct > 50:
            self._suggestions.append(CounterSuggestion(
                priority='medium',
                category='tempo',
                suggestion="Play for the retake",
                reasoning=f"With {fast_pct:.1f}% fast executes, don't die on site. Give it up and win with utility-heavy retakes.",
                confidence=fast_pct / 100
            ))
        
        # Win rate correlation
        win_correlation = tempo.get('win_rate_correlation', {})
        slow_wr = win_correlation.get('slow_default_win_rate', 0)
        
        if slow_wr < 0.4 and slow_pct > 30:
            self._suggestions.append(CounterSuggestion(
                priority='high',
                category='tempo',
                suggestion="Force the late-round scramble",
                reasoning=f"They only win {slow_wr:.0%} of slow rounds. If we stall them past 50s, we've basically won the round.",
                confidence=1 - slow_wr
            ))
    
    def _analyze_economy_patterns(self) -> None:
        """Analyze economy-based weaknesses."""
        if not self._strategy_data:
            logger.info(f"No strategy data for economy analysis for {self.team_name}")
            return
        
        logger.info(f"Analyzing economy patterns for {self.team_name}")
        pistol = self._strategy_data.get('pistol_rounds', {})
        overall_wr = pistol.get('overall_win_rate', 0)
        
        if overall_wr < 0.45:
            self._suggestions.append(CounterSuggestion(
                priority='medium',
                category='economy',
                suggestion="Prioritize the pistol rounds",
                reasoning=f"They're only winning {overall_wr:.0%} of pistols. Securing these rounds will give us the economic momentum we need.",
                confidence=1 - overall_wr
            ))
    
    def _generate_map_strategy(self) -> dict:
        """
        Generate map veto strategy (exactly 1 ban).
        
        Returns:
            Dict with map strategy including:
            - ban: str (map to ban)
            - pick: str (map to pick)
            - reasoning: str
        """
        if not self._comp_data:
            logger.info(f"No composition data available for map strategy for {self.team_name}")
            return {
                'ban': 'No data available',
                'pick': 'No data available',
                'reasoning': 'Insufficient composition data for map strategy',
            }
        
        map_specific = self._comp_data.get('map_specific', {})
        
        if not map_specific:
            logger.warning(f"No map-specific data available for {self.team_name}")
            return {
                'ban': 'No data available',
                'pick': 'No data available',
                'reasoning': 'No map-specific composition data found',
            }
        
        logger.info(f"Analyzing map strategy for {self.team_name} with {len(map_specific)} maps")
        
        # In VCT, you ban the opponent's best map.
        # We'll look for the map where they have the highest win rate or pick rate.
        ban_map = None
        highest_rate = 0
        
        for map_name, data in map_specific.items():
            # Using pick rate as a proxy for 'best map' if win rate isn't available
            win_rate = data.get('win_rate', 0)
            pick_rate = data.get('pick_rate', 0)
            times_played = data.get('times_played', 0)
            
            # Combine win rate and pick rate for a 'threat score'
            threat_score = (win_rate * 0.7) + (pick_rate * 0.3)
            
            logger.info(f"  {map_name}: WR={win_rate:.1%}, Pick={pick_rate:.1%}, Threat={threat_score:.1%}, Games={times_played}")
            
            if threat_score > highest_rate:
                highest_rate = threat_score
                ban_map = map_name
        
        # Find our best map to suggest as a pick (one where they are weak or we are strong)
        # Pick the map with lowest win rate (their weakest map)
        pick_map = None
        lowest_wr = 1.0
        for map_name, data in map_specific.items():
            win_rate = data.get('win_rate', 1.0)
            if win_rate < lowest_wr:
                lowest_wr = win_rate
                pick_map = map_name
        
        if ban_map:
            logger.info(f"Map strategy: BAN {ban_map} (threat: {highest_rate:.1%}), PICK {pick_map} (their WR: {lowest_wr:.1%})")
        
        return {
            'ban': f"{ban_map} ({highest_rate:.0%} threat)" if ban_map else "No clear ban target",
            'pick': f"{pick_map} ({lowest_wr:.0%} opponent WR)" if pick_map else "No clear pick target",
            'reasoning': f"Ban their strongest map ({ban_map}) and pick their weakest ({pick_map} - only {lowest_wr:.0%} win rate)" if ban_map and pick_map else "Insufficient data for veto strategy",
        }
    
    def _generate_ban_priorities(self) -> dict:
        """
        Generate map ban priorities and player focus targets.
        
        Returns:
            Dict with ban priorities including:
            - ban_priorities: list of priority dicts
            - counter_picks: list of counter-pick recommendations
        """
        priorities = []
        
        logger.info(f"Generating ban priorities for {self.team_name}")
        
        # Map ban (Limit to 1 as per VCT rules)
        map_strat = self._generate_map_strategy()
        if map_strat.get('ban') and map_strat['ban'] != "None":
            # Extract map name from the formatted string "Map (Details)"
            ban_target = map_strat['ban'].split(' ')[0]
            priorities.append({
                'type': 'map_ban',
                'target': ban_target,
                'priority': 'High',
                'reason': map_strat['reasoning']
            })
        
        # Player targets based on high-impact players
        if self._player_data:
            for player in self._player_data[:2]:  # Top 2 players
                player_name = player.get('player_name', 'Unknown')
                stats = player.get('stats', {})
                kd = stats.get('kd_ratio', 0)
                role = player.get('primary_role', 'Unknown')
                
                if kd >= 1.2:
                    priorities.append({
                        'type': 'player_focus',
                        'target': player_name,
                        'priority': 'High' if kd >= 1.4 else 'Medium',
                        'reason': f"Their primary playmaker ({kd:.2f} KD). Shutting them down early is key to winning the man-advantage."
                    })
        
        # Counter-pick recommendations
        counter_picks = []
        if self._comp_data:
            # Extract agent pick rates from most_played compositions
            most_played_comps = self._comp_data.get('most_played', [])
            
            if most_played_comps:
                agent_pick_rates = defaultdict(float)
                total_games = self._comp_data.get('total_games_analyzed', 0)
                
                for comp_data in most_played_comps:
                    agents = comp_data.get('comp', [])
                    games_played = comp_data.get('games_played', 0)
                    
                    for agent in agents:
                        if total_games > 0:
                            agent_pick_rates[agent] += games_played / total_games
                
                # Get top 3 most played agents
                sorted_agents = sorted(agent_pick_rates.items(), key=lambda x: x[1], reverse=True)[:3]
                
                for agent, pick_rate in sorted_agents:
                    if pick_rate >= self.AGENT_PICK_THRESHOLD:
                        counters = get_counters_for(agent)
                        if counters:
                            counter_picks.append({
                                'agent': counters[0]['counter'],
                                'reason': f"Hard counters their {agent} ({pick_rate:.0%} pick rate)",
                                'counters': len(counters)
                            })
                            logger.info(f"Added counter-pick: {counters[0]['counter']} for {agent}")
        
        logger.info(f"Generated {len(priorities)} ban priorities and {len(counter_picks)} counter-picks")
        
        return {
            'ban_priorities': priorities,
            'counter_picks': counter_picks
        }
    
    def get_executive_summary(self) -> str:
        """
        Generate an executive summary of counter-strategies in a coach-like tone.
        
        Returns:
            Human-readable summary string
        """
        result = self.generate()
        
        lines = [
            f"=== Scouting Report: Counter-Strategy vs {self.team_name} ===",
            f"Analysis based on {result.get('sample_size', 0)} matches.",
            "",
            "COACH'S TOP 3 PRIORITIES:",
        ]
        
        for i, item in enumerate(result.get('high_priority', []), 1):
            lines.append(f"  {i}. {item['suggestion']}")
            lines.append(f"     → {item['reasoning']}")
        
        lines.append("")
        lines.append("MAP VETO STRATEGY:")
        map_strat = result.get('map_strategy', {})
        if map_strat.get('ban'):
            lines.append(f"  • BAN: {map_strat['ban']}")
        if map_strat.get('pick'):
            lines.append(f"  • PICK: {map_strat['pick']}")
        lines.append(f"  • Logic: {map_strat.get('reasoning')}")
        
        lines.append("")
        lines.append("PERSONNEL FOCUS:")
        for priority in result.get('ban_priorities', []):
            if priority['type'] == 'player_focus':
                lines.append(f"  • Target {priority['target']}: {priority['reason']}")
        
        lines.append("")
        lines.append("RECOMMENDED COUNTER-PICKS:")
        for pick in result.get('counter_picks', []):
            lines.append(f"  • Lock {pick['agent']}: {pick['reason']}")
        
        return "\n".join(lines)
