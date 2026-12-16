"""Collects biology, exam and wildlife headlines from public RSS feeds into data/news.json.
Only titles, links, source names and times are kept. Standard library only."""
import html, json, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "news.json"
g = lambda q: "https://news.google.com/rss/search?q=" + urllib.parse.quote(q) + "&hl=en-IN&gl=IN&ceid=IN:en"
FEEDS = [
    ("Phys.org", "https://phys.org/rss-feed/biology-news/", ["research"]),
    ("ScienceDaily", "https://www.sciencedaily.com/rss/plants_animals.xml", ["research"]),
    ("Mongabay India", "https://india.mongabay.com/feed/", ["wild"]),
    ("The Hindu", "https://www.thehindu.com/sci-tech/science/feeder/default.rss", ["?"]),
    ("Quanta Magazine", "https://www.quantamagazine.org/feed/", ["?"]),
    ("", g('"CSIR NET" ("life sciences" OR NTA OR JRF) when:10d'), ["net"]),
    ("", g('"NEET UG" (2027 OR NTA OR NMC) when:5d'), ["neet"]),
    ("", g('CBSE "class 12" (board exam OR biology OR syllabus) when:7d'), ["boards"]),
    ("", g('NCERT (biology OR textbook) "class 11" OR "class 12" when:14d'), ["boards"]),
    ("", g('"new species" India (discovered OR described) when:14d'), ["wild"]),
    ("", g('India (tiger OR cheetah OR bustard OR vulture OR elephant) conservation when:5d'), ["wild"]),
    ("", g('ICMR OR "health ministry" India (vaccine OR virus OR outbreak) when:5d'), ["health"]),
    ("", g('"PGT" OR "TGT" OR "assistant professor" (biology OR zoology OR botany) recruitment when:14d'), ["teach"]),
]
OUT2 = OUT.with_name("gazette.json")
tp = lambda t, hi=False: f"https://news.google.com/rss/headlines/section/topic/{t}?" + ("hl=hi&gl=IN&ceid=IN:hi" if hi else "hl=en-IN&gl=IN&ceid=IN:en")
# the comic newspaper: general news, one section each
PAPER = [
    ("", tp("NATION"), "india"), ("The Hindu", "https://www.thehindu.com/news/national/feeder/default.rss", "india"),
    ("", tp("WORLD"), "world"), ("BBC News", "https://feeds.bbci.co.uk/news/world/rss.xml", "world"),
    ("", tp("BUSINESS"), "money"), ("", tp("SPORTS"), "sport"), ("", tp("SCIENCE"), "science"), ("", tp("TECHNOLOGY"), "science"),
    ("", tp("ENTERTAINMENT"), "cinema"), ("", tp("HEALTH"), "health"), ("", "https://news.google.com/rss?hl=hi&gl=IN&ceid=IN:hi", "hindi"), ("", tp("NATION", True), "hindi"),
]
RULES = [
    ("net", r"CSIR[- ](UGC[- ])?NET|\bJRF\b|DBT[- ]BET|\bGATE\b.*(life|biotech)"),
    ("neet", r"\bNEET[- ]?(UG)?\b(?!.*\bPG\b)"),
    ("boards", r"\bCBSE\b|\bNCERT\b|board exam"),
    ("wild", r"species|tiger|cheetah|elephant|bustard|vulture|wildlife|sanctuar|national park|coral|forest|bird|snake|frog|biodiversity"),
    ("health", r"vaccin|virus|outbreak|cancer|tubercul|malaria|dengue|diabetes|ICMR|antibiotic"),
    ("research", r"\bgene|genom|\bDNA\b|\bRNA\b|protein|\bcells?\b|CRISPR|evolution|fossil|brain|bacteri|microb|enzyme|photosynth|neuron|embryo"),
    ("teach", r"\b[PT]GT\b|assistant professor|teacher recruitment|\bCTET\b|\bKVS\b|\bNVS\b"),
]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; biology-headlines/1.0)", "Accept": "application/rss+xml, application/xml, text/xml, */*"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(6_000_000)

def when(s):
    if not s:
        return None
    try:
        d = parsedate_to_datetime(s)
    except Exception:
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)

def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def tag(title, url, base):
    cats = set(base)
    for name, pat in RULES:
        if re.search(pat, title, re.I):
            cats.add(name)
    if "?" in cats:
        cats.discard("?")
        if not cats:
            return []
    return sorted(cats)

def parse(raw, source, base, plain=False):
    out = []
    if b"<!DOCTYPE" in raw[:2000].upper() and b"<RSS" not in raw[:4000].upper():
        return out
    root = ET.fromstring(raw)
    nodes = [e for e in root.iter() if e.tag.split("}")[-1] in ("item", "entry")]
    for n in nodes:
        f = {}
        for c in n:
            k = c.tag.split("}")[-1]
            if k == "link" and c.get("href"):
                if c.get("rel") in (None, "alternate"):
                    f.setdefault("link", c.get("href"))
            elif k not in f:
                f[k] = "".join(c.itertext()).strip()
        title, link = clean(f.get("title")), (f.get("link") or "").strip()
        d = when(f.get("pubDate") or f.get("published") or f.get("updated") or f.get("date"))
        src = source or clean(f.get("source")) or "Google News"
        if not source and title.endswith(" - " + src):
            title = title[: -len(src) - 3]
        cats = (base if plain else tag(title, link, base)) if title else []
        if cats and re.match(r"https?://", link) and d:
            out.append({"t": title[:240], "u": link, "s": src[:60], "d": d.strftime("%Y-%m-%dT%H:%M:%SZ"), "c": cats[0] if plain else cats})
    return out

def one(feed):
    src, url, base = feed
    try:
        items = parse(get(url), src, base)
        print(f"{len(items):3d}  {url[:90]}")
        return items
    except Exception as e:
        print(f"FAIL {url[:90]}  {type(e).__name__}: {e}")
        return []

def merge(new, old, now=None):
    now = now or datetime.now(timezone.utc)
    lo, hi = (now - timedelta(days=21)), (now + timedelta(hours=6))
    seen, titles, out = {}, {}, []
    for x in new + old:
        d = when(x.get("d"))
        if not d or not (lo <= d <= hi):
            continue
        tk = re.sub(r"[^a-z0-9]", "", x["t"].lower())[:90]
        hitx = seen.get(x["u"]) or titles.get(tk)
        if hitx:
            hitx["c"] = sorted(set(hitx["c"]) | set(x["c"]))
            continue
        x = dict(x)
        seen[x["u"]] = titles[tk] = x
        out.append(x)
    out.sort(key=lambda x: x["d"], reverse=True)
    return out[:260]

def paper():
    """Newest headlines for each section, no more than four from one source in a section."""
    old = []
    if OUT2.exists():
        try:
            old = json.loads(OUT2.read_text("utf-8")).get("items", [])
        except Exception:
            pass
    def read(f):
        try:
            l = parse(get(f[1]), f[0], [f[2]], plain=True)
            print(f"{len(l):3d}  {f[2]:8s} {f[1][:80]}")
            return l
        except Exception as e:
            print(f"FAIL {f[2]} {f[1][:80]}  {type(e).__name__}: {e}")
            return []
    with ThreadPoolExecutor(6) as ex:
        got = [x for l in ex.map(read, PAPER) for x in l]
    if not got:
        print("No paper today, keeping the old one.")
        return
    now, out, seen = datetime.now(timezone.utc), [], set()
    for sec in dict.fromkeys(p[2] for p in PAPER):
        per, n = {}, 0
        # feeds list the bigger stories first, so order is kept within a day
        l = [x for x in got if x["c"] == sec] or [x for x in old if x["c"] == sec]
        l = [x for x in l if now - timedelta(days=3) <= when(x["d"]) <= now + timedelta(hours=2)]
        for x in l:
            k = re.sub(r"\W", "", x["t"].lower())[:70]
            if k in seen or per.get(x["s"], 0) >= 4 or n >= 34:
                continue
            seen.add(k); per[x["s"]] = per.get(x["s"], 0) + 1; n += 1
            out.append(x)
    OUT2.write_text(json.dumps({"updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "items": out}, ensure_ascii=False, indent=0), "utf-8")
    print(len(out), "headlines in the gazette")

def main():
    paper()
    old = []
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text("utf-8")).get("items", [])
        except Exception:
            pass
    with ThreadPoolExecutor(6) as ex:
        new = [x for l in ex.map(one, FEEDS) for x in l]
    if not new:
        sys.exit("No feed answered, keeping the old file.")
    items = merge(new, old)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "items": items}, ensure_ascii=False, indent=0), "utf-8")
    print(len(items), "headlines saved")

if __name__ == "__main__":
    main()
