"""
ResearchGenie - Academic Citation Service
Fetches real, verified academic citations from Semantic Scholar Graph API
with automatic fallback to Crossref REST API.
Formats citations according to strict IEEE standards.
"""

import os
import re
import time
import json
import logging
import sqlite3
from typing import List, Dict, Any, Optional
import requests
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("researchgenie.citation_service")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] [Citation Service] %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

# In-memory 24-hour cache: topic_key -> (timestamp, list_of_ref_dicts)
_MEMORY_CACHE: Dict[str, tuple] = {}
CACHE_TTL_SECONDS = 86400  # 24 hours

STOP_WORDS = {
    'a', 'about', 'above', 'after', 'again', 'against', 'all', 'am', 'an', 'and', 'any', 'are',
    'as', 'at', 'be', 'because', 'been', 'before', 'being', 'below', 'between', 'both', 'but',
    'by', 'could', 'did', 'do', 'does', 'doing', 'down', 'during', 'each', 'few', 'for', 'from',
    'further', 'had', 'has', 'have', 'having', 'he', 'her', 'here', 'hers', 'herself', 'him',
    'himself', 'his', 'how', 'i', 'if', 'in', 'into', 'is', 'it', 'its', 'itself', 'just', 'me',
    'more', 'most', 'my', 'myself', 'no', 'nor', 'not', 'now', 'of', 'off', 'on', 'once', 'only',
    'or', 'other', 'our', 'ours', 'ourselves', 'out', 'over', 'own', 'same', 'she', 'should',
    'so', 'some', 'such', 'than', 'that', 'the', 'their', 'theirs', 'them', 'themselves', 'then',
    'there', 'these', 'they', 'this', 'those', 'through', 'to', 'too', 'under', 'until', 'up',
    'very', 'was', 'we', 'were', 'what', 'when', 'where', 'which', 'while', 'who', 'whom', 'why',
    'will', 'with', 'would', 'you', 'your', 'yours', 'yourself', 'yourselves',
    'using', 'based', 'via', 'toward', 'towards', 'approach', 'study', 'analysis', 'system',
    'systems', 'method', 'methods', 'framework', 'frameworks'
}

def is_kannada(text_or_subject: str) -> bool:
    """Check if topic or subject contains Kannada characters or is the Kannada discipline."""
    if not text_or_subject:
        return False
    if "kannada" in text_or_subject.lower():
        return True
    return any(0x0C80 <= ord(c) <= 0x0CFF for c in text_or_subject)

def _get_db_connection():
    """Retrieve database connection for persistent caching."""
    try:
        from database import DATABASE_PATH
        conn = sqlite3.connect(DATABASE_PATH)
        conn.row_factory = sqlite3.Row
        return conn
    except Exception:
        return None

def _init_cache_table():
    """Ensure SQLite table for reference caching exists."""
    conn = _get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reference_cache (
                    topic_key TEXT PRIMARY KEY,
                    data_json TEXT NOT NULL,
                    cached_at REAL NOT NULL
                )
            """)
            conn.commit()
        except Exception as e:
            logger.debug("Could not initialize reference_cache table: %s", e)
        finally:
            conn.close()

# Initialize cache table on module load
_init_cache_table()

def _get_cached_references(topic_key: str) -> Optional[List[Dict[str, Any]]]:
    """Retrieve cached references from memory or SQLite if fresher than 24 hours."""
    now = time.time()
    # 1. Check in-memory cache
    if topic_key in _MEMORY_CACHE:
        cached_time, data = _MEMORY_CACHE[topic_key]
        if now - cached_time < CACHE_TTL_SECONDS:
            logger.info("Found valid in-memory cached references for topic.")
            return data

    # 2. Check SQLite cache
    conn = _get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT data_json, cached_at FROM reference_cache WHERE topic_key = ?", (topic_key,))
            row = cursor.fetchone()
            if row:
                cached_at = row["cached_at"]
                if now - cached_at < CACHE_TTL_SECONDS:
                    data = json.loads(row["data_json"])
                    _MEMORY_CACHE[topic_key] = (cached_at, data)
                    logger.info("Found valid SQLite cached references for topic.")
                    return data
        except Exception as e:
            logger.debug("Error reading SQLite reference cache: %s", e)
        finally:
            conn.close()
    return None

def _save_cached_references(topic_key: str, data: List[Dict[str, Any]]):
    """Save references to memory and SQLite cache."""
    now = time.time()
    _MEMORY_CACHE[topic_key] = (now, data)
    conn = _get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            data_json = json.dumps(data)
            cursor.execute("""
                INSERT OR REPLACE INTO reference_cache (topic_key, data_json, cached_at)
                VALUES (?, ?, ?)
            """, (topic_key, data_json, now))
            conn.commit()
        except Exception as e:
            logger.debug("Error writing to SQLite reference cache: %s", e)
        finally:
            conn.close()

def format_author_name(author: Any) -> str:
    """Format single author to initials-first IEEE style (e.g., 'A. B. Author')."""
    if isinstance(author, dict):
        given = author.get("given", "").strip()
        family = author.get("family", "").strip()
        if given and family:
            initials = " ".join(f"{part[0].upper()}." for part in re.split(r'[\s\-]+', given) if part)
            return f"{initials} {family}".strip()
        name = author.get("name", "").strip()
    else:
        name = str(author).strip()

    if not name:
        return ""

    # "Family, Given"
    if "," in name:
        parts = [p.strip() for p in name.split(",", 1)]
        family = parts[0]
        given = parts[1]
        initials = " ".join(f"{part[0].upper()}." for part in re.split(r'[\s\-]+', given) if part)
        return f"{initials} {family}".strip() if initials else family

    tokens = name.split()
    if len(tokens) == 1:
        return tokens[0]

    family = tokens[-1]
    given_tokens = tokens[:-1]
    initials = []
    for t in given_tokens:
        clean_t = t.rstrip('.')
        if len(clean_t) == 1:
            initials.append(f"{clean_t.upper()}.")
        elif "-" in clean_t:
            sub_inits = "-".join(f"{p[0].upper()}." for p in clean_t.split("-") if p)
            initials.append(sub_inits)
        else:
            initials.append(f"{clean_t[0].upper()}.")

    return f"{' '.join(initials)} {family}".strip()

def format_ieee_reference(ref: Dict[str, Any], number: int) -> str:
    """
    Format a reference dict into an IEEE-style citation string:
    [1] A. B. Author, C. Author, and D. Author, "Title," Venue, vol. X, no. Y, pp. Z-Z, Year. doi: 10.xxxx
    Rules:
      - Initials-first author names.
      - Use "et al." when there are more than 6 authors.
      - OMIT any field that is missing (never invent volume, issue, pages, or DOI).
    """
    raw_authors = ref.get("authors") or []
    if isinstance(raw_authors, str):
        raw_authors = [a.strip() for a in re.split(r'[,;]\s*|\s+and\s+', raw_authors) if a.strip()]

    formatted_authors = [format_author_name(a) for a in raw_authors if format_author_name(a)]

    if not formatted_authors:
        authors_str = "Anon."
    elif len(formatted_authors) > 6:
        authors_str = f"{formatted_authors[0]} et al."
    elif len(formatted_authors) == 1:
        authors_str = formatted_authors[0]
    elif len(formatted_authors) == 2:
        authors_str = f"{formatted_authors[0]} and {formatted_authors[1]}"
    else:
        authors_str = f"{', '.join(formatted_authors[:-1])}, and {formatted_authors[-1]}"

    clean_title = (ref.get("title") or "").strip().rstrip('.')
    prefix = f"[{number}] {authors_str}, \"{clean_title},\""

    pieces = []
    venue = (ref.get("venue") or "").strip().rstrip('.')
    if venue:
        pieces.append(venue)

    volume = ref.get("volume")
    if volume is not None and str(volume).strip():
        pieces.append(f"vol. {str(volume).strip()}")

    issue = ref.get("issue")
    if issue is not None and str(issue).strip():
        pieces.append(f"no. {str(issue).strip()}")

    pages = ref.get("pages")
    if pages is not None and str(pages).strip():
        pg = str(pages).strip()
        if not (pg.startswith("pp.") or pg.startswith("p.")):
            if "-" in pg or "–" in pg or "," in pg:
                pg = f"pp. {pg}"
            else:
                pg = f"p. {pg}"
        pieces.append(pg)

    year = ref.get("year")
    if year is not None and str(year).strip():
        pieces.append(str(year).strip())

    if pieces:
        result = f"{prefix} {', '.join(pieces)}."
    else:
        result = f"{prefix}."

    doi = ref.get("doi")
    if doi is not None and str(doi).strip():
        clean_doi = str(doi).strip()
        clean_doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", clean_doi, flags=re.I)
        clean_doi = re.sub(r"^doi:\s*", "", clean_doi, flags=re.I).rstrip('.')
        result += f" doi: {clean_doi}"

    return result

def _clean_abstract(raw: Optional[str]) -> str:
    """Clean abstract text, removing XML/HTML tags like JATS."""
    if not raw:
        return ""
    text = re.sub(r'<[^>]+>', ' ', raw)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def _generate_search_queries(topic: str, subject: str = "") -> List[str]:
    """
    Generate at most 3 targeted queries for paper retrieval:
    (a) the full topic
    (b) the topic without stopwords
    (c) the topic's 2-3 main content words plus the subject name
    """
    queries = []
    clean_topic = topic.strip()
    if clean_topic:
        queries.append(clean_topic)

    words = [w for w in re.findall(r'[a-zA-Z0-9\-]+', clean_topic) if len(w) > 1]
    non_stopwords = [w for w in words if w.lower() not in STOP_WORDS and len(w) > 2]

    # (b) Topic without stopwords
    if non_stopwords:
        query_b = " ".join(non_stopwords)
        if query_b.lower() != clean_topic.lower() and query_b not in queries:
            queries.append(query_b)

    # (c) Topic's 2-3 main content words + subject name
    if non_stopwords:
        top_content = non_stopwords[:3]
        subj_clean = (subject or "").strip()
        query_c = f"{' '.join(top_content)} {subj_clean}".strip()
        if query_c.lower() != clean_topic.lower() and query_c not in queries:
            queries.append(query_c)

    return queries[:3]

def _normalize_title(title: str) -> str:
    """Normalize title for de-duplication."""
    return re.sub(r'[^a-z0-9]', '', (title or '').lower())

def _make_http_request_with_retry(
    url: str,
    params: dict,
    headers: dict,
    deadline: float,
    timeout_per_request: float = 6.0
) -> Optional[requests.Response]:
    """
    Execute HTTP GET request with a single retry on 429 or 5xx, respecting overall time budget.
    NEVER logs URL, headers, or API keys.
    """
    for attempt in range(2):
        now = time.time()
        remaining = deadline - now
        if remaining <= 1.0:
            logger.warning("Time budget exhausted before request attempt.")
            return None

        current_timeout = min(timeout_per_request, remaining)
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=current_timeout)
            status = resp.status_code

            if status == 200:
                return resp

            if status == 429 or 500 <= status < 600:
                if attempt == 0:
                    remaining_after = deadline - time.time()
                    if remaining_after > 2.0:
                        backoff = 1.5
                        time.sleep(min(backoff, remaining_after - 1.0))
                        continue
                logger.warning("HTTP request failed with status code %d.", status)
                return None

            logger.warning("HTTP request returned non-retryable status %d.", status)
            return None

        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError, requests.exceptions.RequestException) as err:
            if attempt == 0:
                remaining_after = deadline - time.time()
                if remaining_after > 2.0:
                    time.sleep(1.0)
                    continue
            logger.warning("HTTP request error encountered: %s", type(err).__name__)
            return None
        except Exception as ex:
            logger.warning("Unexpected error during HTTP request: %s", type(ex).__name__)
            return None

    return None

def _fetch_from_semantic_scholar(queries: List[str], deadline: float) -> List[Dict[str, Any]]:
    """
    Search papers using Semantic Scholar Graph API.
    GET https://api.semanticscholar.org/graph/v1/paper/search
    Uses SEMANTIC_SCHOLAR_API_KEY if present in headers.
    """
    api_url = "https://api.semanticscholar.org/graph/v1/paper/search"
    api_key = os.environ.get("SEMANTIC_SCHOLAR_API_KEY", "").strip()

    headers = {
        "User-Agent": "ResearchGenie/1.0 (academic research paper generator)"
    }
    if api_key:
        headers["x-api-key"] = api_key

    all_papers: List[Dict[str, Any]] = []

    for q_idx, q in enumerate(queries):
        if time.time() >= deadline - 1.0:
            break

        params = {
            "query": q,
            "limit": 20,
            "fields": "title,authors,year,venue,abstract,externalIds,journal,citationCount"
        }

        resp = _make_http_request_with_retry(api_url, params, headers, deadline)
        if not resp:
            continue

        try:
            data = resp.json()
            items = data.get("data") or []
            for item in items:
                title = item.get("title")
                year = item.get("year")
                raw_authors = item.get("authors") or []
                author_names = [a.get("name") for a in raw_authors if isinstance(a, dict) and a.get("name")]

                # Drop papers missing title, authors or year
                if not title or not author_names or not year:
                    continue

                journal_info = item.get("journal") or {}
                ext_ids = item.get("externalIds") or {}
                venue = item.get("venue") or journal_info.get("name") or ""
                volume = journal_info.get("volume")
                pages = journal_info.get("pages")
                doi = ext_ids.get("DOI")
                abstract = _clean_abstract(item.get("abstract"))
                citation_count = item.get("citationCount") or 0

                all_papers.append({
                    "title": title.strip(),
                    "authors": author_names,
                    "year": year,
                    "venue": venue.strip(),
                    "volume": volume,
                    "issue": None,
                    "pages": pages,
                    "doi": doi,
                    "abstract": abstract,
                    "source": "Semantic Scholar",
                    "citationCount": citation_count
                })
        except Exception as e:
            logger.warning("Error parsing Semantic Scholar JSON response: %s", type(e).__name__)

    return all_papers

def _fetch_from_crossref(queries: List[str], deadline: float) -> List[Dict[str, Any]]:
    """
    Search papers using Crossref REST API.
    GET https://api.crossref.org/works
    """
    api_url = "https://api.crossref.org/works"
    headers = {
        "User-Agent": "ResearchGenie/1.0 (https://github.com/SubramaniMR/REASEARCH-PAPER-GENERATOR; mailto:academic@researchgenie.org)"
    }

    all_papers: List[Dict[str, Any]] = []

    for q in queries:
        if time.time() >= deadline - 1.0:
            break

        params = {
            "query": q,
            "rows": 20
        }

        resp = _make_http_request_with_retry(api_url, params, headers, deadline)
        if not resp:
            continue

        try:
            data = resp.json()
            items = data.get("message", {}).get("items") or []
            for item in items:
                title_list = item.get("title") or []
                title = title_list[0] if title_list else None

                raw_authors = item.get("author") or []
                author_names = []
                for a in raw_authors:
                    if isinstance(a, dict):
                        given = a.get("given", "").strip()
                        family = a.get("family", "").strip()
                        if given or family:
                            author_names.append(f"{given} {family}".strip())
                        elif a.get("name"):
                            author_names.append(a.get("name").strip())

                # Extract year
                year = None
                date_parts = (
                    item.get("published-print", {}).get("date-parts")
                    or item.get("published-online", {}).get("date-parts")
                    or item.get("issued", {}).get("date-parts")
                    or [[]]
                )
                if date_parts and date_parts[0] and date_parts[0][0]:
                    try:
                        year = int(date_parts[0][0])
                    except (ValueError, TypeError):
                        year = None

                # Drop papers missing title, authors or year
                if not title or not author_names or not year:
                    continue

                container = item.get("container-title") or []
                venue = container[0] if container else ""
                volume = item.get("volume")
                issue = item.get("issue")
                pages = item.get("page")
                doi = item.get("DOI")
                abstract = _clean_abstract(item.get("abstract"))
                citation_count = item.get("is-referenced-by-count") or 0

                all_papers.append({
                    "title": title.strip(),
                    "authors": author_names,
                    "year": year,
                    "venue": venue.strip(),
                    "volume": volume,
                    "issue": issue,
                    "pages": pages,
                    "doi": doi,
                    "abstract": abstract,
                    "source": "Crossref",
                    "citationCount": citation_count
                })
        except Exception as e:
            logger.warning("Error parsing Crossref JSON response: %s", type(e).__name__)

    return all_papers

def fetch_real_references(topic: str, subject: str = "", count: int = 10) -> List[Dict[str, Any]]:
    """
    Fetch real academic references from Semantic Scholar or Crossref.
    Returns a list of dicts:
      {title, authors, year, venue, volume, issue, pages, doi, abstract, source, citationCount}
    """
    if not topic or not topic.strip():
        return []

    # Skip fetching entirely for Kannada-script topics or Kannada subject
    if is_kannada(topic) or is_kannada(subject):
        logger.info("Skipping external citation fetch for Kannada topic/subject.")
        return []

    topic_clean = topic.strip()
    topic_cache_key = topic_clean.lower()

    # Check 24-hour cache
    cached = _get_cached_references(topic_cache_key)
    if cached is not None:
        return cached[:count]

    queries = _generate_search_queries(topic_clean, subject)
    logger.info("Executing academic paper search for queries count: %d", len(queries))

    # Overall time budget of ~12 seconds
    start_time = time.time()
    deadline = start_time + 12.0

    raw_results: List[Dict[str, Any]] = []

    # 1. Primary Source: Semantic Scholar Graph API
    try:
        raw_results = _fetch_from_semantic_scholar(queries, deadline)
    except Exception as e:
        logger.warning("Semantic Scholar fetch failed: %s", type(e).__name__)
        raw_results = []

    # 2. Fallback Source: Crossref REST API if Semantic Scholar returned 0 results or failed
    if not raw_results and (time.time() < deadline - 1.0):
        logger.info("Falling back to Crossref REST API...")
        try:
            raw_results = _fetch_from_crossref(queries, deadline)
        except Exception as e:
            logger.warning("Crossref fetch failed: %s", type(e).__name__)
            raw_results = []

    if not raw_results:
        logger.info("No external references found from Semantic Scholar or Crossref.")
        return []

    # Deduplicate by normalized title
    seen_titles = set()
    deduped_papers: List[Dict[str, Any]] = []
    for paper in raw_results:
        norm_t = _normalize_title(paper.get("title", ""))
        if not norm_t or norm_t in seen_titles:
            continue
        seen_titles.add(norm_t)
        deduped_papers.append(paper)

    # Rank by relevance to topic (keyword overlap with title/abstract), then citationCount
    topic_keywords = [
        w.lower() for w in re.findall(r'[a-zA-Z0-9]+', topic_clean)
        if len(w) > 2 and w.lower() not in STOP_WORDS
    ]

    def compute_score(p: Dict[str, Any]) -> tuple:
        p_title = (p.get("title") or "").lower()
        p_abstract = (p.get("abstract") or "").lower()
        title_matches = sum(1 for kw in topic_keywords if kw in p_title)
        abstract_matches = sum(1 for kw in topic_keywords if kw in p_abstract)
        relevance_score = (title_matches * 3) + (abstract_matches * 1)
        citation_count = int(p.get("citationCount") or 0)
        return (-relevance_score, -citation_count)

    ranked_papers = sorted(deduped_papers, key=compute_score)
    top_papers = ranked_papers[:count]

    # Save to 24-hour cache
    _save_cached_references(topic_cache_key, top_papers)
    logger.info("Successfully fetched and cached %d references.", len(top_papers))

    return top_papers
