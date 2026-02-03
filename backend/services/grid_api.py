"""
GRID API Client for Valorant Series Data

Handles all interactions with the GRID Esports API:
- GraphQL queries for Central Data (series lookup by team)
- REST endpoints for Series State (detailed match data)
"""

import os
import time
import logging
import hashlib
from typing import Optional, Any, List, Dict
from dataclasses import dataclass
from collections import defaultdict

import requests
from requests.exceptions import RequestException

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Valorant Title ID in GRID API
VALORANT_TITLE_ID = "6"


@dataclass
class CacheEntry:
    """Cache entry with expiration."""
    data: Any
    expires_at: float


class GRIDAPIClient:
    """
    Client for GRID Esports API.
    
    Uses GraphQL for Central Data queries and REST for Series State data.
    Implements retry logic with exponential backoff and in-memory caching.
    """
    
    # API Endpoints
    CENTRAL_DATA_URL = "https://api-op.grid.gg/central-data/graphql"
    SERIES_STATE_URL = "https://api-op.grid.gg/live-data-feed/series-state/graphql"
    FILE_DOWNLOAD_URL = "https://api.grid.gg/file-download"
    
    # Retry configuration
    MAX_RETRIES = 3
    INITIAL_BACKOFF = 1.0  # seconds
    BACKOFF_MULTIPLIER = 2.0
    
    # Cache configuration
    DEFAULT_CACHE_TTL = 300  # 5 minutes
    
    # Agent name normalization (lowercase -> proper case)
    AGENT_NAMES = {
        'jett': 'Jett', 'raze': 'Raze', 'reyna': 'Reyna', 'phoenix': 'Phoenix',
        'yoru': 'Yoru', 'neon': 'Neon', 'iso': 'Iso', 'waylay': 'Waylay',
        'sova': 'Sova', 'breach': 'Breach', 'skye': 'Skye', 'fade': 'Fade',
        'gekko': 'Gekko', 'kay/o': 'KAY/O', 'kayo': 'KAY/O',
        'brimstone': 'Brimstone', 'omen': 'Omen', 'viper': 'Viper',
        'astra': 'Astra', 'harbor': 'Harbor', 'clove': 'Clove',
        'cypher': 'Cypher', 'killjoy': 'Killjoy', 'sage': 'Sage',
        'chamber': 'Chamber', 'deadlock': 'Deadlock', 'vyse': 'Vyse',
    }
    
    # Map name normalization (lowercase -> proper case)
    MAP_NAMES = {
        'bind': 'Bind', 'haven': 'Haven', 'split': 'Split', 'ascent': 'Ascent',
        'icebox': 'Icebox', 'breeze': 'Breeze', 'fracture': 'Fracture',
        'pearl': 'Pearl', 'lotus': 'Lotus', 'sunset': 'Sunset', 'abyss': 'Abyss',
    }

    # Common team name abbreviations/aliases
    TEAM_MAPPINGS = {
        'eg': 'Evil Geniuses',
        'sen': 'Sentinels',
        'fnc': 'Fnatic',
        'prx': 'Paper Rex',
        'drx': 'DRX',
        'loud': 'LOUD',
        'nrg': 'NRG',
        'nav': 'Natus Vincere',
        'navi': 'Natus Vincere',
        'liq': 'Team Liquid',
        'tl': 'Team Liquid',
        'c9': 'Cloud9',
        '100t': '100 Thieves',
        'koi': 'KOI',
        'g2': 'G2 Esports',
        'vitality': 'Team Vitality',
        'vit': 'Team Vitality',
        'th': 'Team Heretics',
        'kc': 'Karmine Corp',
        'dfm': 'DetonatioN FocusMe',
        'zeta': 'ZETA DIVISION',
        't1': 'T1',
        'gen': 'Gen.G',
        'geng': 'Gen.G',
        'rrq': 'Rex Regum Qeon',
        'ts': 'Team Secret',
        'blg': 'Bilibili Gaming',
        'edg': 'EDward Gaming',
        'fpx': 'FunPlus Phoenix',
        'lev': 'Leviatán',
        'kru': 'KRÜ Esports',
        'mibr': 'MIBR',
        'fur': 'FURIA',
    }
    
    def __init__(self, api_key: Optional[str] = None, cache_ttl: int = DEFAULT_CACHE_TTL):
        """
        Initialize the GRID API client.
        
        Args:
            api_key: GRID API key. If not provided, reads from GRID_API_KEY env var.
            cache_ttl: Cache time-to-live in seconds.
        """
        self.api_key = api_key or os.getenv('GRID_API_KEY')
        if not self.api_key:
            logger.warning("No GRID API key provided. API calls will fail.")
        
        self.cache_ttl = cache_ttl
        self._cache: Dict[str, CacheEntry] = {}
        
        # Session for connection pooling
        self._session = requests.Session()
        self._session.headers.update({
            'Content-Type': 'application/json',
            'x-api-key': self.api_key or '',
        })
    
    def _normalize_agent(self, name: str) -> str:
        """Normalize agent name to proper capitalization."""
        if not name:
            return 'Unknown'
        return self.AGENT_NAMES.get(name.lower(), name.title())
    
    def _normalize_map(self, name: str) -> str:
        """Normalize map name to proper capitalization."""
        if not name:
            return 'Unknown'
        return self.MAP_NAMES.get(name.lower(), name.title())
    
    def _get_cache_key(self, prefix: str, *args, **kwargs) -> str:
        """Generate a cache key from function arguments."""
        key_data = f"{prefix}:{args}:{sorted(kwargs.items())}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def _get_from_cache(self, cache_key: str) -> Optional[Any]:
        """Retrieve data from cache if not expired."""
        if cache_key in self._cache:
            entry = self._cache[cache_key]
            if time.time() < entry.expires_at:
                logger.debug(f"Cache hit for key: {cache_key[:8]}...")
                return entry.data
            else:
                del self._cache[cache_key]
                logger.debug(f"Cache expired for key: {cache_key[:8]}...")
        return None
    
    def _set_cache(self, cache_key: str, data: Any) -> None:
        """Store data in cache with TTL."""
        self._cache[cache_key] = CacheEntry(
            data=data,
            expires_at=time.time() + self.cache_ttl
        )
        logger.debug(f"Cached data for key: {cache_key[:8]}...")
    
    def _request_with_retry(self, method: str, url: str, **kwargs) -> dict:
        """Make an HTTP request with exponential backoff retry logic."""
        last_exception = None
        backoff = self.INITIAL_BACKOFF
        
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                logger.debug(f"Request attempt {attempt}/{self.MAX_RETRIES}: {method} {url}")
                response = self._session.request(method, url, **kwargs)
                response.raise_for_status()
                data = response.json()
                logger.debug(f"Request successful: {method} {url}")
                return data
                
            except RequestException as e:
                last_exception = e
                logger.warning(f"Request failed (attempt {attempt}/{self.MAX_RETRIES}): {e}")
                
                if attempt < self.MAX_RETRIES:
                    logger.info(f"Retrying in {backoff:.1f}s...")
                    time.sleep(backoff)
                    backoff *= self.BACKOFF_MULTIPLIER
        
        logger.error(f"All {self.MAX_RETRIES} attempts failed for {url}")
        raise last_exception
    
    def _graphql_query(self, url: str, query: str, variables: dict = None) -> dict:
        """Execute a GraphQL query."""
        payload = {
            'query': query,
            'variables': variables or {}
        }
        
        response = self._request_with_retry('POST', url, json=payload)
        
        if 'errors' in response:
            errors = response['errors']
            logger.error(f"GraphQL errors: {errors}")
            raise ValueError(f"GraphQL query failed: {errors}")
        
        return response.get('data', {})

    def get_team_id(self, team_name: str) -> Optional[str]:
        """
        Get the GRID team ID for a team name.
        
        Args:
            team_name: Name of the team to search for
            
        Returns:
            Team ID if found, None otherwise
        """
        cache_key = self._get_cache_key('team_id', team_name)
        cached = self._get_from_cache(cache_key)
        if cached is not None:
            return cached

        # Check abbreviations
        search_name = self.TEAM_MAPPINGS.get(team_name.lower(), team_name)
        logger.info(f"Looking up team ID for: {team_name} (Search: {search_name})")
        
        query = """
        query SearchTeam($name: String!, $titleId: ID!) {
            teams(filter: { titleId: $titleId, name: { contains: $name } }, first: 5) {
                edges {
                    node {
                        id
                        name
                    }
                }
            }
        }
        """
        
        variables = {
            'name': search_name,
            'titleId': VALORANT_TITLE_ID
        }
        
        try:
            data = self._graphql_query(self.CENTRAL_DATA_URL, query, variables)
            edges = data.get('teams', {}).get('edges', [])
            
            # Find exact match or best match
            for edge in edges:
                team = edge.get('node', {})
                if team.get('name', '').lower() == team_name.lower():
                    team_id = team['id']
                    self._set_cache(cache_key, team_id)
                    logger.info(f"Found team: {team['name']} (ID: {team_id})")
                    return team_id
            
            # Return first match if no exact match
            if edges:
                team = edges[0].get('node', {})
                team_id = team['id']
                self._set_cache(cache_key, team_id)
                logger.info(f"Found team (partial match): {team['name']} (ID: {team_id})")
                return team_id
            
            logger.warning(f"No team found matching: {team_name}")
            return None
            
        except Exception as e:
            logger.error(f"Failed to get team ID: {e}")
            raise

    def get_team_series(self, team_name: str, limit: int = 10) -> List[Dict]:
        """
        Get series IDs for a team by name.
        
        Args:
            team_name: Name of the team to search for
            limit: Maximum number of series to return (default: 10)
            
        Returns:
            List of series information dicts with keys:
            - series_id: Unique series identifier
            - start_time: Series start timestamp
            - tournament: Tournament name
        """
        cache_key = self._get_cache_key('team_series', team_name, limit=limit)
        cached = self._get_from_cache(cache_key)
        if cached is not None:
            return cached
        
        # First get the team ID
        team_id = self.get_team_id(team_name)
        if not team_id:
            logger.warning(f"Could not find team: {team_name}")
            return []
        
        logger.info(f"Fetching series for team: {team_name} (ID: {team_id}, limit: {limit})")
        
        query = """
        query GetTeamSeries($teamId: ID!, $titleId: ID!, $limit: Int!) {
            allSeries(
                filter: { teamId: $teamId, titleId: $titleId },
                first: $limit,
                orderBy: StartTimeScheduled,
                orderDirection: DESC
            ) {
                totalCount
                edges {
                    node {
                        id
                        startTimeScheduled
                        tournament {
                            name
                        }
                    }
                }
            }
        }
        """
        
        variables = {
            'teamId': team_id,
            'titleId': VALORANT_TITLE_ID,
            'limit': limit
        }
        
        try:
            data = self._graphql_query(self.CENTRAL_DATA_URL, query, variables)
            edges = data.get('allSeries', {}).get('edges', [])
            
            series_list = []
            for edge in edges:
                node = edge.get('node', {})
                series_info = {
                    'series_id': node.get('id'),
                    'start_time': node.get('startTimeScheduled'),
                    'tournament': node.get('tournament', {}).get('name', 'Unknown')
                }
                series_list.append(series_info)
            
            logger.info(f"Found {len(series_list)} series for team: {team_name}")
            self._set_cache(cache_key, series_list)
            return series_list
            
        except Exception as e:
            logger.error(f"Failed to fetch team series: {e}")
            raise

    def get_series_details(self, series_id: str) -> Dict:
        """
        Get detailed match data for a series.
        
        Uses the Series State API to fetch comprehensive match data including
        player stats, round events, and team compositions.
        
        Args:
            series_id: Unique series identifier
            
        Returns:
            Dict with series details including players and stats
        """
        cache_key = self._get_cache_key('series_details', series_id)
        cached = self._get_from_cache(cache_key)
        if cached is not None:
            return cached
        
        logger.info(f"Fetching series details for: {series_id}")
        
        query = """
        query GetSeriesState($id: ID!) {
            seriesState(id: $id) {
                id
                started
                finished
                teams {
                    name
                    score
                    players {
                        name
                        kills
                        deaths
                        killAssistsReceived
                    }
                }
                games {
                    sequenceNumber
                    map { name }
                    segments {
                        id
                        type
                        sequenceNumber
                        teams {
                            name
                            side
                            won
                        }
                    }
                    teams {
                        name
                        score
                        won
                        players {
                            name
                            character { id name }
                            kills
                            deaths
                            killAssistsReceived
                        }
                    }
                }
            }
        }
        """
        
        variables = {'id': series_id}
        
        try:
            data = self._graphql_query(self.SERIES_STATE_URL, query, variables)
            series_state = data.get('seriesState', {})
            
            if not series_state:
                logger.warning(f"No series state found for: {series_id}")
                return {}
            
            result = self._transform_series_data(series_state)
            self._set_cache(cache_key, result)
            logger.info(f"Fetched details for series: {series_id}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to fetch series details: {e}")
            raise

    def _transform_series_data(self, series_state: dict) -> dict:
        """Transform raw series state data into our expected format."""
        logger.info("=" * 80)
        logger.info("API DATA TRANSFORMATION - SERIES STATE")
        logger.info("=" * 80)
        
        teams_data = series_state.get('teams', [])
        games_data = series_state.get('games', [])
        
        logger.info(f"Raw API data: {len(teams_data)} teams, {len(games_data)} games")
        
        # Extract team names
        team_names = [t.get('name', 'Unknown') for t in teams_data]
        logger.info(f"Team names extracted: {team_names}")
        
        # Build team compositions with player info from series level
        teams = []
        for team in teams_data:
            team_info = {
                'name': team.get('name', 'Unknown'),
                'score': team.get('score', 0),
                'players': []
            }
            
            for player in team.get('players', []):
                player_info = {
                    'name': player.get('name', 'Unknown'),
                    'kills': player.get('kills', 0),
                    'deaths': player.get('deaths', 0),
                    'assists': player.get('killAssistsReceived', 0)
                }
                team_info['players'].append(player_info)
            
            teams.append(team_info)
        
        # Track round statistics across all games
        total_rounds = 0
        round_stats = {
            'pistol_rounds': {'played': 0, 'won': 0},
            'attack_rounds': {'played': 0, 'won': 0},
            'defense_rounds': {'played': 0, 'won': 0}
        }
        
        # Build map data with game-level player stats including agents
        maps = []
        for game in games_data:
            # Normalize map name
            raw_map_name = game.get('map', {}).get('name', 'Unknown') if game.get('map') else 'Unknown'
            
            map_data = {
                'id': game.get('id'),
                'map_name': self._normalize_map(raw_map_name),
                'game_number': game.get('sequenceNumber', 0),
                'teams': [],
                'player_agents': {},  # Map player name to agent for this game
                'rounds': []  # Round-by-round data
            }
            
            # Process segments (rounds)
            segments = game.get('segments', [])
            for segment in segments:
                if segment.get('type') != 'round':
                    continue
                
                round_num = segment.get('sequenceNumber', 0)
                total_rounds += 1
                
                round_data = {
                    'round_number': round_num,
                    'teams': []
                }
                
                # Check if this is a pistol round (1 or 13 in Valorant)
                is_pistol = round_num in [1, 13]
                
                for seg_team in segment.get('teams', []):
                    team_name = seg_team.get('name', 'Unknown')
                    side = seg_team.get('side', 'unknown')  # attack or defense
                    won = seg_team.get('won', False)
                    
                    round_data['teams'].append({
                        'name': team_name,
                        'side': side,
                        'won': won
                    })
                    
                    # Track stats for our teams
                    if team_name in team_names:
                        if side == 'attack' or side == 'attacker':
                            round_stats['attack_rounds']['played'] += 1
                            if won:
                                round_stats['attack_rounds']['won'] += 1
                        elif side == 'defense' or side == 'defender':
                            round_stats['defense_rounds']['played'] += 1
                            if won:
                                round_stats['defense_rounds']['won'] += 1
                        
                        if is_pistol:
                            round_stats['pistol_rounds']['played'] += 1
                            if won:
                                round_stats['pistol_rounds']['won'] += 1
                
                map_data['rounds'].append(round_data)
            
            # Game-level team data with players and agents
            for team in game.get('teams', []):
                team_game_data = {
                    'name': team.get('name', 'Unknown'),
                    'score': team.get('score', 0),
                    'won': team.get('won', False),
                    'players': []
                }
                
                # Extract player data with normalized agent names
                for player in team.get('players', []):
                    char = player.get('character', {})
                    raw_agent = char.get('name', 'Unknown') if char else 'Unknown'
                    agent_name = self._normalize_agent(raw_agent)
                    
                    player_game_data = {
                        'name': player.get('name', 'Unknown'),
                        'agent': agent_name,
                        'kills': player.get('kills', 0),
                        'deaths': player.get('deaths', 0),
                        'assists': player.get('killAssistsReceived', 0)
                    }
                    team_game_data['players'].append(player_game_data)
                    
                    # Track agent for this player in this game
                    map_data['player_agents'][player.get('name', 'Unknown')] = agent_name
                
                map_data['teams'].append(team_game_data)
            
            maps.append(map_data)
        
        # Log the transformed data structure
        logger.info(f"\n--- TRANSFORMED DATA SUMMARY ---")
        logger.info(f"Series ID: {series_state.get('id')}")
        logger.info(f"Teams: {team_names}")
        logger.info(f"Total maps: {len(maps)}")
        logger.info(f"Total rounds: {total_rounds}")
        logger.info(f"Round stats: {round_stats}")
        
        # Log details for each map
        for i, map_info in enumerate(maps):
            logger.info(f"\nMap {i+1}: {map_info['map_name']}")
            logger.info(f"  Rounds: {len(map_info['rounds'])}")
            logger.info(f"  Teams: {len(map_info['teams'])}")
            for team in map_info['teams']:
                team_name = team['name']
                players = team['players']
                logger.info(f"    Team '{team_name}': {len(players)} players")
                if players:
                    agents = [p.get('agent', 'Unknown') for p in players]
                    logger.info(f"      Agents: {agents}")
                    logger.info(f"      Sample player: {players[0].get('name')} - {players[0].get('kills')}K/{players[0].get('deaths')}D/{players[0].get('assists')}A")
        
        logger.info("=" * 80)
        
        return {
            'series_id': series_state.get('id'),
            'started': series_state.get('started', False),
            'finished': series_state.get('finished', False),
            'teams': team_names,
            'team_details': teams,
            'maps': maps,
            'total_rounds': total_rounds,
            'round_stats': round_stats
        }

    def clear_cache(self) -> None:
        """Clear all cached data."""
        self._cache.clear()
        logger.info("Cache cleared")
    
    def get_cache_stats(self) -> dict:
        """Get cache statistics."""
        now = time.time()
        valid_entries = sum(1 for e in self._cache.values() if e.expires_at > now)
        expired_entries = len(self._cache) - valid_entries
        
        return {
            'total_entries': len(self._cache),
            'valid_entries': valid_entries,
            'expired_entries': expired_entries
        }
    
    # =========================================================================
    # FILE DOWNLOAD API - Historical Event Data
    # =========================================================================
    
    def list_series_files(self, series_id: str) -> List[Dict]:
        """
        List available files for a series from the File Download API.
        
        Args:
            series_id: The series ID to list files for
            
        Returns:
            List of available files with their metadata
        """
        url = f"{self.FILE_DOWNLOAD_URL}/list/{series_id}"
        
        try:
            response = self._session.get(url)
            response.raise_for_status()
            return response.json()
        except RequestException as e:
            logger.error(f"Failed to list files for series {series_id}: {e}")
            return []
    
    def download_events(self, series_id: str) -> Optional[bytes]:
        """
        Download event logs (JSONL format in ZIP) for a series.
        
        Args:
            series_id: The series ID to download events for
            
        Returns:
            Raw ZIP file bytes containing JSONL event logs, or None if failed
        """
        url = f"{self.FILE_DOWNLOAD_URL}/events/grid/series/{series_id}"
        headers = {
            'Accept': 'application/zip',
            'x-api-key': self.api_key or ''
        }
        
        try:
            response = requests.get(url, headers=headers)
            if response.status_code == 200:
                logger.info(f"Downloaded events for series {series_id}: {len(response.content)} bytes")
                return response.content
            else:
                logger.warning(f"Failed to download events: {response.status_code}")
                return None
        except RequestException as e:
            logger.error(f"Error downloading events: {e}")
            return None
    
    def download_end_state(self, series_id: str) -> Optional[Dict]:
        """
        Download the final state JSON for a series.
        
        Args:
            series_id: The series ID to download end state for
            
        Returns:
            Dict containing final series state, or None if failed
        """
        url = f"{self.FILE_DOWNLOAD_URL}/end-state/grid/series/{series_id}"
        headers = {
            'Accept': 'application/json',
            'x-api-key': self.api_key or ''
        }
        
        try:
            response = requests.get(url, headers=headers)
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"Failed to download end state: {response.status_code}")
                return None
        except RequestException as e:
            logger.error(f"Error downloading end state: {e}")
            return None
    
    def parse_events_zip(self, zip_content: bytes) -> List[Dict]:
        """
        Parse a ZIP file containing JSONL event logs.
        
        The JSONL format has transactions, each containing an 'events' array.
        This method flattens all events into a single list.
        
        Args:
            zip_content: Raw ZIP file bytes
            
        Returns:
            List of flattened event dictionaries
        """
        import zipfile
        import io
        import json
        
        events = []
        
        try:
            with zipfile.ZipFile(io.BytesIO(zip_content), 'r') as zf:
                for filename in zf.namelist():
                    if filename.endswith('.jsonl'):
                        with zf.open(filename) as f:
                            for line in f:
                                try:
                                    transaction = json.loads(line.decode('utf-8'))
                                    # Flatten nested events from each transaction
                                    for event in transaction.get('events', []):
                                        # Add transaction context to each event
                                        event['_seriesId'] = transaction.get('seriesId')
                                        event['_sequenceNumber'] = transaction.get('sequenceNumber')
                                        events.append(event)
                                except json.JSONDecodeError:
                                    continue
            
            logger.info(f"Parsed {len(events)} events from ZIP")
            return events
        except Exception as e:
            logger.error(f"Failed to parse events ZIP: {e}")
            return []
    
    def infer_agents_from_events(self, events: List[Dict], agent_map: Dict[str, str]) -> Dict[str, Dict[str, str]]:
        """
        Infer agent for each player based on ability usage events.
        
        Args:
            events: List of parsed events
            agent_map: Dictionary mapping ability_id (lowercase, kebab) -> Agent Name
            
        Returns:
            Dict: { game_id: { player_name: agent_name } }
        """
        inferred = {} # game_id -> player_name -> agent

        for event in events:
            # Check for ability usage
            if 'ability' not in event.get('type', '') and 'skill' not in event.get('type', ''):
                continue
            
            # Extract Ability ID
            ability_id = None
            target = event.get('target', {})
            if target.get('type') == 'ability':
                ability_id = target.get('state', {}).get('name') or target.get('id')
            
            if not ability_id:
                continue

            # Look up agent
            agent_name = agent_map.get(ability_id.lower())
            if not agent_name:
                continue
                
            # Extract Player
            actor = event.get('actor', {})
            player_name = actor.get('state', {}).get('name')
            if not player_name:
                continue
                
            # Identify Game ID
            game_id = None
            if event.get('seriesStateDelta') and event['seriesStateDelta'].get('games'):
                game_id = event['seriesStateDelta']['games'][0]['id']
            elif event.get('seriesState') and event['seriesState'].get('games'):
                 game_id = event['seriesState']['games'][0]['id']
            
            if game_id:
                if game_id not in inferred:
                    inferred[game_id] = {}
                # Only overwrite if not set? Or always overwrite? 
                # Since events are chronological, last one is valid. 
                # But actually, specific unique abilities are best.
                # Just Overwrite.
                inferred[game_id][player_name] = agent_name
                
        return inferred

    def extract_round_data_from_events(self, events: List[Dict], team_name: str, known_team_id: str = None) -> Dict:
        """
        Extract round-by-round data from events for strategy analysis.
        
        Uses GRID event types:
        - game-started-round: Round boundaries with segment info
        - team-won-round: Round winner, side, winType
        - player-killed-player: Kill events with actor (killer) team info
        - player-completed-plantBomb: Spike plant events
        
        Args:
            events: List of parsed event dictionaries
            team_name: Name of the team to analyze
            
        Returns:
            Dict with extracted round data including sites, first kills, economy
        """
        rounds = []
        current_round = {}
        current_round_num = 0
        current_round_num = 0
        team_name_lower = (team_name or '').lower()
        target_team_id = known_team_id  # Initialize with known ID if available
        round_first_kill = {}  # Track first kill per round
        
        # Track per-round statistics
        round_stats = {
            'sites_attacked': {'A': 0, 'B': 0, 'C': 0},
            'first_kills_won': 0,
            'first_kills_lost': 0,
            'ability_usage': defaultdict(int),
            'sites_attacked': {'A': 0, 'B': 0, 'C': 0}, # Keep this for now
            'total_rounds': 0,
            'economy': [],
            'headshot_kills': 0,
            'total_kills': 0,
        }

        # Stats per game (map)
        stats_by_game = defaultdict(lambda: {
            'ability_usage': defaultdict(int),
            'pistol_rounds': {'played': 0, 'won': 0},
            # Add others if needed later
        })
        
        rounds = [] # Detail round objects
        
        target_team_id = known_team_id
        team_name_lower = (team_name or '').lower()
        
        
        unique_event_types = set()
        current_game_id = None
        
        for event in events:
            event_type = event.get('type', '')
            actor = event.get('actor', {})
            actor_state = actor.get('state', {})
            actor_delta = actor.get('stateDelta', {})

            # Determine Game ID for this event
            game_id = None
            if event.get('seriesStateDelta') and event['seriesStateDelta'].get('games'):
                game_id = event['seriesStateDelta']['games'][0]['id']
            elif event.get('seriesState') and event['seriesState'].get('games'):
                game_id = event['seriesState']['games'][0]['id']
            
            # Additional check for game-started events which clearly define the game
            if event_type == 'series-started-game' or event_type == 'game-started-game':
                # Try to find ID in state/actor
                if actor.get('state', {}).get('id'):
                    game_id = actor['state']['id']
            
            # Update stateful game ID if found
            if game_id:
                current_game_id = game_id

            if len(unique_event_types) < 20 and event_type not in unique_event_types:
                unique_event_types.add(event_type)
                logger.debug(f"Sample Event Type: {event_type}")
                
            # Dynamically learn team ID from events
            
            # Dynamically learn team ID from events
            # 1. Check if actor belongs to team (nested object)
            actor_team_name = (actor_state.get('team', {}).get('name') or '').lower()
            
            # 2. Check if actor IS the team (e.g. team-won-round)
            if not actor_team_name and actor.get('type') == 'team':
                actor_team_name = (actor_state.get('name') or '').lower()
                
            actor_team_id = actor_state.get('teamId') or actor_state.get('team', {}).get('id') or actor_state.get('id')
            
            if actor_team_name and team_name_lower in actor_team_name and actor_team_id:
                if target_team_id != actor_team_id:
                    logger.info(f"Identified target team ID: {actor_team_id} for {team_name}")
                    target_team_id = actor_team_id

            # Round start - game-started-round
            if event_type == 'game-started-round':
                # Get round number from segments in stateDelta
                for segment in actor_delta.get('segments', []):
                    if segment.get('type') == 'round':
                        round_num = segment.get('sequenceNumber', 0)
                        
                        # Detect new map (round number reset)
                        if round_num < current_round_num:
                            logger.info(f"New map detected (round {round_num} < {current_round_num}) - clearing round state")
                            round_first_kill.clear()
                            current_round_num = 0
                            
                        if round_num > current_round_num:
                            # Save previous round if exists
                            if current_round and current_round.get('round_number'):
                                rounds.append(current_round)
                                round_stats['total_rounds'] += 1
                            
                            current_round_num = round_num
                            current_round = {
                                'round_number': round_num,
                                'side': None,
                                'site_attacked': None,
                                'first_kill_team': None,
                                'won': None,
                                'economy': {}
                            }
            
            # Kill events - player-killed-player
            if event_type == 'player-killed-player':
                round_stats['total_kills'] += 1
                
                # Get killer's team from actor.state
                killer_team_id = actor_state.get('teamId', '')
                killer_team_name = (actor_state.get('team', {}).get('name') or '').lower()
                
                # Track first kill of round
                if current_round_num not in round_first_kill:
                    round_first_kill[current_round_num] = killer_team_name or killer_team_id
            
            # Ability Usage Events
            # GRID event types: player-used-ability
            if 'ability' in event_type or 'skill' in event_type:
               # Try to extract ability name
               ability_name = None
               
               # Check 'target' field (standard GRID format for player-used-ability)
               target = event.get('target', {})
               if target.get('type') == 'ability':
                   ability_name = target.get('state', {}).get('name') or target.get('id')
               
               # Fallback checks
               if not ability_name:
                   if 'ability' in event:
                       ability_name = event['ability'].get('name')
                   elif 'skill' in event:
                       ability_name = event['skill'].get('name')
               
               if ability_name:
                   # Check if it was our team
                   actor_team = (actor_state.get('team', {}).get('name') or '').lower()
                   # If we allocated a target_team_id, verify against it
                   actor_team_id = actor_state.get('teamId')
                   
                   # Only track for the target team
                   if team_name_lower in actor_team or (target_team_id and str(actor_team_id) == str(target_team_id)):
                       round_stats['ability_usage'][ability_name] += 1
                       # Bucket by game ID if known
                       if current_game_id:
                           stats_by_game[current_game_id]['ability_usage'][ability_name] += 1
                     
            if current_round_num in round_first_kill:
                 current_round['first_kill_team'] = round_first_kill[current_round_num]

            # Utility events - player-used-ability
            if event_type == 'player-used-ability':
                # Initialize utility list for the round if needed
                if 'utility_events' not in current_round:
                     current_round['utility_events'] = []
                
                # Extract ability name
                ability_name = event.get('ability', {}).get('name')
                
                # Fallback: check stateDelta
                if not ability_name:
                    abilities = actor_delta.get('abilities', [])
                    for ab in abilities:
                        if ab.get('name'):
                            ability_name = ab.get('name')
                            break
                            
                if ability_name:
                    player_name = actor_state.get('name', 'Unknown')
                    team_id = actor_state.get('teamId') or actor_state.get('team', {}).get('id')
                    
                    # Only track if we know it's a valid team
                    team_name_event = (actor_state.get('team', {}).get('name') or '').lower()
                    
                    current_round['utility_events'].append({
                        'ability_name': ability_name,
                        'player_name': player_name,
                        'team_id': team_id,
                        'team_name': team_name_event,
                        'timestamp': event.get('wrapperStruct', {}).get('clockMilliseconds')
                    })
            
            # Team won round - team-won-round
            if event_type == 'team-won-round':
                winner_name = (actor_state.get('name') or '').lower()
                winner_side = actor_state.get('side', '')
                
                # Get winType from round delta
                round_delta = actor_delta.get('round', {})
                win_type = round_delta.get('winType', '')
                
                if current_round:
                    current_round['won'] = winner_name == team_name_lower
                    
                    # If winner is our team, their side is our side
                    if winner_name == team_name_lower:
                        current_round['side'] = winner_side
                    else:
                        # Opposite side
                        current_round['side'] = 'defender' if winner_side == 'attacker' else 'attacker'
            
            # Plant bomb event - contains site info
            if event_type == 'player-completed-plantBomb':
                # Try to extract site from objectives or action data
                # For now, mark that a plant happened (site A is most common default)
                if current_round and current_round['site_attacked'] is None:
                    # Look for site in various places
                    series_delta = actor_delta.get('series', {})
                    for obj in series_delta.get('objectives', []):
                        if obj.get('type') == 'plantBomb':
                            # Plant happened, but site info may not be here
                            pass
        
        # Save last round
        if current_round and current_round.get('round_number'):
            rounds.append(current_round)
            round_stats['total_rounds'] += 1
        
        # Calculate first kill stats
        fk_teams_found = set()
        for r in rounds:
            fk_team = (r.get('first_kill_team') or '').lower()
            if fk_team:
                fk_teams_found.add(fk_team)
                
                # Flexible matching: Name OR ID
                is_our_fk = (fk_team == team_name_lower) or \
                           (team_name_lower in fk_team) or \
                           (target_team_id and str(target_team_id).lower() == fk_team)
                           
                if is_our_fk and r.get('won'):
                    round_stats['first_kills_won'] += 1
                elif not is_our_fk and not r.get('won'):
                    round_stats['first_kills_lost'] += 1
        
        logger.info(f"First Kill Analysis: Found teams locally: {fk_teams_found} vs Target: {team_name_lower}")
        logger.info(f"First Kill Stats: WonWithKC={round_stats['first_kills_won']}, LostWithoutKC={round_stats['first_kills_lost']}")
        
        return {
            'rounds': rounds,
            'stats': round_stats,
            'stats_by_game': stats_by_game,
            'headshot_rate': round_stats['headshot_kills'] / max(round_stats['total_kills'], 1),
            'first_kill_win_rate': round_stats['first_kills_won'] / max(round_stats['first_kills_won'] + round_stats['first_kills_lost'], 1),
        }
    
    def get_enhanced_series_data(self, series_id: str, team_name: str) -> Optional[Dict]:
        """
        Get enhanced series data by combining Series State API with File Download events.
        
        This provides the rich Valorant-specific data like site attacked, economy, etc.
        
        Args:
            series_id: The series ID to fetch
            team_name: Name of the team to analyze
            
        Returns:
            Enhanced series data dict with round-level detail, or None if failed
        """
        # Get base series details from Series State API
        base_data = self.get_series_details(series_id)
        if not base_data:
            return None
        
        # Try to get enhanced data from File Download API
        events_zip = self.download_events(series_id)
        if events_zip:
            events = self.parse_events_zip(events_zip)
            if events:
                round_data = self.extract_round_data_from_events(events, team_name)
                base_data['enhanced_data'] = round_data
                base_data['has_enhanced_data'] = True
                logger.info(f"Added enhanced data for series {series_id}: {len(round_data['rounds'])} rounds")
            else:
                base_data['has_enhanced_data'] = False
        else:
            base_data['has_enhanced_data'] = False
        
        return base_data
    
    def extract_economy_data(self, events: List[Dict], team_name: str) -> Dict:
        """
        Extract economy timeline data from events.
        
        Classifies rounds as Eco (<5k), Force (5-15k), Full Buy (>15k)
        based on team loadout value at round start.
        
        Args:
            events: Parsed event list
            team_name: Team to analyze
            
        Returns:
            Dict with economy stats and round-by-round data
        """
        team_name_lower = team_name.lower()
        economy_rounds = []
        
        # Economy thresholds
        ECO_THRESHOLD = 5000
        FORCE_THRESHOLD = 15000
        
        for event in events:
            if event.get('type') != 'team-won-round':
                continue
                
            actor_state = event.get('actor', {}).get('state', {})
            team_n = actor_state.get('name', '').lower()
            game = actor_state.get('game', {})
            
            # We want the losing team's economy too, check both
            money = game.get('money', 0)
            loadout = game.get('loadoutValue', 0)
            net_worth = game.get('netWorth', 0)
            
            # Classify buy type based on loadout
            if loadout < ECO_THRESHOLD:
                buy_type = 'eco'
            elif loadout < FORCE_THRESHOLD:
                buy_type = 'force'
            else:
                buy_type = 'full_buy'
            
            economy_rounds.append({
                'team': actor_state.get('name', 'Unknown'),
                'money': money,
                'loadout': loadout,
                'net_worth': net_worth,
                'buy_type': buy_type,
                'won': True  # This is the winner
            })
        
        # Count buy type distribution - use flexible team matching
        our_rounds = [r for r in economy_rounds 
                      if team_name_lower in r['team'].lower() or r['team'].lower() in team_name_lower]
        buy_counts = {'eco': 0, 'force': 0, 'full_buy': 0}
        for r in our_rounds:
            buy_counts[r['buy_type']] += 1
        
        return {
            'rounds': economy_rounds,
            'our_rounds': len(our_rounds),
            'buy_distribution': buy_counts,
            'avg_loadout': sum(r['loadout'] for r in our_rounds) / max(len(our_rounds), 1),
        }
    
    def extract_position_data(self, events: List[Dict], team_name: str) -> Dict:
        """
        Extract player position data for default setup visualization.
        
        Collects positions from team-won-round events to show where
        players tend to position at round end.
        
        Args:
            events: Parsed event list
            team_name: Team to analyze
            
        Returns:
            Dict with positions per player and map info
        """
        team_name_lower = team_name.lower()
        positions_by_player = {}
        map_info = None
        
        # Get map info from game-started-round
        for event in events:
            if event.get('type') == 'game-started-round':
                state = event.get('actor', {}).get('state', {})
                map_data = state.get('map', {})
                if map_data:
                    map_info = {
                        'name': map_data.get('name', 'Unknown'),
                        'bounds': map_data.get('bounds', {}),
                    }
                break
        
        # Collect positions from team-won-round events
        for event in events:
            if event.get('type') != 'team-won-round':
                continue
                
            actor_state = event.get('actor', {}).get('state', {})
            team_n = actor_state.get('name', '').lower()
            
            # Only collect positions for our target team
            is_our_team = team_name_lower in team_n or team_n in team_name_lower
            if not is_our_team:
                continue
            
            # Get player positions
            game = actor_state.get('game', {})
            players = game.get('players', [])
            
            for player in players:
                name = player.get('name', 'Unknown')
                pos = player.get('position', {})
                
                if name not in positions_by_player:
                    positions_by_player[name] = []
                
                if pos.get('x') is not None:
                    positions_by_player[name].append({
                        'x': pos.get('x', 0),
                        'y': pos.get('y', 0),
                        'team': actor_state.get('name', ''),
                    })
        
        return {
            'map': map_info,
            'positions': positions_by_player,
            'total_positions': sum(len(p) for p in positions_by_player.values()),
            'team_name': team_name,
        }
    
    def extract_first_bloods_per_player(self, events: List[Dict], team_name: str, known_team_id: str = None) -> Dict:
        """
        Extract first blood (first kill) counts per player from events.
        
        Args:
            events: Parsed event list
            team_name: Team to analyze
            
        Returns:
            Dict with player first blood counts
        """
        team_name_lower = (team_name or '').lower()
        first_bloods_by_player = {}
        current_round_num = 0
        target_team_id = known_team_id
        round_first_kill_done = set()  # Track which rounds we've counted first kill for
        
        for event in events:
            event_type = event.get('type', '')
            actor = event.get('actor', {})
            actor_state = actor.get('state', {})
            actor_delta = actor.get('stateDelta', {})
            
            # Dynamically learn team ID
            actor_team_name = (actor_state.get('team', {}).get('name') or '').lower()
            actor_team_id = actor_state.get('teamId') or actor_state.get('team', {}).get('id')
            
            if actor_team_name and team_name_lower in actor_team_name and actor_team_id:
                if target_team_id != actor_team_id:
                    target_team_id = actor_team_id
            
            # Track round changes - same logic as extract_round_data
            if event_type == 'game-started-round':
                for segment in actor_delta.get('segments', []):
                    if segment.get('type') == 'round':
                        round_num = segment.get('sequenceNumber', 0)
                        
                        # New map detection
                        if round_num < current_round_num:
                            current_round_num = 0
                            round_first_kill_done.clear()
                            
                        if round_num > current_round_num:
                            current_round_num = round_num
            
            # Kill events - first kill of each round
            if event_type == 'player-killed-player':
                if current_round_num in round_first_kill_done:
                    continue  # Already counted first kill for this round
                
                # Get killer info
                killer_name = actor_state.get('name', '')
                killer_team = (actor_state.get('team', {}).get('name') or '').lower()
                killer_team_id = actor_state.get('teamId') or actor_state.get('team', {}).get('id')
                
                # Check if killer is on our team (flexible matching + ID)
                is_our_team = (killer_team and (team_name_lower in killer_team or killer_team in team_name_lower)) or \
                             (target_team_id and str(target_team_id) == str(killer_team_id))
                
                if killer_name and is_our_team:
                    if killer_name not in first_bloods_by_player:
                        first_bloods_by_player[killer_name] = 0
                    first_bloods_by_player[killer_name] += 1
                
                round_first_kill_done.add(current_round_num)
        
        return {
            'first_bloods': first_bloods_by_player,
            'total_first_bloods': sum(first_bloods_by_player.values()),
            'rounds_tracked': len(round_first_kill_done),
        }
    
    def close(self) -> None:
        """Close the API client and cleanup resources."""
        self._session.close()
        self.clear_cache()
        logger.info("GRID API client closed")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False
