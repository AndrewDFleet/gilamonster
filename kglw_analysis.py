import requests
import json
from typing import List, Dict, Optional, Set
import time
import argparse

def fetch_setlists_for_year(year: int) -> Optional[List[Dict]]:
    """
    Fetch setlist data for King Gizzard & The Lizard Wizard for a given year
    
    Args:
        year: The year to fetch setlists for
        
    Returns:
        List of show dictionaries or None if error occurs
    """
    base_url = "https://kglw.net/api/v2"
    path = f"/setlists/showyear/{year}.json"
    url = base_url + path
    
    params = {
        "order_by": "showdate",
        "direction": "asc", 
    }
    
    try:
        print(f"Fetching setlists for {year}...")
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()  # Raises HTTPError for bad responses
        
        data = resp.json()
        shows_data = data.get("data", [])
        
        if not shows_data:
            print(f"No data found for {year}")
            return None
            
        return shows_data
        
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data for {year}: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON for {year}: {e}")
        return None

def analyze_shows(shows_data: List[Dict], year: int) -> Dict:
    """
    Analyze the show data and extract useful information
    
    Args:
        shows_data: List of show dictionaries
        year: The year being analyzed
        
    Returns:
        Dictionary with analysis results
    """
    if not shows_data:
        return {}
    
    show_ids = []
    venues = []
    cities = []
    countries = []
    dates = []
    
    for show in shows_data:
        if show_id := show.get("show_id"):
            show_ids.append(show_id)
        if venue := show.get("venue"):
            venues.append(venue)
        if city := show.get("city"):
            cities.append(city)
        if country := show.get("country"):
            countries.append(country)
        if date := show.get("showdate"):
            dates.append(date)
    
    unique_show_ids = set(show_ids)
    unique_venues = set(venues)
    unique_cities = set(cities)
    unique_countries = set(countries)
    
    analysis = {
        "year": year,
        "total_shows": len(shows_data),
        "unique_show_ids": len(unique_show_ids),
        "unique_venues": len(unique_venues),
        "unique_cities": len(unique_cities),
        "unique_countries": len(unique_countries),
        "show_ids": sorted(list(unique_show_ids)),
        "venues": sorted(list(unique_venues)),
        "cities": sorted(list(unique_cities)),
        "countries": sorted(list(unique_countries)),
        "date_range": {
            "first_show": min(dates) if dates else None,
            "last_show": max(dates) if dates else None
        }
    }
    
    return analysis

def print_analysis(analysis: Dict):
    """Pretty print the analysis results"""
    if not analysis:
        print("No analysis data available")
        return
    
    print(f"\n{'='*60}")
    print(f"  KING GIZZARD SHOWS ANALYSIS - {analysis['year']}")
    print(f"{'='*60}")
    
    # Main stats in a clean format
    print(f"TOUR STATISTICS:")
    print(f"   Total Shows: {analysis['total_shows']}")
    print(f"   Unique Venues: {analysis['unique_venues']}")
    print(f"   Cities Visited: {analysis['unique_cities']}")
    print(f"   Countries Toured: {analysis['unique_countries']}")
    
    if analysis['date_range']['first_show'] and analysis['date_range']['last_show']:
        print(f"   Tour Period: {analysis['date_range']['first_show']} → {analysis['date_range']['last_show']}")
    
    # Countries in a neat list
    if analysis['countries']:
        countries_str = ', '.join(analysis['countries'])
        print(f"\nCOUNTRIES VISITED:")
        print(f"   {countries_str}")
    
    # Show IDs in a more organized way
    if analysis['show_ids']:
        print(f"\nSHOW IDs:")
        # Print show IDs in rows of 10 for better readability
        show_ids = analysis['show_ids']
        for i in range(0, len(show_ids), 10):
            row = show_ids[i:i+10]
            print(f"   {' | '.join(map(str, row))}")
    
    print("-" * 60)

def fetch_multiple_years(years: List[int]) -> Dict[int, Dict]:
    """
    Fetch and analyze data for multiple years
    
    Args:
        years: List of years to fetch
        
    Returns:
        Dictionary mapping years to their analysis
    """
    all_analyses = {}
    
    for year in years:
        shows_data = fetch_setlists_for_year(year)
        if shows_data:
            analysis = analyze_shows(shows_data, year)
            all_analyses[year] = analysis
            print_analysis(analysis)
        
        # Be respectful to the API
        if year != years[-1]:  # Don't sleep after the last request
            time.sleep(0.5)
    
    return all_analyses

def fetch_show_setlist(show_id: int) -> Optional[Dict]:
    """
    Fetch detailed setlist data for a specific show
    
    Args:
        show_id: The show ID to fetch setlist for
        
    Returns:
        Show dictionary with setlist or None if error occurs
    """
    base_url = "https://kglw.net/api/v2"
    
    # Try different possible API endpoints for setlists
    possible_paths = [
        f"/setlists/{show_id}.json",
        f"/setlist/{show_id}.json", 
        f"/shows/{show_id}/setlist.json",
        f"/shows/{show_id}.json"
    ]
    
    for path in possible_paths:
        url = base_url + path
        
        try:
            print(f"Trying endpoint: {url}")
            resp = requests.get(url, timeout=10)
            
            if resp.status_code == 404:
                print(f"Endpoint not found: {path}")
                continue
                
            resp.raise_for_status()
            
            data = resp.json()
            print(f"Response structure: {list(data.keys()) if isinstance(data, dict) else type(data)}")
            
            show_data = data.get("data") if isinstance(data, dict) else data
            
            if not show_data:
                print(f"No data in response from {path}")
                continue
            
            # Handle case where API returns a list instead of dict
            if isinstance(show_data, list):
                if len(show_data) > 0:
                    show_data = show_data[0]  # Take first item if it's a list
                else:
                    print(f"Empty list from {path}")
                    continue
            
            # Check if this response has setlist data
            if 'setlist' in show_data or any(key in show_data for key in ['songs', 'tracks', 'playlist']):
                print(f"Found setlist data at {path}")
                return show_data
            else:
                print(f"No setlist field found in response from {path}")
                # Print available fields for debugging
                if isinstance(show_data, dict):
                    print(f"Available fields: {list(show_data.keys())}")
                continue
                
        except requests.exceptions.RequestException as e:
            print(f"Request error for {path}: {e}")
            continue
        except json.JSONDecodeError as e:
            print(f"JSON decode error for {path}: {e}")
            continue
    
    print(f"No valid setlist data found for show {show_id} from any endpoint")
    return None

def print_setlist(show_data: Dict):
    """Pretty print a show's setlist"""
    if not show_data:
        print("No setlist data available")
        return
    
    # Additional safety check for data type
    if isinstance(show_data, list):
        if len(show_data) > 0:
            show_data = show_data[0]
        else:
            print("No setlist data available")
            return
    
    print(f"\n{'='*70}")
    print(f"  SETLIST - {show_data.get('showdate', 'Unknown Date')}")
    print(f"{'='*70}")
    
    print(f"SHOW INFO:")
    print(f"   Venue: {show_data.get('venue', 'Unknown')}")
    print(f"   City: {show_data.get('city', 'Unknown')}")
    print(f"   Country: {show_data.get('country', 'Unknown')}")
    print(f"   Date: {show_data.get('showdate', 'Unknown')}")
    print(f"   Show ID: {show_data.get('show_id', 'Unknown')}")
    
    # Try different possible field names for setlist data
    setlist = None
    setlist_fields = ['setlist', 'songs', 'tracks', 'playlist', 'song_list']
    
    for field in setlist_fields:
        if field in show_data and show_data[field]:
            setlist = show_data[field]
            print(f"   Found setlist data in field: {field}")
            break
    
    if setlist:
        print(f"\nSETLIST ({len(setlist)} songs):")
        
        current_set = None
        song_number = 1
        
        for song in setlist:
            # Handle case where song might be a different format
            if isinstance(song, dict):
                # Try different field names for song name
                song_name = None
                name_fields = ['song_name', 'name', 'title', 'song', 'track']
                
                for name_field in name_fields:
                    if name_field in song and song[name_field]:
                        song_name = song[name_field]
                        break
                
                if not song_name:
                    song_name = 'Unknown Song'
                
                set_name = song.get('set', song.get('set_name', 'Set 1'))
                
                # Print set header when we encounter a new set
                if set_name != current_set:
                    if current_set is not None:
                        print()
                    print(f"\n--- {set_name} ---")
                    current_set = set_name
                    song_number = 1
                
                # Handle special annotations
                notes = []
                if song.get('is_encore') or song.get('encore'):
                    notes.append('ENCORE')
                if song.get('is_jam') or song.get('jam'):
                    notes.append('JAM')
                if song.get('is_partial') or song.get('partial'):
                    notes.append('PARTIAL')
                if song.get('notes'):
                    notes.append(str(song.get('notes')))
                
                note_str = f" [{', '.join(notes)}]" if notes else ""
                print(f"   {song_number:2d}. {song_name}{note_str}")
                song_number += 1
            else:
                # Fallback if song is not a dict (maybe just a string)
                print(f"   {song_number:2d}. {song}")
                song_number += 1
    else:
        print("\nNo setlist data found in response")
        print("Available fields in response:")
        if isinstance(show_data, dict):
            for key, value in show_data.items():
                if isinstance(value, (list, dict)):
                    print(f"   {key}: {type(value)} (length: {len(value) if hasattr(value, '__len__') else 'N/A'})")
                else:
                    print(f"   {key}: {value}")
    
    print("-" * 70)

def interactive_setlist_viewer(shows_data: List[Dict]):
    """Interactive menu to view setlists from shows"""
    if not shows_data:
        print("No show data available")
        return
    
    while True:
        print(f"\n{'='*60}")
        print("  SETLIST VIEWER")
        print("="*60)
        print("Available shows:")
        
        # Show list of shows with numbers - try to get better info
        for i, show in enumerate(shows_data[:10], 1):  # Show first 10
            date = show.get('showdate', 'Unknown Date')
            venue = show.get('venue', 'Unknown Venue')
            city = show.get('city', 'Unknown City')
            country = show.get('country', 'Unknown Country')
            show_id = show.get('show_id', 'Unknown ID')
            
            # Create a more informative display
            location_info = f"{city}"
            if country and country != 'Unknown Country':
                location_info += f", {country}"
            if venue and venue != 'Unknown Venue':
                venue_display = venue[:30] + "..." if len(venue) > 30 else venue
            else:
                venue_display = "Unknown Venue"
            
            print(f"   {i:2d}. {date} - {venue_display}, {location_info} (ID: {show_id})")
        
        if len(shows_data) > 10:
            print(f"   ... and {len(shows_data) - 10} more shows")
        
        print("\nOptions:")
        print("   - Enter a number (1-10) to view that show's setlist")
        print("   - Enter a show ID to view that specific setlist")
        print("   - Type 'list' to see all show IDs")
        print("   - Type 'debug' to see raw data for first show")
        print("   - Type 'quit' to exit")
        
        choice = input("\nYour choice: ").strip()
        
        if choice.lower() == 'quit':
            break
        elif choice.lower() == 'list':
            print(f"\nAll Show IDs:")
            show_ids = [str(show.get('show_id', '?')) for show in shows_data]
            # Print show IDs in rows of 10
            for i in range(0, len(show_ids), 10):
                row = show_ids[i:i+10]
                print(f"   {' | '.join(row)}")
            continue
        elif choice.lower() == 'debug':
            print(f"\nDebug - Raw data for first show:")
            print(json.dumps(shows_data[0], indent=2))
            continue
        
        try:
            # Check if it's a number from the list
            if choice.isdigit():
                choice_num = int(choice)
                if 1 <= choice_num <= min(10, len(shows_data)):
                    show = shows_data[choice_num - 1]
                    show_id = show.get('show_id')
                    if show_id:
                        setlist_data = fetch_show_setlist(show_id)
                        if setlist_data:
                            print_setlist(setlist_data)
                    continue
                else:
                    # Treat as show ID
                    show_id = int(choice)
            else:
                print("Invalid input. Please enter a number, show ID, or command.")
                continue
                
            # Fetch and display setlist
            setlist_data = fetch_show_setlist(show_id)
            if setlist_data:
                print_setlist(setlist_data)
            
        except ValueError:
            print("Invalid input. Please enter a number, show ID, or command.")
        except KeyboardInterrupt:
            print("\nExiting setlist viewer...")
            break
    """Save analysis to JSON file"""
    if not filename:
        filename = f"kglw_analysis_{analysis['year']}.json"
    
    try:
        with open(filename, 'w') as f:
            json.dump(analysis, f, indent=2)
        print(f"Analysis saved to {filename}")
    except IOError as e:
        print(f"Error saving to file: {e}")

def save_analysis_to_file(analysis: Dict, filename: str = None):
    """Save analysis to JSON file"""
    if not filename:
        filename = f"kglw_analysis_{analysis['year']}.json"
    
    try:
        with open(filename, 'w') as f:
            json.dump(analysis, f, indent=2)
        print(f"Analysis saved to {filename}")
    except IOError as e:
        print(f"Error saving to file: {e}")

def compare_years(year1_data: List[Dict], year2_data: List[Dict], year1: int, year2: int) -> Dict:
    """
    Compare touring patterns between two years
    
    Args:
        year1_data: Show data for first year
        year2_data: Show data for second year
        year1: First year number
        year2: Second year number
        
    Returns:
        Dictionary with comparison results
    """
    year1_cities = set([s.get('city') for s in year1_data if s.get('city')])
    year2_cities = set([s.get('city') for s in year2_data if s.get('city')])
    year1_venues = set([s.get('venue') for s in year1_data if s.get('venue')])
    year2_venues = set([s.get('venue') for s in year2_data if s.get('venue')])
    year1_countries = set([s.get('country') for s in year1_data if s.get('country')])
    year2_countries = set([s.get('country') for s in year2_data if s.get('country')])
    
    return {
        'comparison': f"{year1} vs {year2}",
        'shows_difference': len(year2_data) - len(year1_data),
        'shows_change_percent': ((len(year2_data) - len(year1_data)) / len(year1_data)) * 100 if year1_data else 0,
        'new_cities': sorted(list(year2_cities - year1_cities)),
        'lost_cities': sorted(list(year1_cities - year2_cities)),
        'repeated_cities': sorted(list(year1_cities & year2_cities)),
        'new_venues': sorted(list(year2_venues - year1_venues)),
        'repeated_venues': sorted(list(year1_venues & year2_venues)),
        'new_countries': sorted(list(year2_countries - year1_countries)),
        'lost_countries': sorted(list(year1_countries - year2_countries)),
        'country_expansion': len(year2_countries) - len(year1_countries)
    }

def find_tour_evolution(multi_year_data: Dict[int, List[Dict]]) -> Dict:
    """
    Track how their touring has evolved over multiple years
    
    Args:
        multi_year_data: Dictionary mapping years to show data lists
        
    Returns:
        Dictionary with evolution statistics
    """
    yearly_stats = {}
    
    for year, shows in multi_year_data.items():
        if not shows:  # Skip years with no data
            continue
            
        # Calculate average setlist length (if setlist data available)
        total_setlist_length = 0
        shows_with_setlist = 0
        for show in shows:
            if 'setlist' in show and show['setlist']:
                total_setlist_length += len(show['setlist'])
                shows_with_setlist += 1
        
        avg_setlist_length = total_setlist_length / shows_with_setlist if shows_with_setlist > 0 else 0
        
        yearly_stats[year] = {
            'total_shows': len(shows),
            'countries': len(set([s.get('country') for s in shows if s.get('country')])),
            'cities': len(set([s.get('city') for s in shows if s.get('city')])),
            'venues': len(set([s.get('venue') for s in shows if s.get('venue')])),
            'avg_setlist_length': avg_setlist_length,
            'shows_with_setlist_data': shows_with_setlist
        }
    
    return yearly_stats
    """
    Compare touring patterns between two years
    
    Args:
        year1_data: Show data for first year
        year2_data: Show data for second year
        year1: First year number
        year2: Second year number
        
    Returns:
        Dictionary with comparison results
    """
    year1_cities = set([s.get('city') for s in year1_data if s.get('city')])
    year2_cities = set([s.get('city') for s in year2_data if s.get('city')])
    year1_venues = set([s.get('venue') for s in year1_data if s.get('venue')])
    year2_venues = set([s.get('venue') for s in year2_data if s.get('venue')])
    year1_countries = set([s.get('country') for s in year1_data if s.get('country')])
    year2_countries = set([s.get('country') for s in year2_data if s.get('country')])
    
    return {
        'comparison': f"{year1} vs {year2}",
        'shows_difference': len(year2_data) - len(year1_data),
        'shows_change_percent': ((len(year2_data) - len(year1_data)) / len(year1_data)) * 100 if year1_data else 0,
        'new_cities': sorted(list(year2_cities - year1_cities)),
        'lost_cities': sorted(list(year1_cities - year2_cities)),
        'repeated_cities': sorted(list(year1_cities & year2_cities)),
        'new_venues': sorted(list(year2_venues - year1_venues)),
        'repeated_venues': sorted(list(year1_venues & year2_venues)),
        'new_countries': sorted(list(year2_countries - year1_countries)),
        'lost_countries': sorted(list(year1_countries - year2_countries)),
        'country_expansion': len(year2_countries) - len(year1_countries)
    }

def print_year_comparison(comparison: Dict):
    """Pretty print year comparison results"""
    print(f"\n{'='*60}")
    print(f"  TOUR COMPARISON: {comparison['comparison']}")
    print(f"{'='*60}")
    
    # Key metrics at the top
    print(f"TOUR GROWTH:")
    print(f"   Shows: {comparison['shows_difference']:+d} ({comparison['shows_change_percent']:+.1f}%)")
    print(f"   Countries: {comparison['country_expansion']:+d}")
    
    # Geographic expansion
    if comparison['new_cities']:
        print(f"\nNEW CITIES ({len(comparison['new_cities'])}):")
        cities_per_line = 6
        for i in range(0, len(comparison['new_cities']), cities_per_line):
            cities_chunk = comparison['new_cities'][i:i+cities_per_line]
            print(f"   {' | '.join(cities_chunk)}")
    
    if comparison['lost_cities']:
        print(f"\nCITIES NO LONGER VISITED ({len(comparison['lost_cities'])}):")
        cities_per_line = 6
        for i in range(0, len(comparison['lost_cities']), cities_per_line):
            cities_chunk = comparison['lost_cities'][i:i+cities_per_line]
            print(f"   {' | '.join(cities_chunk)}")
    
    if comparison['repeated_cities']:
        print(f"\nCITIES VISITED BOTH YEARS ({len(comparison['repeated_cities'])}):")
        cities_per_line = 6
        for i in range(0, len(comparison['repeated_cities']), cities_per_line):
            cities_chunk = comparison['repeated_cities'][i:i+cities_per_line]
            print(f"   {' | '.join(cities_chunk)}")
    
    if comparison['new_countries']:
        print(f"\nNEW COUNTRIES:")
        print(f"   {' | '.join(comparison['new_countries'])}")
    
    if comparison['lost_countries']:
        print(f"\nCOUNTRIES NO LONGER VISITED:")
        print(f"   {' | '.join(comparison['lost_countries'])}")
    
    if comparison['repeated_venues']:
        print(f"\nREPEATED VENUES ({len(comparison['repeated_venues'])}):")
        venues_per_line = 3
        for i in range(0, len(comparison['repeated_venues']), venues_per_line):
            venues_chunk = comparison['repeated_venues'][i:i+venues_per_line]
            print(f"   {' | '.join(venues_chunk)}")
    
    print("-" * 60)

def find_tour_evolution(multi_year_data: Dict[int, List[Dict]]) -> Dict:
    """
    Track how their touring has evolved over multiple years
    
    Args:
        multi_year_data: Dictionary mapping years to show data lists
        
    Returns:
        Dictionary with evolution statistics
    """
    yearly_stats = {}
    
    for year, shows in multi_year_data.items():
        if not shows:  # Skip years with no data
            continue
            
        # Calculate average setlist length (if setlist data available)
        total_setlist_length = 0
        shows_with_setlist = 0
        for show in shows:
            if 'setlist' in show and show['setlist']:
                total_setlist_length += len(show['setlist'])
                shows_with_setlist += 1
        
        avg_setlist_length = total_setlist_length / shows_with_setlist if shows_with_setlist > 0 else 0
        
        yearly_stats[year] = {
            'total_shows': len(shows),
            'countries': len(set([s.get('country') for s in shows if s.get('country')])),
            'cities': len(set([s.get('city') for s in shows if s.get('city')])),
            'venues': len(set([s.get('venue') for s in shows if s.get('venue')])),
            'avg_setlist_length': avg_setlist_length,
            'shows_with_setlist_data': shows_with_setlist
        }
    
    return yearly_stats

def print_tour_evolution(evolution: Dict):
    """Pretty print tour evolution analysis"""
    print(f"\n{'='*70}")
    print(f"  TOUR EVOLUTION ANALYSIS")
    print(f"{'='*70}")
    
    # Header with better spacing
    print(f"{'YEAR':<6} {'SHOWS':<8} {'COUNTRIES':<12} {'CITIES':<10} {'VENUES':<10} {'AVG SETLIST':<12}")
    print(f"{'-'*6} {'-'*8} {'-'*12} {'-'*10} {'-'*10} {'-'*12}")
    
    for year in sorted(evolution.keys()):
        stats = evolution[year]
        setlist_str = f"{stats['avg_setlist_length']:.1f}" if stats['avg_setlist_length'] > 0 else "N/A"
        print(f"{year:<6} {stats['total_shows']:<8} {stats['countries']:<12} {stats['cities']:<10} {stats['venues']:<10} {setlist_str:<12}")
    
    # Calculate trends with better formatting
    years = sorted(evolution.keys())
    if len(years) >= 2:
        first_year, last_year = years[0], years[-1]
        first_stats, last_stats = evolution[first_year], evolution[last_year]
        
        print(f"\nTRENDS FROM {first_year} TO {last_year}:")
        show_change = last_stats['total_shows'] - first_stats['total_shows']
        country_change = last_stats['countries'] - first_stats['countries']
        
        print(f"   Shows: {show_change:+d}")
        print(f"   Countries: {country_change:+d}")
        
        if first_stats['avg_setlist_length'] > 0 and last_stats['avg_setlist_length'] > 0:
            setlist_change = last_stats['avg_setlist_length'] - first_stats['avg_setlist_length']
            print(f"   Avg Setlist Length: {setlist_change:+.1f} songs")
    
    print("-" * 70)

def main():
    """Main function with command line argument support"""
    parser = argparse.ArgumentParser(description='King Gizzard Setlist Analysis Tool')
    parser.add_argument('--year', type=int, help='Analyze a single year')
    parser.add_argument('--years', nargs='+', type=int, help='Analyze multiple years (e.g. --years 2022 2023 2024)')
    parser.add_argument('--compare', nargs=2, type=int, metavar=('YEAR1', 'YEAR2'), 
                       help='Compare two specific years (e.g. --compare 2023 2024)')
    parser.add_argument('--evolution', nargs='+', type=int, 
                       help='Show evolution across multiple years (e.g. --evolution 2020 2021 2022 2023 2024)')
    parser.add_argument('--setlist', type=int, help='View setlist for a specific show ID')
    parser.add_argument('--interactive', action='store_true', help='Interactive setlist viewer mode')
    
    args = parser.parse_args()
    
    # Store show data for interactive mode
    all_show_data = []
    
    # If no arguments provided, run default analysis
    if not any([args.year, args.years, args.compare, args.evolution, args.setlist, args.interactive]):
        print("No arguments provided. Running default analysis for 2024...")
        args.year = 2024
    
    # Single year analysis
    if args.year:
        shows_data = fetch_setlists_for_year(args.year)
        if shows_data:
            all_show_data.extend(shows_data)  # Store for interactive mode
            analysis = analyze_shows(shows_data, args.year)
            print_analysis(analysis)
    
    # Multiple years analysis
    if args.years:
        print(f"\n{'='*50}")
        print(f"MULTI-YEAR ANALYSIS: {', '.join(map(str, args.years))}")
        print("="*50)
        
        all_shows_data = {}
        all_analyses = {}
        
        for year in args.years:
            shows_data = fetch_setlists_for_year(year)
            if shows_data:
                all_show_data.extend(shows_data)  # Store for interactive mode
                all_shows_data[year] = shows_data
                analysis = analyze_shows(shows_data, year)
                all_analyses[year] = analysis
                print_analysis(analysis)
            
            if year != args.years[-1]:
                time.sleep(0.5)
        
        # Show summary
        if all_analyses:
            total_shows = sum(a['total_shows'] for a in all_analyses.values())
            all_countries = set()
            all_cities = set()
            
            for analysis in all_analyses.values():
                all_countries.update(analysis['countries'])
                all_cities.update(analysis['cities'])
            
            print(f"\n{'='*60}")
            print(f"  OVERALL SUMMARY ({min(args.years)}-{max(args.years)})")
            print(f"{'='*60}")
            print(f"TOTALS:")
            print(f"   Shows: {total_shows}")
            print(f"   Countries: {len(all_countries)}")
            print(f"   Cities: {len(all_cities)}")
            print(f"\nALL COUNTRIES:")
            print(f"   {', '.join(sorted(all_countries))}")
            print("-" * 60)
    
    # Compare two specific years
    if args.compare:
        year1, year2 = args.compare
        print(f"\n{'='*50}")
        print(f"COMPARING {year1} vs {year2}")
        print("="*50)
        
        shows_data1 = fetch_setlists_for_year(year1)
        time.sleep(0.5)
        shows_data2 = fetch_setlists_for_year(year2)
        
        if shows_data1 and shows_data2:
            all_show_data.extend(shows_data1 + shows_data2)  # Store for interactive mode
            comparison = compare_years(shows_data1, shows_data2, year1, year2)
            print_year_comparison(comparison)
        else:
            print("Error: Could not fetch data for one or both years")
    
    # Evolution analysis
    if args.evolution:
        print(f"\n{'='*50}")
        print(f"TOUR EVOLUTION: {args.evolution[0]}-{args.evolution[-1]}")
        print("="*50)
        
        all_shows_data = {}
        
        for year in args.evolution:
            shows_data = fetch_setlists_for_year(year)
            if shows_data:
                all_show_data.extend(shows_data)  # Store for interactive mode
                all_shows_data[year] = shows_data
            time.sleep(0.5)
        
        if len(all_shows_data) >= 2:
            evolution = find_tour_evolution(all_shows_data)
            print_tour_evolution(evolution)
        else:
            print("Error: Need at least 2 years of data for evolution analysis")
    
    # View specific setlist
    if args.setlist:
        setlist_data = fetch_show_setlist(args.setlist)
        if setlist_data:
            print_setlist(setlist_data)
    
    # Interactive setlist viewer
    if args.interactive:
        if all_show_data:
            # Sort shows by date for better organization
            all_show_data.sort(key=lambda x: x.get('showdate', ''), reverse=True)
            interactive_setlist_viewer(all_show_data)
        else:
            print("No show data available. Please run an analysis first (--year, --years, --compare, or --evolution)")
    
    # Offer interactive mode after analysis
    if not args.interactive and all_show_data and not args.setlist:
        response = input(f"\nWould you like to view setlists interactively? (y/n): ").strip().lower()
        if response in ['y', 'yes']:
            # Sort shows by date for better organization
            all_show_data.sort(key=lambda x: x.get('showdate', ''), reverse=True)
            interactive_setlist_viewer(all_show_data)

if __name__ == "__main__":
    main()