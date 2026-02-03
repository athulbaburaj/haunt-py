"""
Valorant Scout - Scouting Report Generator
Flask application entry point with SSE progress updates and error handling
"""

import os
import re
import json
import time
import tempfile
import logging
from datetime import datetime
from typing import Generator, Optional
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, Response, stream_with_context
from flask_cors import CORS
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import backend modules
from backend.services import GRIDAPIClient, ValorantAPIClient
from backend.analysis import (
    StrategyAnalyzer,
    PlayerAnalyzer,
    CompAnalyzer,
    CompAnalyzer,
    CounterStrategyGenerator,
    VetoAnalyzer
)
from backend.report import ScoutingReportGenerator
from backend.utils import KNOWN_TEAMS, AGENTS, MAPS

app = Flask(
    __name__,
    template_folder='frontend/templates',
    static_folder='frontend/static'
)
CORS(app)  # Enable CORS for all routes

# Configuration
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
GRID_API_KEY = os.getenv('GRID_API_KEY')


# Custom error classes
class TeamNotFoundError(Exception):
    """Raised when team cannot be found in the API."""
    pass


class APIRateLimitError(Exception):
    """Raised when API rate limit is hit."""
    def __init__(self, retry_after: int = 60):
        self.retry_after = retry_after
        super().__init__(f"Rate limit exceeded. Retry after {retry_after} seconds.")


class NoMatchesError(Exception):
    """Raised when no recent matches are found."""
    pass


def log_data_structure(data: dict, team_name: str) -> None:
    """
    Log comprehensive information about the report data structure.
    Identifies which sections are empty or missing.
    """
    logger.info("=" * 80)
    logger.info(f"REPORT DATA STRUCTURE ANALYSIS FOR: {team_name}")
    logger.info("=" * 80)
    
    # Top-level keys
    logger.info(f"Top-level keys present: {list(data.keys())}")
    
    # Check each section
    for key, value in data.items():
        logger.info(f"\n--- Section: {key} ---")
        
        if value is None:
            logger.warning(f"  ⚠️  {key}: NULL/None")
            continue
        
        if isinstance(value, dict):
            if not value:
                logger.warning(f"  ⚠️  {key}: EMPTY DICT")
            else:
                logger.info(f"  ✓ {key}: Dict with {len(value)} keys")
                logger.info(f"    Keys: {list(value.keys())}")
                
                # Check nested structure
                for nested_key, nested_value in value.items():
                    if nested_value is None:
                        logger.warning(f"    ⚠️  {key}.{nested_key}: NULL/None")
                    elif isinstance(nested_value, dict):
                        if not nested_value:
                            logger.warning(f"    ⚠️  {key}.{nested_key}: EMPTY DICT")
                        else:
                            logger.info(f"    ✓ {key}.{nested_key}: Dict with {len(nested_value)} keys")
                    elif isinstance(nested_value, list):
                        if not nested_value:
                            logger.warning(f"    ⚠️  {key}.{nested_key}: EMPTY LIST")
                        else:
                            logger.info(f"    ✓ {key}.{nested_key}: List with {len(nested_value)} items")
                    elif isinstance(nested_value, (str, int, float, bool)):
                        logger.info(f"    ✓ {key}.{nested_key}: {type(nested_value).__name__} = {nested_value}")
                    else:
                        logger.info(f"    ✓ {key}.{nested_key}: {type(nested_value).__name__}")
        
        elif isinstance(value, list):
            if not value:
                logger.warning(f"  ⚠️  {key}: EMPTY LIST")
            else:
                logger.info(f"  ✓ {key}: List with {len(value)} items")
                if value and isinstance(value[0], dict):
                    logger.info(f"    First item keys: {list(value[0].keys())}")
        
        elif isinstance(value, (str, int, float, bool)):
            logger.info(f"  ✓ {key}: {type(value).__name__} = {value}")
        
        else:
            logger.info(f"  ✓ {key}: {type(value).__name__}")
    
    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("SUMMARY:")
    
    empty_sections = []
    populated_sections = []
    
    for key, value in data.items():
        if value is None:
            empty_sections.append(f"{key} (NULL)")
        elif isinstance(value, dict) and not value:
            empty_sections.append(f"{key} (EMPTY DICT)")
        elif isinstance(value, list) and not value:
            empty_sections.append(f"{key} (EMPTY LIST)")
        else:
            populated_sections.append(key)
    
    logger.info(f"✓ Populated sections ({len(populated_sections)}): {', '.join(populated_sections)}")
    if empty_sections:
        logger.warning(f"⚠️  Empty/Missing sections ({len(empty_sections)}): {', '.join(empty_sections)}")
    else:
        logger.info("✓ All sections have data!")
    
    logger.info("=" * 80)






def sse_event(event_type: str, data: dict) -> str:
    """Format a Server-Sent Event message."""
    return f"event: {event_type}\ndata: {json.dumps(data)}\n\n"


def generate_report_stream(team_name: str, num_matches: int, target_map: str = None) -> Generator[str, None, None]:
    """
    Generator function for SSE progress updates during report generation.
    Yields progress events and finally the complete report.
    """
    try:
        # Step 1: Initialize
        yield sse_event("progress", {
            "step": 1,
            "total_steps": 5,
            "message": "Initializing analysis...",
            "percent": 10
        })
        time.sleep(0.3)  # Small delay for UI feedback
        
        # Check API Key
        if not GRID_API_KEY or GRID_API_KEY == 'your_grid_api_key_here':
             yield sse_event("error", {
                "type": "config_error",
                "message": "GRID API Key is missing or invalid. Please configure .env file."
            })
             return

        # Use real API
        yield sse_event("progress", {
            "step": 2,
            "total_steps": 5,
            "message": f"Fetching matches for {team_name}...",
            "percent": 20
        })
        
        try:
            with GRIDAPIClient() as client:
                # Fetch team series
                series_list = client.get_team_series(team_name, limit=num_matches)
                
                if not series_list:
                    raise NoMatchesError(f"No matches found for team '{team_name}'")
                
                # Fetch detailed match data with progress
                matches = []
                for i, series in enumerate(series_list):
                    yield sse_event("progress", {
                        "step": 2,
                        "total_steps": 5,
                        "message": f"Fetching match {i+1}/{len(series_list)}...",
                        "percent": 20 + int((i / len(series_list)) * 20)
                    })
                    
                    details = client.get_series_details(series['series_id'])
                    matches.append(details)
                
                # Filter for specific map if requested
                if target_map:
                    yield sse_event("progress", {
                        "step": 2,
                        "total_steps": 5,
                        "message": f"Filtering for {target_map} games...",
                        "percent": 40
                    })
                    filtered_matches = []
                    for match in matches:
                        # Filter maps within the match
                        relevant_maps = [
                            m for m in match.get('maps', []) 
                            if m.get('map_name', '').lower() == target_map.lower()
                        ]
                        if relevant_maps:
                            # Create a copy of the match with only relevant maps
                            filtered_match = match.copy()
                            filtered_match['maps'] = relevant_maps
                            filtered_matches.append(filtered_match)
                    
                    matches = filtered_matches
                    if not matches:
                        raise NoMatchesError(f"No games found on {target_map} in the last {num_matches} matches")
                    
                    logger.info(f"Filtered to {len(matches)} matches containing {target_map}")

                # Step 3: Analyze strategies
                yield sse_event("progress", {
                    "step": 3,
                    "total_steps": 5,
                    "message": "Analyzing team strategies...",
                    "percent": 45
                })
                
                strategy_analyzer = StrategyAnalyzer(team_name)
                strategy_analyzer.load_matches(matches)
                
                first_blood_data = None
                
                # Fetch enhanced data from File Download API (events/kill data)
                if matches and len(matches) > 0:
                    try:
                        # Use the most recent match from the FILTERED list to ensure map relevance
                        latest_series_id = matches[0]['series_id']
                        logger.info(f"Fetching enhanced data for series: {latest_series_id}")
                        
                        events_zip = client.download_events(latest_series_id)
                        if events_zip:
                            events = client.parse_events_zip(events_zip)
                            if events:
                                # Get Team ID directly (safe method) to ensure correct attribution
                                target_team_id = client.get_team_id(team_name)
                                if target_team_id:
                                    logger.info(f"Using Team ID for attribution: {target_team_id}")

                                # Load enhanced round data (kills, first kills, sides)
                                enhanced_data = client.extract_round_data_from_events(events, team_name, target_team_id)
                                if enhanced_data.get('stats', {}).get('total_rounds', 0) > 0:
                                    strategy_analyzer.load_enhanced_data(enhanced_data)
                                    logger.info(f"Loaded enhanced data: {enhanced_data['stats']['total_rounds']} rounds")
                                
                                # Load economy data (eco/force/full buy)
                                economy_data = client.extract_economy_data(events, team_name)
                                if economy_data.get('our_rounds', 0) > 0:
                                    strategy_analyzer.load_economy_data(economy_data)
                                
                                # Load position data (for default setups)
                                position_data = client.extract_position_data(events, team_name)
                                if position_data.get('total_positions', 0) > 0:
                                    strategy_analyzer.load_position_data(position_data)
                                    
                                # Extract first blood data for player analysis
                                first_blood_data = client.extract_first_bloods_per_player(events, team_name, target_team_id)
                    except Exception as e:
                        logger.warning(f"Failed to fetch enhanced data: {e}")
                
                strategy_results = strategy_analyzer.analyze()
                
                # Analyze players
                yield sse_event("progress", {
                    "step": 3,
                    "total_steps": 5,
                    "message": "Analyzing player performance...",
                    "percent": 55
                })
                
                player_analyzer = PlayerAnalyzer(team_name)
                player_analyzer.load_matches(matches)
                
                # Load first blood data if available
                if first_blood_data and first_blood_data.get('total_first_bloods', 0) > 0:
                    player_analyzer.load_first_bloods(first_blood_data)
                    
                player_results = player_analyzer.analyze_all_players()
                
                # Analyze compositions
                yield sse_event("progress", {
                    "step": 3,
                    "total_steps": 5,
                    "message": "Analyzing compositions...",
                    "percent": 65
                })
                
                comp_analyzer = CompAnalyzer(team_name)
                comp_analyzer.load_matches(matches)
                comp_results = comp_analyzer.analyze()
                
                # Step 4: Generate counter-strategies
                yield sse_event("progress", {
                    "step": 4,
                    "total_steps": 5,
                    "message": "Generating counter-strategies...",
                    "percent": 75
                })
                
                counter_gen = CounterStrategyGenerator(team_name)
                counter_gen.load_analysis(strategy_results, player_results, comp_results)
                counter_results = counter_gen.generate()
                
                # True AI Analysis (Streaming)
                from backend.analysis.insight_generator import InsightGenerator
                insight_gen = InsightGenerator(team_name)
                ai_results = insight_gen.generate_comprehensive_analysis(strategy_results)
                
                analysis_data = {
                    'strategy': strategy_results,
                    'players': player_results,
                    'compositions': comp_results,
                    'counters': counter_results,
                    'ai_analysis': ai_results, # New Field
                    'insights': ai_results.get('tactical_insights', []) # Explicit field
                }
                
                # Backfill strategy summary for old components
                analysis_data['strategy']['executive_summary'] = ai_results.get('executive_summary', 'AI Unavailable')
                
                # Log data structure for debugging
                log_data_structure(analysis_data, team_name)
                
        except NoMatchesError as e:
            # Suggest similar teams
            suggestions = [t for t in KNOWN_TEAMS if team_name.lower() in t.lower()][:5]
            yield sse_event("error", {
                "type": "no_matches",
                "message": str(e),
                "suggestions": suggestions if suggestions else list(KNOWN_TEAMS)[:5]
            })
            return
            
        except APIRateLimitError as e:
            yield sse_event("error", {
                "type": "rate_limit",
                "message": "API rate limit exceeded",
                "retry_after": e.retry_after
            })
            return
            
        except Exception as e:
            logger.error(f"API error: {e}")
            yield sse_event("error", {
                "type": "api_error",
                "message": f"API Error: {str(e)}. Please check logs."
            })
            return
        
        # --- Valorant API Integration (Runs for both API and Demo data) ---
        yield sse_event("progress", {
            "step": 4,
            "total_steps": 5,
            "message": "Fetching agent metadata...",
            "percent": 85
        })
        
        try:
            val_client = ValorantAPIClient()
            agent_metadata = val_client.get_all_agents()
            
            if agent_metadata:
                analysis_data['agent_metadata'] = agent_metadata
                
                # Enrich Player Analysis
                if 'players' in analysis_data:
                    for player in analysis_data['players']:
                        # Enrich overall agent pool
                        for agent_usage in player.get('agent_pool', []):
                            a_name = agent_usage.get('agent')
                            if a_name and a_name in agent_metadata:
                                agent_usage['metadata'] = {
                                    'displayIcon': agent_metadata[a_name].get('displayIcon'),
                                    'roleIcon': agent_metadata[a_name].get('role', {}).get('displayIcon')
                                }
                
                # Enrich Compositions
                if 'compositions' in analysis_data and 'most_played' in analysis_data['compositions']:
                     for comp in analysis_data['compositions'].get('most_played', []):
                         # Add metadata for each agent in the composition
                         comp['agent_details'] = []
                         for agent_name in comp.get('comp', []):
                             # Handle case-insensitive match if needed, but keeping simple for now
                             key = agent_name
                             if key not in agent_metadata:
                                 # Try simple normalization or case-insensitive search if needed
                                 # For demo data, names should match.
                                 pass
                                 
                             if key in agent_metadata:
                                 comp['agent_details'].append({
                                     'name': agent_name,
                                     'displayIcon': agent_metadata[key].get('displayIcon')
                                 })
                             else:
                                 comp['agent_details'].append({'name': agent_name})
        except Exception as e:
            logger.warning(f"Failed to enrich with Valorant API data: {e}")

        # Step 5: Generate report
        yield sse_event("progress", {
            "step": 5,
            "total_steps": 5,
            "message": "Building report...",
            "percent": 90
        })
        
        report_gen = ScoutingReportGenerator(team_name)
        report_gen.load_data(
            strategy_analysis=analysis_data['strategy'],
            player_analyses=analysis_data['players'],
            comp_analysis=analysis_data['compositions'],
            counter_strategies=analysis_data['counters']
        )
        
        html_content = report_gen.generate_html_report()
        
        # Extract body content for HTMX
        body_match = re.search(r'<body[^>]*>(.*)</body>', html_content, re.DOTALL)
        report_html = body_match.group(1) if body_match else html_content
        
        # Complete!
        yield sse_event("progress", {
            "step": 5,
            "total_steps": 5,
            "message": "Complete!",
            "percent": 100
        })
        
        yield sse_event("complete", {
            "html": report_html,
            "raw_data": analysis_data
        })
        
    except Exception as e:
        logger.exception(f"Error generating report: {e}")
        yield sse_event("error", {
            "type": "unknown",
            "message": f"An unexpected error occurred: {str(e)}"
        })


# Routes

@app.route('/')
def index():
    """Render the main page with the scouting form."""
    return render_template('index.html')


@app.route('/report')
def report_page():
    """Render the report page with loading state."""
    team_name = request.args.get('team', 'Unknown Team')
    num_matches = request.args.get('matches', 10, type=int)
    return render_template('report.html', team_name=team_name, num_matches=num_matches)


@app.route('/api/scout', methods=['POST'])
def scout_team():
    """
    API endpoint to initiate scouting and redirect to report page.
    Expects JSON with 'team_name' and 'num_matches'.
    """
    data = request.get_json()
    team_name = data.get('team_name', '')
    num_matches = data.get('num_matches', 10)
    
    return jsonify({
        'status': 'success',
        'redirect': f'/report?team={team_name}&matches={num_matches}'
    })

@app.route('/api/generate-report-stream')
def generate_report_stream_endpoint():
    """
    SSE endpoint for real-time progress updates during report generation.
    """
    team_name = request.args.get('team', 'Unknown Team')
    num_matches = request.args.get('matches', 10, type=int)
    map_name = request.args.get('map')
    
    return Response(
        stream_with_context(generate_report_stream(team_name, num_matches, map_name)),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no'
        }
    )


@app.route('/api/veto-simulation', methods=['POST'])
def veto_simulation():
    """
    API endpoint to simulate veto phase and predict outcomes.
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid JSON body'}), 400
        
    team_name = data.get('team_name', '')
    opponent_ban = data.get('opponent_ban')
    our_ban = data.get('our_ban')
    match_format = data.get('match_format', 'bo3')
    num_matches = data.get('num_matches', 10)
    
    # Check if GRID API key is available
    if not GRID_API_KEY or GRID_API_KEY == 'your_grid_api_key_here':
        return jsonify({'error': "GRID API Key is missing or invalid."}), 500

    try:
        with GRIDAPIClient() as client:
            series_list = client.get_team_series(team_name, limit=num_matches)
            if not series_list:
                return jsonify({'error': f"No matches found for team '{team_name}'"}), 404
                
            matches = []
            for series in series_list:
                details = client.get_series_details(series['series_id'])
                matches.append(details)
                
            veto_analyzer = VetoAnalyzer(team_name)
            veto_analyzer.load_matches(matches)
            simulation_results = veto_analyzer.simulate_veto(opponent_ban, our_ban, match_format)
            
            # Add AI Prediction to Veto Page
            from backend.analysis.insight_generator import InsightGenerator
            # Use basic matches stats for now as proxy for strategy data
            # Ideally we'd run full strategy analysis here, but for speed we'll just parse basic stats
            # Or simpler: Just run basic strategy analysis to feed the AI
            strategy_analyzer = StrategyAnalyzer(team_name)
            strategy_analyzer.load_matches(matches)
            stats = strategy_analyzer.analyze()
            
            insight_gen = InsightGenerator(team_name)
            ai_results = insight_gen.generate_comprehensive_analysis(stats)

            return jsonify({
                'status': 'success',
                'simulation': simulation_results,
                'ai_analysis': ai_results,
                'executive_summary': ai_results.get('executive_summary')
            })
    except Exception as e:
        logger.error(f"Veto Simulation Error: {e}")
        # Message to user
        if "rate limit" in str(e).lower() or "ENHANCE_YOUR_CALM" in str(e):
             return jsonify({'error': "System Overload (Rate Limit). waiting for cool-down..."}), 429
        return jsonify({'error': f"Veto simulation failed: {str(e)}"}), 500


@app.route('/api/generate-report')
def generate_report():
    """
    Generate and return HTML report content (non-streaming).
    Called via HTMX from the report page.
    """
    team_name = request.args.get('team', 'Unknown Team')
    num_matches = request.args.get('matches', 10, type=int)
    map_name = request.args.get('map')
    
    # Check if GRID API key is available
    if not GRID_API_KEY or GRID_API_KEY == 'your_grid_api_key_here':
         return jsonify({'error': "GRID API Key is missing or invalid."}), 500

    try:
        # Use real API
        with GRIDAPIClient() as client:
            # Fetch team series
            series_list = client.get_team_series(team_name, limit=num_matches)
            
            if not series_list:
                return jsonify({
                    'error': 'team_not_found',
                    'message': f'No matches found for team "{team_name}"',
                    'suggestions': list(KNOWN_TEAMS)[:10]
                }), 404
            
            # Fetch detailed match data
            matches = []
            for series in series_list:
                details = client.get_series_details(series['series_id'])
                matches.append(details)
            
            # Filter for specific map if requested
            if map_name:
                filtered_matches = []
                for match in matches:
                    # Filter maps within the match
                    relevant_maps = [
                        m for m in match.get('maps', []) 
                        if m.get('map_name', '').lower() == map_name.lower()
                    ]
                    if relevant_maps:
                        # Create a copy of the match with only relevant maps
                        filtered_match = match.copy()
                        filtered_match['maps'] = relevant_maps
                        filtered_matches.append(filtered_match)
                
                matches = filtered_matches
                if not matches:
                     return jsonify({'error': 'no_matches_map', 'message': f"No games found on {map_name}"}), 404
            
            # Run analysis
            strategy_analyzer = StrategyAnalyzer(team_name)
            strategy_analyzer.load_matches(matches)
            strategy_results = strategy_analyzer.analyze()
            
            player_analyzer = PlayerAnalyzer(team_name)
            player_analyzer.load_matches(matches)
            player_results = player_analyzer.analyze_all_players()
            
            comp_analyzer = CompAnalyzer(team_name)
            comp_analyzer.load_matches(matches)
            comp_results = comp_analyzer.analyze()
            
            counter_gen = CounterStrategyGenerator(team_name)
            counter_gen.load_analysis(strategy_results, player_results, comp_results)
            counter_results = counter_gen.generate()
            
            # Load analysis using StrategyAnalyzer
            analysis_data = {
                'strategy': strategy_results,
                'players': player_results,
                'compositions': comp_results,
                'counters': counter_results,
            }
            
            # True AI Analysis
            from backend.analysis.insight_generator import InsightGenerator
            insight_gen = InsightGenerator(team_name)
            ai_results = insight_gen.generate_comprehensive_analysis(strategy_results) # Use strategy_results as input
            analysis_data['ai_analysis'] = ai_results
            
            # Backward compatibility for existing UI
            analysis_data['strategy']['executive_summary'] = ai_results.get('executive_summary', 'AI Unavailable')
            analysis_data['insights'] = ai_results.get('tactical_insights', [])

            
            # Log data structure for debugging
            log_data_structure(analysis_data, team_name)
            
    except Exception as e:
        app.logger.error(f"API error: {e}")
        return jsonify({'error': f"Report generation failed: {str(e)}"}), 500
    
    # Generate HTML report
    report_gen = ScoutingReportGenerator(team_name)
    report_gen.load_data(
        strategy_analysis=analysis_data['strategy'],
        player_analyses=analysis_data['players'],
        comp_analysis=analysis_data['compositions'],
        counter_strategies=analysis_data['counters']
    )
    
    html_content = report_gen.generate_html_report()
    
    # Return just the body content for HTMX
    body_match = re.search(r'<body[^>]*>(.*)</body>', html_content, re.DOTALL)
    if body_match:
        return body_match.group(1)
    
    return html_content


@app.route('/api/generate-report', methods=['POST'])
def generate_report_post():
    """
    POST endpoint for generating report with JSON response.
    Returns both HTML and raw data.
    """
    data = request.get_json() or {}
    team_name = data.get('team_name', 'Unknown Team')
    num_matches = data.get('num_matches', 10)
    
    # Validate team name
    if not team_name or len(team_name) < 2:
        return jsonify({
            'status': 'error',
            'error_type': 'validation',
            'message': 'Team name must be at least 2 characters'
        }), 400
    
    # Generate analysis data
    if GRID_API_KEY and GRID_API_KEY != 'your_grid_api_key_here':
        try:
            with GRIDAPIClient() as client:
                series_list = client.get_team_series(team_name, limit=num_matches)
                
                if not series_list:
                    # Team not found
                    suggestions = [t for t in KNOWN_TEAMS if team_name.lower() in t.lower()]
                    return jsonify({
                        'status': 'error',
                        'error_type': 'team_not_found',
                        'message': f'No matches found for team "{team_name}"',
                        'suggestions': suggestions[:5] if suggestions else list(KNOWN_TEAMS)[:10]
                    }), 404
                
                matches = []
                enhanced_data_payload = None
                
                for i, series in enumerate(series_list):
                    details = client.get_series_details(series['series_id'])
                    matches.append(details)
                
                # Fetch Agent Metadata EARLY to use for inference
                valorant_client = ValorantAPIClient()
                agent_metadata = valorant_client.get_all_agents()



                if map_name:
                    # STRICT FILTERING: Remove non-matching maps from the series object
                    filtered_matches = []
                    for m in matches:
                        # Deep copy to avoid mutating cache if we used one (though matches is fresh here)
                        import copy
                        m_copy = copy.deepcopy(m)
                        m_copy['maps'] = [map_d for map_d in m_copy.get('maps', []) if map_d['map_name'].lower() == map_name.lower()]
                        if m_copy['maps']:
                            filtered_matches.append(m_copy)
                    matches = filtered_matches
                else:
                    # Filter matches that have ANY relevant data (though keys usually imply all)
                    pass
                
                # Fetch enhanced data for the most recent RELEVANT match
                if matches:
                    try:
                        latest_series_id = matches[0]['series_id']
                        logger.info(f"Fetching enhanced data for series: {latest_series_id}")
                        details = client.get_enhanced_series_data(latest_series_id, team_name)
                        if details and details.get('has_enhanced_data'):
                            enhanced_data_payload = details['enhanced_data']
                    except Exception as e:
                        logger.error(f"Failed to get enhanced data: {e}")

                # Infer correct agents from events (Fix for GRID Metadata Mismatch)
                if enhanced_data_payload:
                    try:
                        # Build ability -> agent map
                        ability_to_agent = {}
                        for name, data in agent_metadata.items():
                            for ab in data.get('abilities', []):
                                if ab.get('displayName'):
                                    # Normalized: "High Gear" -> "high-gear"
                                    norm = ab['displayName'].lower().replace(' ', '-')
                                    ability_to_agent[norm] = name
                        
                        inferred_agents = client.infer_agents_from_events(enhanced_data_payload, ability_to_agent)
                        
                        logger.info(f"Inferred agents from events: {len(inferred_agents)} games found")
                        
                        # Patch matches with inferred data
                        patched_count = 0
                        for match in matches:
                            for map_data in match.get('maps', []):
                                gid = map_data.get('id')
                                if gid and gid in inferred_agents:
                                    game_agents = inferred_agents[gid]
                                    
                                    # Update player_agents map
                                    for p_name, p_agent in game_agents.items():
                                        if map_data['player_agents'].get(p_name) != p_agent:
                                            logger.info(f"Correcting agent for {p_name}: {map_data['player_agents'].get(p_name)} -> {p_agent}")
                                            map_data['player_agents'][p_name] = p_agent
                                            
                                    # Update detailed team info lists
                                    for team_inf in map_data.get('teams', []):
                                        for player_inf in team_inf.get('players', []):
                                            if player_inf['name'] in game_agents:
                                                player_inf['agent'] = game_agents[player_inf['name']]
                                                
                                    patched_count += 1
                        
                        logger.info(f"Patched agent data for {patched_count} maps")
                                    
                    except Exception as e:
                        logger.error(f"Error inferring agents: {e}")

                # Run all analyzers
                strategy_analyzer = StrategyAnalyzer(team_name)
                strategy_analyzer.load_matches(matches)
                
                if enhanced_data_payload:
                    strategy_analyzer.load_enhanced_data(enhanced_data_payload)
                    
                strategy_results = strategy_analyzer.analyze()
                
                player_analyzer = PlayerAnalyzer(team_name)
                player_analyzer.load_matches(matches)
                player_results = player_analyzer.analyze_all_players()
                
                comp_analyzer = CompAnalyzer(team_name)
                comp_analyzer.load_matches(matches)
                comp_results = comp_analyzer.analyze()
                
                counter_gen = CounterStrategyGenerator(team_name)
                counter_gen.load_analysis(strategy_results, player_results, comp_results)
                counter_results = counter_gen.generate()
                
                # Generate Intelligent Insights
                
                # Generate Intelligent Insights
                from backend.analysis.insight_generator import InsightGenerator
                insight_gen = InsightGenerator(team_name)
                insights = insight_gen.generate_insights(strategy_results)
                strategy_results['insights'] = insights
                
                # Generate Executive Summary (LLM)
                try:
                    summary = insight_gen.generate_executive_summary(strategy_results)
                    strategy_results['executive_summary'] = summary
                except Exception as e:
                    logger.warning(f"Failed to generate executive summary: {e}")
                    strategy_results['executive_summary'] = "Analysis unavailable."

                analysis_data = {
                    'strategy': strategy_results,
                    'players': player_results,
                    'compositions': comp_results,
                    'counters': counter_results,
                    'agent_metadata': agent_metadata
                }
                
                # Log data structure for debugging
                log_data_structure(analysis_data, team_name)
                
        except Exception as e:
            if 'rate limit' in str(e).lower() or '429' in str(e):
                return jsonify({
                    'status': 'error',
                    'error_type': 'rate_limit',
                    'message': 'API rate limit exceeded. Please try again later.',
                    'retry_after': 60
                }), 429
            
            logger.error(f"API error: {e}")
            analysis_data = generate_demo_data(team_name, num_matches)
            log_data_structure(analysis_data, team_name)
    else:
        analysis_data = generate_demo_data(team_name, num_matches)
        log_data_structure(analysis_data, team_name)
    
    # Generate report
    report_gen = ScoutingReportGenerator(team_name)
    report_gen.load_data(
        strategy_analysis=analysis_data['strategy'],
        player_analyses=analysis_data['players'],
        comp_analysis=analysis_data['compositions'],
        counter_strategies=analysis_data['counters']
    )
    
    html_content = report_gen.generate_html_report()
    
    # Extract body content
    body_match = re.search(r'<body[^>]*>(.*)</body>', html_content, re.DOTALL)
    report_html = body_match.group(1) if body_match else html_content
    
    return jsonify({
        'status': 'success',
        'team_name': team_name,
        'num_matches': num_matches,
        'generated_at': datetime.now().isoformat(),
        'report_html': report_html,
        'raw_data': analysis_data
    })


@app.route('/api/export-pdf', methods=['GET', 'POST'])
def export_pdf():
    """Generate and download PDF report."""
    if request.method == 'POST':
        data = request.get_json() or {}
        team_name = data.get('team_name', 'Unknown Team')
        analysis_data = data.get('analysis_data')
    else:
        team_name = request.args.get('team', 'Unknown Team')
        analysis_data = None
    
    # If no analysis data provided, return error
    if not analysis_data:
        return jsonify({'error': "No analysis data provided for export"}), 400
    
    # Generate PDF
    report_gen = ScoutingReportGenerator(team_name)
    report_gen.load_data(
        strategy_analysis=analysis_data.get('strategy', {}),
        player_analyses=analysis_data.get('players', []),
        comp_analysis=analysis_data.get('compositions', {}),
        counter_strategies=analysis_data.get('counters', {})
    )
    
    # Create temporary file
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
        pdf_path = tmp.name
    
    try:
        report_gen.generate_pdf_report(pdf_path)
        
        # Send file
        return send_file(
            pdf_path,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'scouting_report_{team_name.replace(" ", "_")}.pdf'
        )
    finally:
        # Clean up temp file after sending
        if os.path.exists(pdf_path):
            try:
                os.unlink(pdf_path)
            except:
                pass


@app.route('/api/teams/search')
def search_teams():
    """Search for team names (autocomplete endpoint)."""
    query = request.args.get('q', '').lower()
    
    if len(query) < 2:
        return jsonify({'teams': []})
    
    matches = [t for t in KNOWN_TEAMS if query in t.lower()]
    return jsonify({
        'teams': sorted(matches)[:10]
    })


@app.route('/api/constants')
def get_constants():
    """Return Valorant constants for frontend use."""
    return jsonify({
        'agents': AGENTS,
        'maps': list(MAPS.keys())
    })


@app.route('/health')
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'api_configured': bool(GRID_API_KEY and GRID_API_KEY != 'your_grid_api_key_here'),
        'timestamp': datetime.now().isoformat()
    })


# Error handlers

@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors."""
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Not found', 'message': str(e)}), 404
    return render_template('index.html'), 404


@app.errorhandler(500)
def server_error(e):
    """Handle 500 errors."""
    logger.error(f"Server error: {e}")
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Server error', 'message': 'An unexpected error occurred'}), 500
    return render_template('index.html'), 500


@app.route('/api/veto-data')
def get_veto_data():
    """
    Get Veto Analysis data for a team.
    """
    team_name = request.args.get('team')
    num_matches = int(request.args.get('matches', 20))
    
    if not team_name:
        return jsonify({'error': 'Team name is required'}), 400
        
    # Check if GRID API key is available
    if not GRID_API_KEY or GRID_API_KEY == 'your_grid_api_key_here':
         return jsonify({'error': "GRID API Key is missing or invalid."}), 500
        
    # Real API Fetch
    try:
        client = GRIDAPIClient(GRID_API_KEY)
        
        # Resolve Team ID
        team_id = client.get_team_id(team_name)
        if not team_id:
             return jsonify({'error': f"Team {team_name} not found"}), 404
            
        logger.info(f"Fetching matches for {team_name} (ID: {team_id})")
        # Fetch series first
        series_list = client.get_team_series(team_name, limit=num_matches)
        
        matches = []
        if series_list:
            for series in series_list:
                details = client.get_series_details(series['series_id'])
                if details:
                    matches.append(details)
        
        if not matches:
             return jsonify({'error': f"No matches found for team '{team_name}'"}), 404
            
        # Analyze Veto
        veto_analyzer = VetoAnalyzer(team_name)
        veto_analyzer.load_matches(matches)
        result = veto_analyzer.analyze()
        
        # --- AI Analysis Integration ---
        try:
            # We need standard strategy analysis to feed the AI
            strategy_analyzer = StrategyAnalyzer(team_name)
            strategy_analyzer.load_matches(matches)
            strategy_results = strategy_analyzer.analyze()
            
            from backend.analysis.insight_generator import InsightGenerator
            insight_gen = InsightGenerator(team_name)
            # Use the new comprehensive analysis
            ai_results = insight_gen.generate_comprehensive_analysis(strategy_results)
            
            result['ai_analysis'] = ai_results
            result['executive_summary'] = ai_results.get('executive_summary', "Analysis unavailable")
            
        except Exception as ai_error:
            logger.warning(f"AI Analysis failed for Veto Data: {ai_error}")
            result['executive_summary'] = "AI Intelligence Offline."
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error generating veto data: {str(e)}")
        if "rate limit" in str(e).lower() or "ENHANCE_YOUR_CALM" in str(e):
             return jsonify({'error': "System Overload (Rate Limit). Please wait 60s."}), 429
        return jsonify({'error': f"Veto data generation failed: {str(e)}"}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

