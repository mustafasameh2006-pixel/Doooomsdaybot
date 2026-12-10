
import requests, json, os, sys
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE = "https://egy.voxcinemas.com"
URL = BASE + "/ar/movies/whatson"
TOKEN = os.environ["TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
FILE = "seen.json"

# Retry settings
session = requests.Session()

retry = Retry(
    total=3,
    connect=3,
    read=3,
    backoff_factor=2,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"]
)

session.mount("https://", HTTPAdapter(max_retries=retry))

# Fetch movies
try:
    response = session.get(
        URL,
        timeout=(10, 60),
        headers={"User-Agent": "Mozilla/5.0"}
    )

    response.raise_for_status()
    html = response.text

    print("VOX status:", response.status_code)
    print("Page title:", BeautifulSoup(html, "html.parser").title)

except requests.exceptions.RequestException as e:
    print("VOX website unavailable:", e)
    sys.exit(1)

soup = BeautifulSoup(html, "html.parser")

SKIP = ("/movies/whatson", "/movies/comingsoon")

movies = {}

for a in soup.select('a[href*="/movies/"]'):
    href = a.get("href", "").split("#")[0]

    if not href:
        continue

    if href.rstrip("/").endswith(SKIP) or href.rstrip("/").endswith("/movies"):
        continue

    link = urljoin(BASE, href)

    h = a.find_previous(["h2", "h3"])

    name = a.get("title") or (
        h.get_text(strip=True) if h else a.get_text(strip=True)
    )

    if name and link not in movies:
        movies[link] = name

print("VOX movies found:", len(movies))

# Stop if no movies were detected
if not movies:
    print("ERROR: No movies found. Check VOX HTML structure.")
    sys.exit(1)

# Load previously sent movies
if os.path.exists(FILE):
    with open(FILE, encoding="utf-8") as f:
        seen = json.load(f)
else:
    seen = {}

new = {k: v for k, v in movies.items() if k not in seen}

print("New movies:", len(new))

# Send Telegram notifications
sent_count = 0

for link, name in new.items():
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage",
            data={
                "chat_id": CHAT_ID,
                "text": f"🎬 فيلم جديد: {name}\n{link}"
            },
            timeout=(10, 30)
        )

        r.raise_for_status()
        result = r.json()

        if result.get("ok"):
            seen[link] = name
            sent_count += 1
            print("Sent:", name)
        else:
            print("Telegram failed:", result)

    except requests.exceptions.RequestException as e:
        print("Telegram error:", e, file=sys.stderr)

# Save successfully sent movies
with open(FILE, "w", encoding="utf-8") as f:
    json.dump(seen, f, ensure_ascii=False, indent=2)

print("Successfully sent:", sent_count)
print("Total saved movies:", len(seen))
