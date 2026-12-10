import requests, json, os, sys
from urllib.parse import urljoin
from bs4 import BeautifulSoup

BASE = "https://egy.voxcinemas.com"
URL = BASE + "/movies/whatson"
TOKEN = os.environ["TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
FILE = "seen.json"

html = requests.get(URL, timeout=20, headers={"User-Agent": "Mozilla/5.0"}).text
soup = BeautifulSoup(html, "html.parser")

SKIP = ("/movies/whatson", "/movies/comingsoon")

movies = {}
for a in soup.select('a[href*="/movies/"]'):
    href = a["href"].split("#")[0]
    if href.rstrip("/").endswith(SKIP) or href.rstrip("/").endswith("/movies"):
        continue
    link = urljoin(BASE, href)
    h = a.find_previous(["h2", "h3"])
    name = a.get("title") or (h.get_text(strip=True) if h else a.get_text(strip=True))
    if name and link not in movies:
        movies[link] = name

print("لقيت", len(movies), "فيلم")

# الأفلام اللي اتبعتت قبل كده
if os.path.exists(FILE):
    with open(FILE, encoding="utf-8") as f:
        seen = json.load(f)
else:
    seen = {}

new = {k: v for k, v in movies.items() if k not in seen}

for link, name in new.items():
    r = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": f"🎬 فيلم جديد: {name}\n{link}"},
        timeout=20,
    )
    if r.ok:
        seen[link] = name
    else:
        print("فشل الإرسال:", r.text, file=sys.stderr)

with open(FILE, "w", encoding="utf-8") as f:
    json.dump(seen, f, ensure_ascii=False, indent=2)

print("جديد:", len(new))
