# Search, page extraction, and local evidence selection.

import math
import ipaddress
import socket
from collections import Counter
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

WIKI = "https://en.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "FreeAssistant/0.3 (local desktop reader; user-requested queries)"}


class PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "nav", "svg"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "nav", "svg"):
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def plain_text(html):
    parser = PageText()
    parser.feed(html)
    parser.close()
    return " ".join(" ".join(parser.parts).split())


def check_url(url):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Use an http or https URL.")
    return parsed


def public_url(url):
    parsed = check_url(url)
    if parsed.username is not None or parsed.password is not None or parsed.port not in (None, 80, 443):
        raise ValueError("Use a public website without login credentials or custom ports.")
    for address in socket.getaddrinfo(parsed.hostname, parsed.port or 443, type=socket.SOCK_STREAM):
        ip = ipaddress.ip_address(address[4][0])
        if not ip.is_global or ip.is_multicast:
            raise ValueError("The web reader accepts public websites only.")


class PublicRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_page(url):
    public_url(url)
    request = urllib.request.Request(url, headers=HEADERS)
    opener = urllib.request.build_opener(PublicRedirect)
    with opener.open(request, timeout=20) as response:
        kind = response.headers.get_content_type()
        if kind not in ("text/html", "text/plain"):
            raise ValueError("Only HTML and plain text pages are supported.")
        charset = response.headers.get_content_charset() or "utf-8"
        content = response.read(1_000_000).decode(charset, errors="replace")
    return plain_text(content) if kind == "text/html" else content.strip()


def get_json(endpoint, params):
    url = endpoint + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=20) as response:
        data = json.loads(response.read(500_000))
    if "error" in data:
        raise ValueError(str(data["error"])[:300])
    return data


def search_web(query):
    base = os.getenv("SEARXNG_URL", "").strip().rstrip("/")
    if base:
        parsed = check_url(base)
        if parsed.query or parsed.fragment:
            raise ValueError("SEARXNG_URL must be a base URL.")
        data = get_json(base + "/search", {"q": query, "format": "json"})
        return [{"title": str(x.get("title", ""))[:250], "url": str(x.get("url", ""))[:1000],
                 "text": plain_text(str(x.get("content", "")))[:1000]}
                for x in data["results"][:5] if x.get("content")]

    data = get_json(WIKI, {"action": "query", "list": "search", "srsearch": query,
                           "srlimit": 5, "format": "json"})
    hits = data["query"]["search"][:5]
    if not hits:
        return []
    # Fetch all introductions in one extra request. Keep the original matching
    # snippets too, since they may mention a detail missing from the introduction.
    try:
        details = get_json(WIKI, {
            "action": "query", "format": "json", "prop": "extracts",
            "pageids": "|".join(str(hit["pageid"]) for hit in hits),
            "exintro": 1, "explaintext": 1, "exlimit": 5, "exchars": 1000,
        })
        pages = details["query"]["pages"]
    except (OSError, ValueError, LookupError, TypeError):
        pages = {}
    results = []
    for hit in hits:
        page_id = str(hit["pageid"])
        intro = pages.get(page_id, {}).get("extract", "")[:1000]
        snippet = plain_text(hit.get("snippet", ""))[:400]
        results.append({"title": hit["title"], "url": "https://en.wikipedia.org/?curid=" + page_id,
                        "text": (intro + "\n" + snippet).strip()})
    return results


STOP = set("the a and are is or on for this in it that to of what with which do why does how "
           "i me please from summarize about explain tell can you".split())


def terms(text):
    return [w for w in re.findall(r"\w+", text.casefold()) if w not in STOP]


def passages(text, query, limit=7000):
    """Rank overlapping blocks with BM25-style term weights and retain document order."""
    if len(text) <= limit:
        return text
    width = min(1100, limit)
    blocks = [text[i:i + width] for i in range(0, len(text) - 100, width - 100)]
    keys = set(terms(query))
    counts = [Counter(w for w in terms(block) if w in keys) for block in blocks]
    df = Counter(w for count in counts for w in count)
    scores = [sum(math.log(1 + (len(blocks) - df[w] + 0.5) / (df[w] + 0.5))
                  * 2.2 * n / (1.2 + n) for w, n in count.items()) for count in counts]
    k = min(len(blocks), max(1, limit // width))
    if any(scores):
        selected = sorted(range(len(blocks)), key=scores.__getitem__, reverse=True)[:k]
    else:
        selected = [round(i * (len(blocks) - 1) / max(1, k - 1)) for i in range(k)]
    return "\n[...]\n".join(blocks[i] for i in sorted(selected))
