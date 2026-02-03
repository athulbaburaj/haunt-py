
import os
import sys
import logging

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.services.grid_api import GRIDAPIClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def analyze_events():
    api_key = os.getenv('GRID_API_KEY')
    if not api_key or api_key == 'your_grid_api_key_here':
        print("Error: GRID_API_KEY not set or invalid.")
        return

    client = GRIDAPIClient(api_key=api_key)
    
    # Try to find a series for a known team
    team_name = "Sentinels"
    print(f"Searching for series for {team_name}...")
    
    try:
        series_list = client.get_team_series(team_name, limit=1)
        if not series_list:
            print("No series found.")
            return

        series_id = series_list[0]['series_id']
        print(f"Found series: {series_id}")
        
        print("Downloading events...")
        events_zip = client.download_events(series_id)
        
        if not events_zip:
            print("Failed to download events.")
            return
            
        events = client.parse_events_zip(events_zip)
        print(f"Parsed {len(events)} total events.")
        
        # Analyze event types
        event_types = {}
        for event in events:
            e_type = event.get('type')
            if e_type not in event_types:
                event_types[e_type] = 0
            event_types[e_type] += 1
            
        print("\n=== Event Types Found ===")
        for e_type, count in sorted(event_types.items(), key=lambda x: x[1], reverse=True):
            print(f"{e_type}: {count}")
            
        # Check for ability/utility keywords
        print("\n=== Ability/Utility Events ===")
        utility_keywords = ['ability', 'spell', 'cast', 'smoke', 'grenade', 'wall', 'barrier', 'blind', 'flash']
        found_utility = False
        for e_type in event_types:
            if any(keyword in e_type.lower() for keyword in utility_keywords):
                print(f"Found POTENTIAL utility event: {e_type}")
                found_utility = True
        
        if not found_utility:
            print("No obvious utility events found.")
        if not found_utility:
            print("No obvious utility events found.")
        else:
            print("\n=== Ability Delta Debug ===")
            count = 0
            for event in events:
                if event.get('type') == 'player-used-ability':
                    import json
                    delta = event.get('actor', {}).get('stateDelta', {})
                    print(f"--- Event {count+1} ---")
                    print(json.dumps(delta, indent=2))
                    
                    count += 1
                    if count >= 3:
                        break

    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    analyze_events()
