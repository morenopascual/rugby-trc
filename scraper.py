import requests
from bs4 import BeautifulSoup
import json
import os
from datetime import datetime

# Configuration
CATEGORIES = {
    "Senior Masculino": "https://rugbymadrid.matchready.es/es/public/calendar/59/1/combined/",
    "Senior Femenino": "https://rugbymadrid.matchready.es/es/public/calendar/65/147/combined/",
    "Sub 18": "https://rugbymadrid.matchready.es/es/public/calendar/65/128/combined/",
    "Sub 16": "https://rugbymadrid.matchready.es/es/public/calendar/65/48/combined/",
    "Sub 14": "https://rugbymadrid.matchready.es/es/public/calendar/65/275/combined/"
}

# We use simplified keywords to match team names
TEAMS_TO_FILTER = ["Torrelodones"]

def scrape_category(name, url):
    print(f"Scraping {name}...")
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    try:
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code != 200:
            print(f"  Failed to fetch {url} - Status: {response.status_code}")
            return None
    except Exception as e:
        print(f"  Error fetching {url}: {e}")
        return None

    soup = BeautifulSoup(response.content, 'html.parser')
    
    data = {
        "category": name,
        "results": [],
        "next_match": None,
        "standings": []
    }

    # 1. Parse Matches
    match_rows = soup.select('tr.eventRow')
    category_results = []
    category_future_matches = []
    
    now = datetime.now()

    for row in match_rows:
        tds = row.select('td')
        if len(tds) < 6:
            continue
            
        # Position 1: Local Team | Position 5: Visitor Team
        local_name = tds[1].get_text(" ", strip=True).split('Árbitro:')[0].strip()
        visitor_name = tds[5].get_text(" ", strip=True).split('Campo:')[0].strip()
        
        # Check if it's our team (Torrelodones specific)
        is_our_match = any(t.lower() in local_name.lower() or t.lower() in visitor_name.lower() for t in TEAMS_TO_FILTER)
        
        if not is_our_match:
            continue

        # Date and Time (Position 0)
        date_text = tds[0].get_text(" ", strip=True)
        date_parts = date_text.split()
        date_str = date_parts[0] if len(date_parts) > 0 else ""
        time_str = date_parts[1] if len(date_parts) > 1 else ""

        # Parse match date for comparison
        match_dt = None
        try:
            match_dt = datetime.strptime(f"{date_str} {time_str}", "%d/%m/%Y %H:%M")
        except:
            pass

        # Score (Position 3)
        score = tds[3].get_text(" ", strip=True)
        row_text = row.get_text(" ", strip=True)
        
        is_postponed = "Aplazado" in row_text or "Aplazado" in score
        
        # A match is ended if it has a score or the date is clearly in the past, or it is explicitly postponed
        is_ended = 'eventEnded' in row.get('class', []) or (score and '-' in score and score.strip() != '-') or is_postponed
        
        # Location (Usually in Position 5 with "Campo:")
        location = ""
        location_small = tds[5].select_one('small.text-success')
        if location_small:
            location = location_small.get_text(strip=True)

        if time_str == "00:00":
            display_time = "PENDIENTE"
        else:
            display_time = time_str

        match_info = {
            "date": date_str,
            "time": display_time,
            "local": local_name,
            "visitor": visitor_name,
            "score": score,
            "location": location,
            "is_ended": is_ended,
            "_dt": match_dt # Internal helper for sorting
        }

        if is_ended:
            # For results: if it has no score but is marked as ended or is in the past, show as "Aplazado"
            if not score or score.strip() == '-' or score.strip() == '':
                match_info["score"] = "Aplazado"
            category_results.append(match_info)
        else:
            # For matches that are NOT ended
            if match_dt and match_dt < now:
                # Past but no score -> Move to results as "Aplazado"
                if not score or score.strip() == '-' or score.strip() == '':
                    match_info["score"] = "Aplazado"
                category_results.append(match_info)
            else:
                # Future match, not ended, not postponed
                category_future_matches.append(match_info)

    # Cleanup internal helpers in results
    for r in category_results:
        if "_dt" in r: del r["_dt"]

    # Sort results or take last 5.
    data["results"] = category_results[-5:][::-1]
    
    # For next match: sort all future candidates by date
    if category_future_matches:
        category_future_matches.sort(key=lambda x: x["_dt"] if x["_dt"] else datetime.max)
        # Remove internal helper _dt
        next_m = category_future_matches[0]
        del next_m["_dt"]
        data["next_match"] = next_m

    # 2. Parse Standings
    standings_tab = soup.select_one('#classificationTab')
    if standings_tab:
        rows = standings_tab.select('table tbody tr')
        for row in rows:
            tds = row.select('td')
            if len(tds) < 14:
                continue
            
            team_td = tds[1]
            team_name = team_td.get_text(" ", strip=True)
            
            standing = {
                "pos": tds[0].get_text(strip=True),
                "team": team_name,
                "played": tds[2].get_text(strip=True),
                "won": tds[3].get_text(strip=True),
                "drawn": tds[4].get_text(strip=True),
                "lost": tds[5].get_text(strip=True),
                "points": tds[13].get_text(strip=True)
            }
            data["standings"].append(standing)

    return data

def main():
    all_data = []
    total_found = 0
    for name, url in CATEGORIES.items():
        cat_data = scrape_category(name, url)
        if cat_data:
            all_data.append(cat_data)
            total_found += len(cat_data["results"])
            if cat_data["next_match"]:
                total_found += 1
    
    output_data = {
        "last_updated": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "categories": all_data
    }
    
    with open('data.json', 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=4)
        
    # También guardar como .js para evitar problemas de CORS al abrir localmente
    js_content = f"const rugbyAppData = {json.dumps(output_data, ensure_ascii=False, indent=4)};"
    with open('data.js', 'w', encoding='utf-8') as f:
        f.write(js_content)

    print(f"Scraping completado. Se encontraron {total_found} partidos relevantes. Datos guardados en data.json y data.js")

if __name__ == "__main__":
    main()
