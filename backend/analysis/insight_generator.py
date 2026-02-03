from typing import Dict, List, Any

class InsightGenerator:
    """
    Analyzes strategic data to generate actionable textual insights (Coach's Clipboard).
    """
    
    def __init__(self, team_name: str):
        self.team_name = team_name

    def generate_insights(self, strategy_data: Dict[str, Any]) -> List[Dict[str, str]]:
        """
        Generates a list of insights based on the provided strategy data.
        Returns a list of dicts: {'type': 'risk'|'opportunity'|'info', 'text': '...'}
        """
        insights = []
        
        # 1. Pistol Round Analysis
        pistol = strategy_data.get('pistol_rounds', {})
        if pistol:
            attack = pistol.get('attack', {})
            if attack.get('rush_success_rate', 0) > 0.7:
                insights.append({
                    'type': 'risk',
                    'title': 'High Threat Pistol Rush',
                    'text': f"{self.team_name} has a {int(attack.get('rush_success_rate')*100)}% success rate on pistol rushes. Expect heavy aggression."
                })
            
            common_site = attack.get('most_targeted_site')
            if common_site:
                insights.append({
                    'type': 'info',
                    'title': 'Pistol Preference',
                    'text': f"They strongly favor {common_site} site execution on pistol rounds."
                })

        # 2. Utility Analysis
        utility = strategy_data.get('utility_usage', {})
        if utility and utility.get('available'):
            most_used = utility.get('most_used_overall')
            if most_used:
                insights.append({
                    'type': 'info',
                    'title': 'Key Utility',
                    'text': f"Heavy reliance on {most_used}. Consider specific counter-utility."
                })
                
            # Check for specific high-impact abilities in top lists
            # This is a basic check, can be expanded with specific ability IDs if needed
            blind_count = 0
            for item in utility.get('attack_top', []) + utility.get('defense_top', []):
                name = item.get('name', '').lower()
                if 'flash' in name or 'blind' in name or 'curveball' in name or 'leer' in name:
                    blind_count += item.get('count', 0)
            
            if blind_count > 10: # Arbitrary threshold for "heavy flash usage"
                 insights.append({
                    'type': 'risk',
                    'title': 'Flash Heavy',
                    'text': "Enemy comp relies heavily on flashes for entry. Anti-flash positioning is critical."
                })

        # 3. Tempo Analysis
        tempo = strategy_data.get('tempo', {})
        if tempo:
            fast_pct = tempo.get('fast_execute_percentage', 0)
            slow_pct = tempo.get('slow_default_percentage', 0)
            
            if fast_pct > 60:
                insights.append({
                    'type': 'risk',
                    'title': 'Fast Paced',
                    'text': "They play extremely fast. Do not over-rotate early unless confirmed."
                })
            elif slow_pct > 60:
                 insights.append({
                    'type': 'opportunity',
                    'title': 'Slow Default',
                    'text': "They play very slow defaults. Aggressive flanking or information plays/pushes will punish them."
                })

        # 4. Default Setup Analysis
        defaults = strategy_data.get('default_setup', {})
        if defaults:
            freq = defaults.get('frequency', 0)
            if freq > 0.8:
                insights.append({
                    'type': 'opportunity',
                    'title': 'Predictable Defaults',
                    'text': f"They use the same default setup {int(freq*100)}% of the time. Pre-planned utility sets will be highly effective."
                })

        return insights
