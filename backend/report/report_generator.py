"""
Scouting Report Generator

Generates HTML and PDF scouting reports from analyzed data.
"""

import os
import io
import logging
from datetime import datetime
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, Image, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

logger = logging.getLogger(__name__)


class ScoutingReportGenerator:
    """
    Generates HTML and PDF scouting reports from analysis data.
    """
    
    # Valorant color scheme
    COLORS = {
        'primary': '#ff4655',
        'secondary': '#0f1923',
        'accent': '#fffbf5',
        'dark': '#1a1a2e',
        'success': '#4ade80',
        'warning': '#fbbf24',
        'danger': '#ef4444',
    }
    
    def __init__(self, team_name: str):
        """
        Initialize the report generator.
        
        Args:
            team_name: Name of the team being scouted
        """
        self.team_name = team_name
        self._analysis_data: dict = {}
    
    def load_data(
        self,
        strategy_analysis: dict,
        player_analyses: list[dict],
        comp_analysis: dict,
        counter_strategies: dict
    ) -> None:
        """
        Load all analysis data for report generation.
        """
        logger.info("=" * 80)
        logger.info(f"REPORT GENERATOR - LOADING DATA FOR: {self.team_name}")
        logger.info("=" * 80)
        
        # Log input data structure
        logger.info(f"Strategy analysis:")
        logger.info(f"  Matches: {strategy_analysis.get('matches_analyzed', 0)}")
        logger.info(f"  Rounds: {strategy_analysis.get('rounds_analyzed', 0)}")
        logger.info(f"  Keys: {list(strategy_analysis.keys())}")
        
        logger.info(f"Player analyses: {len(player_analyses)} players")
        if player_analyses:
            logger.info(f"  Sample player keys: {list(player_analyses[0].keys())}")
        
        logger.info(f"Composition analysis:")
        logger.info(f"  Total games: {comp_analysis.get('total_games_analyzed', 0)}")
        logger.info(f"  Unique comps: {comp_analysis.get('unique_compositions', 0)}")
        logger.info(f"  Most played: {len(comp_analysis.get('most_played', []))}")
        logger.info(f"  Keys: {list(comp_analysis.keys())}")
        
        logger.info(f"Counter-strategies:")
        logger.info(f"  Total suggestions: {counter_strategies.get('total_suggestions', 0)}")
        logger.info(f"  High priority: {len(counter_strategies.get('high_priority', []))}")
        logger.info(f"  Keys: {list(counter_strategies.keys())}")
        
        logger.info("=" * 80)
        
        self._analysis_data = {
            'strategy': strategy_analysis,
            'players': player_analyses,
            'compositions': comp_analysis,
            'counters': counter_strategies,
            'generated_at': datetime.now().isoformat(),
        }
    
    def generate_html_report(self) -> str:
        """
        Generate an HTML scouting report.
        
        Returns:
            Complete HTML string for the report
        """
        strategy = self._analysis_data.get('strategy', {})
        players = self._analysis_data.get('players', [])
        comps = self._analysis_data.get('compositions', {})
        counters = self._analysis_data.get('counters', {})
        
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Scouting Report: {self.team_name}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {{
            --valorant-red: #ff4655;
            --valorant-dark: #0f1923;
        }}
        body {{
            background: linear-gradient(135deg, #0a1118 0%, #1a2634 50%, #0f1923 100%);
            min-height: 100vh;
        }}
        .glow {{
            box-shadow: 0 0 20px rgba(255, 70, 85, 0.2);
        }}
        .section-card {{
            animation: fadeInUp 0.5s ease-out forwards;
            opacity: 0;
        }}
        @keyframes fadeInUp {{
            from {{
                opacity: 0;
                transform: translateY(20px);
            }}
            to {{
                opacity: 1;
                transform: translateY(0);
            }}
        }}
        .section-card:nth-child(1) {{ animation-delay: 0.1s; }}
        .section-card:nth-child(2) {{ animation-delay: 0.2s; }}
        .section-card:nth-child(3) {{ animation-delay: 0.3s; }}
        .section-card:nth-child(4) {{ animation-delay: 0.4s; }}
        .stat-bar {{
            transition: width 1s ease-out;
        }}
    </style>
</head>
<body class="text-gray-100 p-4 md:p-8">
    <div class="max-w-6xl mx-auto">
        <!-- Header -->
        <header class="text-center mb-8">
            <h1 class="text-4xl md:text-5xl font-bold mb-2">
                <span class="text-[#ff4655]">SCOUTING REPORT</span>
            </h1>
            <h2 class="text-2xl md:text-3xl text-white font-semibold">{self.team_name}</h2>
            <p class="text-gray-400 mt-2">Generated: {datetime.now().strftime('%B %d, %Y at %H:%M')}</p>
        </header>
        
        <!-- Quick Stats -->
        <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            {self._generate_quick_stats_html(strategy, comps)}
        </div>
        
        <!-- Key Strategies Section -->
        <section class="section-card bg-gray-900/80 rounded-2xl p-6 mb-6 border border-gray-700/50 glow">
            <h2 class="text-2xl font-bold mb-4 flex items-center gap-2">
                <span class="text-2xl">🎯</span>
                <span class="text-[#ff4655]">Key Strategies</span>
            </h2>
            {self._generate_strategy_html(strategy)}
        </section>
        
        <!-- Player Analysis Section -->
        <section class="section-card bg-gray-900/80 rounded-2xl p-6 mb-6 border border-gray-700/50 glow">
            <h2 class="text-2xl font-bold mb-4 flex items-center gap-2">
                <span class="text-2xl">👥</span>
                <span class="text-[#ff4655]">Player Analysis</span>
            </h2>
            {self._generate_players_html(players)}
        </section>
        
        <!-- Team Compositions Section -->
        <section class="section-card bg-gray-900/80 rounded-2xl p-6 mb-6 border border-gray-700/50 glow">
            <h2 class="text-2xl font-bold mb-4 flex items-center gap-2">
                <span class="text-2xl">🛡️</span>
                <span class="text-[#ff4655]">Team Compositions</span>
            </h2>
            {self._generate_comps_html(comps)}
        </section>
        
        <!-- Counter Strategies Section -->
        <section class="section-card bg-gray-900/80 rounded-2xl p-6 mb-6 border border-gray-700/50 glow">
            <h2 class="text-2xl font-bold mb-4 flex items-center gap-2">
                <span class="text-2xl">⚔️</span>
                <span class="text-[#ff4655]">How to Win</span>
            </h2>
            {self._generate_counters_html(counters)}
        </section>
        
        <!-- Charts Section -->
        <section class="section-card bg-gray-900/80 rounded-2xl p-6 mb-6 border border-gray-700/50 glow">
            <h2 class="text-2xl font-bold mb-4 flex items-center gap-2">
                <span class="text-2xl">📊</span>
                <span class="text-[#ff4655]">Visualizations</span>
            </h2>
            <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <!-- Economy Distribution Chart -->
                <div class="bg-gray-800/50 rounded-xl p-4">
                    <h3 class="text-lg font-semibold mb-3 text-center">💰 Economy Distribution</h3>
                    {self._generate_economy_chart_html(strategy)}
                </div>
                <!-- Position Heatmap / Defaults -->
                <div class="bg-gray-800/50 rounded-xl p-4">
                    <h3 class="text-lg font-semibold mb-3 text-center">📍 Default Positions</h3>
                    {self._generate_position_viz_html(strategy)}
                </div>
            </div>
        </section>
        
        <!-- Export Button -->
        <div class="text-center mt-8">
            <button 
                onclick="exportPDF()"
                class="px-8 py-3 bg-gradient-to-r from-[#ff4655] to-[#ff6b6b] text-white font-bold rounded-lg hover:shadow-lg hover:shadow-[#ff4655]/25 transition-all duration-300 transform hover:scale-105"
            >
                📥 Export as PDF
            </button>
        </div>
    </div>
    
    <!-- Chart.js Configuration -->
    <script>
        {self._generate_chart_js(strategy, comps)}
        
        function exportPDF() {{
            window.location.href = '/api/export-pdf?team={self.team_name}';
        }}
    </script>
</body>
</html>
"""
        return html
    
    def _generate_quick_stats_html(self, strategy: dict, comps: dict) -> str:
        """Generate quick stats cards."""
        matches = comps.get('total_games_analyzed', 0)
        rounds = strategy.get('rounds_analyzed', 0)
        pistol_wr = strategy.get('pistol_rounds', {}).get('overall_win_rate', 0)
        unique_comps = comps.get('unique_compositions', 0)
        
        return f"""
        <div class="bg-gray-800/50 rounded-xl p-4 text-center border border-gray-700/30">
            <p class="text-3xl font-bold text-[#ff4655]">{matches}</p>
            <p class="text-gray-400 text-sm">Matches Analyzed</p>
        </div>
        <div class="bg-gray-800/50 rounded-xl p-4 text-center border border-gray-700/30">
            <p class="text-3xl font-bold text-[#ff4655]">{rounds}</p>
            <p class="text-gray-400 text-sm">Total Rounds</p>
        </div>
        <div class="bg-gray-800/50 rounded-xl p-4 text-center border border-gray-700/30">
            <p class="text-3xl font-bold text-[#ff4655]">{pistol_wr:.0%}</p>
            <p class="text-gray-400 text-sm">Pistol Win Rate</p>
        </div>
        <div class="bg-gray-800/50 rounded-xl p-4 text-center border border-gray-700/30">
            <p class="text-3xl font-bold text-[#ff4655]">{unique_comps}</p>
            <p class="text-gray-400 text-sm">Unique Comps</p>
        </div>
        """
    
    def _generate_strategy_html(self, strategy: dict) -> str:
        """Generate strategy section HTML."""
        pistol = strategy.get('pistol_rounds', {})
        attack = pistol.get('attack', {})
        defense = pistol.get('defense', {})
        default_setup = strategy.get('default_setup', {})
        rounds = strategy.get('rounds_analyzed', 0)
        
        # Calculate attack/defense performance from rounds data
        attack_wr = attack.get('attack_style', 'Analyzing patterns...')
        defense_wr = defense.get('win_rate', 0) if isinstance(defense.get('win_rate'), (int, float)) else 0
        
        return f"""
        <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
            <!-- Pistol Rounds -->
            <div class="bg-gray-800/50 rounded-xl p-4">
                <h3 class="font-semibold text-lg mb-3 text-[#ff4655]">🔫 Pistol Rounds</h3>
                <ul class="space-y-2 text-gray-300">
                    <li><span class="text-gray-500">Overall Win Rate:</span> 
                        <span class="text-[#ff4655] font-bold">{pistol.get('overall_win_rate', 0):.0%}</span>
                    </li>
                    <li><span class="text-gray-500">Total Pistol Rounds:</span> {pistol.get('total_pistol_rounds', 0)}</li>
                    <li><span class="text-gray-500">Attack Pistol Style:</span> {attack.get('attack_style', 'Default/Split')}</li>
                    <li><span class="text-gray-500">Defense Pistol WR:</span> {defense_wr:.0%}</li>
                </ul>
            </div>
            
            <!-- Side Performance -->
            <div class="bg-gray-800/50 rounded-xl p-4">
                <h3 class="font-semibold text-lg mb-3 text-[#ff4655]">⚔️ Side Performance</h3>
                {self._generate_side_performance_html(strategy)}
            </div>
            
            <!-- Round Statistics / First Kill Analysis -->
            <div class="bg-gray-800/50 rounded-xl p-4">
                <h3 class="font-semibold text-lg mb-3 text-[#ff4655]">🎯 First Kill Analysis</h3>
                {self._generate_first_kill_html(strategy)}
            </div>
            
            <!-- Default Setup -->
            <div class="bg-gray-800/50 rounded-xl p-4">
                <h3 class="font-semibold text-lg mb-3 text-[#ff4655]">🛡️ Default Setup</h3>
                {self._generate_default_setup_html(default_setup)}
            </div>
        </div>
        """
    
    def _generate_site_pref_list(self, site_prefs: dict) -> str:
        """Generate site preference list items."""
        items = []
        for key, value in site_prefs.items():
            if key.endswith('_rate') and isinstance(value, (int, float)):
                site = key.replace('_rate', '').upper()
                percent = f"{value:.0%}"
                items.append(f'<li><span class="text-gray-500">{site} Site:</span> {percent}</li>')
        return '\n'.join(items)
    
    def _generate_side_performance_html(self, strategy: dict) -> str:
        """Generate side performance HTML using enhanced stats when available."""
        enhanced = strategy.get('enhanced_stats', {})
        
        if enhanced.get('available'):
            attack_wr = enhanced.get('attack_win_rate', 0)
            defense_wr = enhanced.get('defense_win_rate', 0)
            attack_rounds = enhanced.get('attack_rounds', 0)
            defense_rounds = enhanced.get('defense_rounds', 0)
            attack_wins = enhanced.get('attack_wins', 0)
            defense_wins = enhanced.get('defense_wins', 0)
            
            return f"""
            <div class="space-y-3">
                <div>
                    <div class="flex justify-between text-sm mb-1">
                        <span class="text-orange-400">⚔️ Attack Side</span>
                        <span class="text-[#ff4655] font-bold">{attack_wr:.0%} Win Rate</span>
                    </div>
                    <p class="text-xs text-gray-400">{attack_wins}/{attack_rounds} rounds won</p>
                    <div class="w-full bg-gray-700 rounded-full h-2 mt-1">
                        <div class="bg-orange-500 h-2 rounded-full" style="width: {attack_wr * 100}%"></div>
                    </div>
                </div>
                <div>
                    <div class="flex justify-between text-sm mb-1">
                        <span class="text-blue-400">🛡️ Defense Side</span>
                        <span class="text-[#ff4655] font-bold">{defense_wr:.0%} Win Rate</span>
                    </div>
                    <p class="text-xs text-gray-400">{defense_wins}/{defense_rounds} rounds won</p>
                    <div class="w-full bg-gray-700 rounded-full h-2 mt-1">
                        <div class="bg-blue-500 h-2 rounded-full" style="width: {defense_wr * 100}%"></div>
                    </div>
                </div>
            </div>
            """
        else:
            # Fallback to basic stats
            pistol = strategy.get('pistol_rounds', {})
            defense = pistol.get('defense', {})
            defense_wr = defense.get('win_rate', 0) if isinstance(defense.get('win_rate'), (int, float)) else 0
            return f"""
            <div class="space-y-2">
                <p class="text-gray-400 text-sm">Side performance data requires event logs.</p>
                <p class="text-xs text-gray-500">Pistol defense win rate: {defense_wr:.0%}</p>
            </div>
            """
    
    def _generate_first_kill_html(self, strategy: dict) -> str:
        """Generate first kill analysis HTML using enhanced stats."""
        enhanced = strategy.get('enhanced_stats', {})
        rounds = strategy.get('rounds_analyzed', 0)
        matches = strategy.get('matches_analyzed', 0)
        
        if enhanced.get('available'):
            fk_wr = enhanced.get('first_kill_win_rate', 0)
            fk_won = enhanced.get('first_kills_won', 0)
            fk_lost = enhanced.get('first_kills_lost', 0)
            total_kills = enhanced.get('total_kills', 0)
            hs_rate = enhanced.get('headshot_rate', 0)
            
            return f"""
            <ul class="space-y-2 text-gray-300">
                <li>
                    <span class="text-gray-500">First Kill Impact:</span>
                    <span class="text-[#ff4655] font-bold ml-2">{fk_wr:.0%}</span>
                    <span class="text-gray-500 text-xs ml-1">win rate when getting FK</span>
                </li>
                <li><span class="text-gray-500">Rounds Won with FK:</span> {fk_won}</li>
                <li><span class="text-gray-500">Rounds Lost without FK:</span> {fk_lost}</li>
                <li class="border-t border-gray-700 pt-2 mt-2">
                    <span class="text-gray-500">Total Kills Tracked:</span> {total_kills}
                </li>
                <li><span class="text-gray-500">Rounds Analyzed:</span> {rounds}</li>
            </ul>
            """
        else:
            return f"""
            <ul class="space-y-2 text-gray-300">
                <li><span class="text-gray-500">Total Rounds:</span> 
                    <span class="font-bold">{rounds}</span>
                </li>
                <li><span class="text-gray-500">Matches Analyzed:</span> {matches}</li>
                <li class="text-xs text-gray-500 italic mt-2">
                    First kill data requires detailed event logs
                </li>
            </ul>
            """
    
    def _generate_economy_chart_html(self, strategy: dict) -> str:
        """Generate economy distribution visualization HTML."""
        economy = strategy.get('economy_data', {})
        
        if not economy.get('available'):
            return """
            <div class="flex flex-col items-center justify-center h-48 text-gray-500">
                <p>Economy data not available</p>
                <p class="text-xs mt-2">Requires File Download API events</p>
            </div>
            """
        
        buy_dist = economy.get('buy_distribution', {})
        eco = buy_dist.get('eco', 0)
        force = buy_dist.get('force', 0)
        full_buy = buy_dist.get('full_buy', 0)
        total = eco + force + full_buy or 1
        
        eco_pct = eco / total * 100
        force_pct = force / total * 100
        full_pct = full_buy / total * 100
        
        return f"""
        <div class="space-y-4">
            <!-- Eco Rounds -->
            <div>
                <div class="flex justify-between text-sm mb-1">
                    <span class="text-yellow-400">🟡 Eco Rounds</span>
                    <span class="text-gray-400">{eco} ({eco_pct:.0f}%)</span>
                </div>
                <div class="w-full bg-gray-700 rounded-full h-3">
                    <div class="bg-yellow-500 h-3 rounded-full" style="width: {eco_pct}%"></div>
                </div>
            </div>
            <!-- Force Buy -->
            <div>
                <div class="flex justify-between text-sm mb-1">
                    <span class="text-orange-400">🟠 Force Buy</span>
                    <span class="text-gray-400">{force} ({force_pct:.0f}%)</span>
                </div>
                <div class="w-full bg-gray-700 rounded-full h-3">
                    <div class="bg-orange-500 h-3 rounded-full" style="width: {force_pct}%"></div>
                </div>
            </div>
            <!-- Full Buy -->
            <div>
                <div class="flex justify-between text-sm mb-1">
                    <span class="text-green-400">🟢 Full Buy</span>
                    <span class="text-gray-400">{full_buy} ({full_pct:.0f}%)</span>
                </div>
                <div class="w-full bg-gray-700 rounded-full h-3">
                    <div class="bg-green-500 h-3 rounded-full" style="width: {full_pct}%"></div>
                </div>
            </div>
            <p class="text-xs text-gray-500 text-center mt-2">
                Avg Loadout: ${economy.get('avg_loadout', 0):,.0f}
            </p>
        </div>
        """
    
    def _generate_position_viz_html(self, strategy: dict) -> str:
        """Generate position/default setup visualization HTML."""
        position = strategy.get('position_data', {})
        
        if not position.get('available'):
            return """
            <div class="flex flex-col items-center justify-center h-48 text-gray-500">
                <p>Position data not available</p>
                <p class="text-xs mt-2">Requires File Download API events</p>
            </div>
            """
        
        map_info = position.get('map', {})
        map_name = map_info.get('name', 'Unknown').capitalize()
        positions = position.get('positions', {})
        total_pos = position.get('total_positions', 0)
        
        # Create player position list
        player_items = []
        for player, pos_list in list(positions.items())[:5]:
            if pos_list:
                avg_x = sum(p['x'] for p in pos_list) / len(pos_list)
                avg_y = sum(p['y'] for p in pos_list) / len(pos_list)
                player_items.append(f"""
                <div class="flex justify-between items-center text-sm py-1 border-b border-gray-700">
                    <span class="text-gray-300">{player}</span>
                    <span class="text-xs text-gray-500">({avg_x:.0f}, {avg_y:.0f})</span>
                </div>
                """)
        
        players_html = ''.join(player_items)
        
        return f"""
        <div class="space-y-3">
            <div class="flex justify-between items-center">
                <span class="text-[#ff4655] font-semibold">🗺️ {map_name}</span>
                <span class="text-xs text-gray-500">{total_pos} positions tracked</span>
            </div>
            <div class="bg-gray-900/50 rounded-lg p-3">
                <p class="text-xs text-gray-400 mb-2">Average End Positions:</p>
                {players_html}
            </div>
            <p class="text-xs text-gray-500 text-center italic">
                Map overlay visualization coming soon
            </p>
        </div>
        """
    
    def _generate_default_setup_html(self, default: dict) -> str:
        """Generate default setup HTML."""
        most_common = default.get('most_common', 'N/A')
        frequency = default.get('frequency', 0)
        map_specific = default.get('map_specific', {})
        
        map_items = ''.join([
            f'<span class="bg-gray-700 px-2 py-1 rounded text-sm">{m}: {s}</span>'
            for m, s in list(map_specific.items())[:4]
        ])
        
        return f"""
        <ul class="space-y-2 text-gray-300">
            <li><span class="text-gray-500">Most Common:</span> 
                <span class="text-[#ff4655] font-bold">{most_common}</span>
            </li>
            <li><span class="text-gray-500">Frequency:</span> {frequency:.0%}</li>
            <li class="mt-3">
                <span class="text-gray-500 block mb-2">Map-Specific:</span>
                <div class="flex flex-wrap gap-2">{map_items}</div>
            </li>
        </ul>
        """
    
    def _generate_players_html(self, players: list) -> str:
        """Generate player analysis HTML."""
        if not players:
            return '<p class="text-gray-400">No player data available</p>'
        
        player_cards = []
        for player in players[:5]:  # Top 5 players
            name = player.get('player_name', 'Unknown')
            stats = player.get('stats', {})
            agents = player.get('agent_pool', [])
            notable = player.get('notable', '')
            role = player.get('primary_role', 'Flex')
            
            # Handle notable field - can be string or dict (from statistical improvements)
            if isinstance(notable, dict):
                notable_text = notable.get('summary', '')
            else:
                notable_text = str(notable) if notable else ''
            
            # Truncate notable text
            notable_display = notable_text[:100] + '...' if len(notable_text) > 100 else notable_text
            
            # Agent badges
            agent_badges = ''.join([
                f'<span class="bg-gray-700 px-2 py-1 rounded text-xs">{a.get("agent", "?")} ({a.get("pick_rate", 0):.0%})</span>'
                for a in agents[:3]
            ])
            
            player_cards.append(f"""
            <div class="bg-gray-800/50 rounded-xl p-4 border border-gray-700/30">
                <div class="flex justify-between items-start mb-3">
                    <div>
                        <h3 class="font-bold text-lg text-white">{name}</h3>
                        <p class="text-[#ff4655] text-sm">{role}</p>
                    </div>
                    <div class="text-right">
                        <p class="text-2xl font-bold text-[#ff4655]">{stats.get('kd_ratio', 0):.2f}</p>
                        <p class="text-gray-400 text-xs">K/D</p>
                    </div>
                </div>
                <div class="grid grid-cols-3 gap-2 mb-3 text-center">
                    <div class="bg-gray-900/50 rounded p-2">
                        <p class="font-bold">{stats.get('avg_kills', 0):.1f}</p>
                        <p class="text-xs text-gray-400">Kills</p>
                    </div>
                    <div class="bg-gray-900/50 rounded p-2">
                        <p class="font-bold">{stats.get('avg_deaths', 0):.1f}</p>
                        <p class="text-xs text-gray-400">Deaths</p>
                    </div>
                    <div class="bg-gray-900/50 rounded p-2">
                        <p class="font-bold">{stats.get('first_bloods_per_match', 0):.1f}</p>
                        <p class="text-xs text-gray-400">FB/Match</p>
                    </div>
                </div>
                <div class="mb-3">
                    <p class="text-gray-500 text-xs mb-1">Agent Pool</p>
                    <div class="flex flex-wrap gap-1">{agent_badges}</div>
                </div>
                <p class="text-xs text-gray-400 italic">{notable_display}</p>
            </div>
            """)
        
        return f"""
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {''.join(player_cards)}
        </div>
        """
    
    def _generate_comps_html(self, comps: dict) -> str:
        """Generate compositions section HTML."""
        most_played = comps.get('most_played', [])
        map_specific = comps.get('map_specific', {})
        unusual = comps.get('unusual_comps', [])
        
        # Most played comps
        comp_cards = []
        for i, comp in enumerate(most_played[:3]):
            agents = comp.get('comp', [])
            agent_list = ', '.join(agents)
            maps = ', '.join(comp.get('maps', [])[:3])
            
            comp_cards.append(f"""
            <div class="bg-gray-800/50 rounded-xl p-4 border border-gray-700/30">
                <div class="flex justify-between items-center mb-2">
                    <span class="text-[#ff4655] font-bold">#{i+1}</span>
                    <span class="text-sm text-gray-400">{comp.get('pick_rate', 0):.0%} pick rate</span>
                </div>
                <p class="text-sm mb-2">{agent_list}</p>
                <div class="flex justify-between text-xs">
                    <span class="text-gray-500">Maps: {maps}</span>
                    <span class="text-green-400">{comp.get('win_rate', 0):.0%} WR</span>
                </div>
            </div>
            """)
        
        # Map-specific summary
        map_items = ''.join([
            f'<div class="bg-gray-800/50 rounded p-2 text-center"><p class="text-[#ff4655] font-semibold text-sm">{m}</p><p class="text-xs text-gray-400">{", ".join(c.get("comp", [])[:3])}...</p></div>'
            for m, c in list(map_specific.items())[:4]
        ])
        
        return f"""
        <div class="mb-6">
            <h3 class="font-semibold text-lg mb-3">Most Played Compositions</h3>
            <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                {''.join(comp_cards)}
            </div>
        </div>
        <div>
            <h3 class="font-semibold text-lg mb-3">Map-Specific Preferences</h3>
            <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
                {map_items}
            </div>
        </div>
        """
    
    def _generate_counters_html(self, counters: dict) -> str:
        """Generate counter-strategies section HTML."""
        high = counters.get('high_priority', [])
        medium = counters.get('medium_priority', [])
        map_strat = counters.get('map_strategy', {})
        ban_priorities = counters.get('ban_priorities', [])
        counter_picks = counters.get('counter_picks', [])
        
        # High priority items
        high_items = ''.join([
            f'<li class="flex items-start gap-2"><span class="text-[#ff4655]">●</span><div><p class="font-semibold">{item.get("suggestion", "")}</p><p class="text-xs text-gray-400">{item.get("reasoning", "")}</p></div></li>'
            for item in high[:4]
        ])
        
        # Medium priority items
        medium_items = ''.join([
            f'<li class="flex items-start gap-2"><span class="text-yellow-400">●</span><div><p>{item.get("suggestion", "")}</p><p class="text-xs text-gray-400">{item.get("reasoning", "")}</p></div></li>'
            for item in medium[:3]
        ])
        
        # Strategy recommendations (map bans + player focus)
        strategy_items = []
        for item in ban_priorities[:4]:
            item_type = item.get('type', 'unknown')
            target = item.get('target', 'N/A')
            priority = item.get('priority', 'Medium')
            reason = item.get('reason', '')
            
            if item_type == 'map_ban':
                icon = '🗺️'
                label = f'Ban {target}'
                color = 'red'
            else:  # player_focus
                icon = '🎯'
                label = f'Target {target}'
                color = 'yellow'
            
            strategy_items.append(
                f'<div class="bg-gray-700/50 rounded-lg p-3 border border-{color}-500/30">'
                f'<div class="flex items-center gap-2 mb-1">'
                f'<span>{icon}</span>'
                f'<span class="font-semibold text-{color}-400">{label}</span>'
                f'<span class="text-xs bg-{color}-900/50 px-2 py-0.5 rounded">{priority}</span>'
                f'</div>'
                f'<p class="text-xs text-gray-400">{reason}</p>'
                f'</div>'
            )
        
        strategy_html = ''.join(strategy_items) if strategy_items else '<p class="text-gray-400 text-sm">No specific recommendations</p>'
        
        # Counter picks
        pick_badges = ''.join([
            f'<span class="bg-green-900/50 border border-green-500/30 px-3 py-1 rounded-full text-sm">{p.get("agent", "")}</span>'
            for p in counter_picks[:3]
        ])
        
        return f"""
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <!-- High Priority -->
            <div class="bg-red-900/20 border border-red-500/30 rounded-xl p-4">
                <h3 class="font-semibold text-lg mb-3 text-red-400">🔴 High Priority</h3>
                <ul class="space-y-3">
                    {high_items}
                </ul>
            </div>
            
            <!-- Medium Priority -->
            <div class="bg-yellow-900/20 border border-yellow-500/30 rounded-xl p-4">
                <h3 class="font-semibold text-lg mb-3 text-yellow-400">🟡 Medium Priority</h3>
                <ul class="space-y-3">
                    {medium_items}
                </ul>
            </div>
        </div>
        
        <!-- Strategic Recommendations -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mt-6">
            <div class="bg-gray-800/50 rounded-xl p-4">
                <h3 class="font-semibold mb-3">📋 Strategic Recommendations</h3>
                <div class="space-y-2">
                    {strategy_html}
                </div>
            </div>
            <div class="bg-gray-800/50 rounded-xl p-4">
                <h3 class="font-semibold mb-3">🛡️ Counter-Pick Agents</h3>
                <p class="text-xs text-gray-500 mb-2">Play these agents to counter their composition</p>
                <div class="flex flex-wrap gap-2">{pick_badges or '<span class="text-gray-400 text-sm">Analyze more data for suggestions</span>'}</div>
                
                <h3 class="font-semibold mb-2 mt-4">🗺️ Map Strategy</h3>
                <p class="text-red-400 mb-1">BAN: {map_strat.get('ban', 'N/A')}</p>
                <p class="text-green-400">PICK: {map_strat.get('pick', 'N/A')}</p>
            </div>
        </div>
        """
    
    def _generate_chart_js(self, strategy: dict, comps: dict) -> str:
        """Generate Chart.js configuration."""
        # Site preferences data
        site_prefs = strategy.get('site_preferences', {})
        site_labels = []
        site_data = []
        
        for key, value in site_prefs.items():
            if key.endswith('_rate') and isinstance(value, (int, float)):
                site_labels.append(key.replace('_rate', '').upper())
                site_data.append(round(value * 100, 1))
        
        # Composition data
        most_played = comps.get('most_played', [])
        comp_labels = [f"Comp {i+1}" for i in range(len(most_played))]
        comp_data = [c.get('games_played', 0) for c in most_played]
        
        return f"""
        // Site Preference Bar Chart
        new Chart(document.getElementById('siteChart'), {{
            type: 'bar',
            data: {{
                labels: {site_labels},
                datasets: [{{
                    label: 'Attack %',
                    data: {site_data},
                    backgroundColor: [
                        'rgba(255, 70, 85, 0.8)',
                        'rgba(78, 204, 163, 0.8)',
                        'rgba(255, 193, 7, 0.8)'
                    ],
                    borderColor: [
                        'rgb(255, 70, 85)',
                        'rgb(78, 204, 163)',
                        'rgb(255, 193, 7)'
                    ],
                    borderWidth: 2,
                    borderRadius: 8
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    legend: {{ display: false }}
                }},
                scales: {{
                    y: {{
                        beginAtZero: true,
                        max: 100,
                        ticks: {{ color: '#9ca3af' }},
                        grid: {{ color: 'rgba(156, 163, 175, 0.1)' }}
                    }},
                    x: {{
                        ticks: {{ color: '#9ca3af' }},
                        grid: {{ display: false }}
                    }}
                }}
            }}
        }});
        
        // Composition Distribution Pie Chart
        new Chart(document.getElementById('compChart'), {{
            type: 'doughnut',
            data: {{
                labels: {comp_labels},
                datasets: [{{
                    data: {comp_data},
                    backgroundColor: [
                        'rgba(255, 70, 85, 0.8)',
                        'rgba(78, 204, 163, 0.8)',
                        'rgba(255, 193, 7, 0.8)',
                        'rgba(147, 51, 234, 0.8)',
                        'rgba(59, 130, 246, 0.8)'
                    ],
                    borderColor: '#1f2937',
                    borderWidth: 3
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    legend: {{
                        position: 'bottom',
                        labels: {{ color: '#9ca3af' }}
                    }}
                }},
                cutout: '60%'
            }}
        }});
        """
    
    def generate_pdf_report(self, output_path: str) -> str:
        """
        Generate a PDF scouting report.
        
        Args:
            output_path: Path to save the PDF file
            
        Returns:
            Path to the generated PDF
        """
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=50,
            leftMargin=50,
            topMargin=50,
            bottomMargin=50
        )
        
        # Custom styles
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'Title',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#ff4655'),
            alignment=TA_CENTER,
            spaceAfter=10
        )
        
        subtitle_style = ParagraphStyle(
            'Subtitle',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.white,
            alignment=TA_CENTER,
            spaceAfter=20
        )
        
        section_style = ParagraphStyle(
            'Section',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#ff4655'),
            spaceBefore=15,
            spaceAfter=10
        )
        
        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#333333'),
            spaceAfter=8
        )
        
        # Build PDF content
        story = []
        
        # Title
        story.append(Paragraph("SCOUTING REPORT", title_style))
        story.append(Paragraph(self.team_name, subtitle_style))
        story.append(Paragraph(
            f"Generated: {datetime.now().strftime('%B %d, %Y')}",
            ParagraphStyle('Date', alignment=TA_CENTER, fontSize=10, textColor=colors.gray)
        ))
        story.append(Spacer(1, 20))
        story.append(HRFlowable(width="100%", color=colors.HexColor('#ff4655')))
        story.append(Spacer(1, 20))
        
        # Key Strategies Section
        story.append(Paragraph("🎯 KEY STRATEGIES", section_style))
        story.extend(self._build_strategy_pdf(body_style))
        
        # Player Analysis
        story.append(Paragraph("👥 PLAYER ANALYSIS", section_style))
        story.extend(self._build_players_pdf(body_style, styles))
        
        # Compositions
        story.append(Paragraph("🛡️ TEAM COMPOSITIONS", section_style))
        story.extend(self._build_comps_pdf(body_style, styles))
        
        # Counter Strategies
        story.append(Paragraph("⚔️ HOW TO WIN", section_style))
        story.extend(self._build_counters_pdf(body_style, styles))
        
        # Build PDF
        doc.build(story)
        logger.info(f"PDF report generated: {output_path}")
        
        return output_path
    
    def _build_strategy_pdf(self, body_style) -> list:
        """Build strategy section for PDF."""
        elements = []
        strategy = self._analysis_data.get('strategy', {})
        
        pistol = strategy.get('pistol_rounds', {})
        attack = pistol.get('attack', {})
        tempo = strategy.get('tempo', {})
        
        elements.append(Paragraph(
            f"<b>Pistol Attack Style:</b> {attack.get('attack_style', 'N/A')}", 
            body_style
        ))
        elements.append(Paragraph(
            f"<b>Rush Frequency:</b> {attack.get('rush_frequency', 0):.0%}", 
            body_style
        ))
        elements.append(Paragraph(
            f"<b>Most Targeted Site:</b> {attack.get('most_targeted_site', 'N/A')}", 
            body_style
        ))
        elements.append(Paragraph(
            f"<b>Tempo Style:</b> {tempo.get('style', 'N/A')}", 
            body_style
        ))
        elements.append(Spacer(1, 10))
        
        return elements
    
    def _build_players_pdf(self, body_style, styles) -> list:
        """Build players section for PDF."""
        elements = []
        players = self._analysis_data.get('players', [])
        
        if not players:
            elements.append(Paragraph("No player data available", body_style))
            return elements
        
        # Create player table
        table_data = [['Player', 'Role', 'K/D', 'FB/Match', 'Top Agent']]
        
        for player in players[:5]:
            name = player.get('player_name', 'Unknown')
            role = player.get('primary_role', 'Flex')
            stats = player.get('stats', {})
            agents = player.get('agent_pool', [])
            top_agent = agents[0].get('agent', 'N/A') if agents else 'N/A'
            
            table_data.append([
                name,
                role,
                f"{stats.get('kd_ratio', 0):.2f}",
                f"{stats.get('first_bloods_per_match', 0):.1f}",
                top_agent
            ])
        
        table = Table(table_data, colWidths=[100, 80, 50, 60, 80])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#ff4655')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.gray),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#f8f8f8'), colors.white]),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 15))
        
        return elements
    
    def _build_comps_pdf(self, body_style, styles) -> list:
        """Build compositions section for PDF."""
        elements = []
        comps = self._analysis_data.get('compositions', {})
        most_played = comps.get('most_played', [])
        
        for i, comp in enumerate(most_played[:3], 1):
            agents = ', '.join(comp.get('comp', []))
            elements.append(Paragraph(
                f"<b>#{i}:</b> {agents} - Pick Rate: {comp.get('pick_rate', 0):.0%}, Win Rate: {comp.get('win_rate', 0):.0%}",
                body_style
            ))
        
        elements.append(Spacer(1, 10))
        return elements
    
    def _build_counters_pdf(self, body_style, styles) -> list:
        """Build counter-strategies section for PDF."""
        elements = []
        counters = self._analysis_data.get('counters', {})
        
        elements.append(Paragraph("<b>High Priority Actions:</b>", body_style))
        for item in counters.get('high_priority', [])[:3]:
            elements.append(Paragraph(
                f"• {item.get('suggestion', '')}",
                body_style
            ))
        
        elements.append(Spacer(1, 10))
        
        map_strat = counters.get('map_strategy', {})
        elements.append(Paragraph(
            f"<b>Map Strategy:</b> BAN {map_strat.get('ban', 'N/A')} | PICK {map_strat.get('pick', 'N/A')}",
            body_style
        ))
        
        return elements
