import os
import requests
from dotenv import load_dotenv

load_dotenv()
TMDB_ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN")

print(f"1. Token Loaded: {TMDB_ACCESS_TOKEN[:20]}..." if TMDB_ACCESS_TOKEN else "1. Token is NONE!")
print(f"2. Token Length: {len(TMDB_ACCESS_TOKEN) if TMDB_ACCESS_TOKEN else 0}")
print()

headers = {
    "accept": "application/json",
    "Authorization": f"Bearer {TMDB_ACCESS_TOKEN}"
}

try:
    url = "https://api.themoviedb.org/3/movie/19995"
    response = requests.get(url, headers=headers, timeout=10)
    print(f"3. Status Code: {response.status_code}")
    data = response.json()
    print(f"4. Movie Title: {data.get('title')}")
    print(f"5. Poster Path: {data.get('poster_path')}")
    print(f"6. Full Poster URL: https://image.tmdb.org/t/p/w500{data.get('poster_path')}")
except Exception as e:
    print(f"3. ERROR: {e}")