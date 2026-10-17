"""
ResearchGenie - Academic Originality & Plagiarism Service
Calculates honest, transparent mathematical similarity scores against previously generated papers
in the local database corpus using pure-Python TF-IDF Cosine Similarity and n-gram overlap analysis.
Reports real similarity without altering, filtering, or evading detection.
"""

import math
import re
import difflib
import json
from collections import Counter
import logging

logger = logging.getLogger("researchgenie.plagiarism_service")

# ================= CONFIGURABLE ACADEMIC THRESHOLDS ================= #

ORIGINALITY_THRESHOLDS = {
    "ACCEPT_MAX": 15.0,   # 0.0% to 15.0% -> Accepted
    "REVIEW_MAX": 25.0,   # 15.01% to 25.0% -> Needs Review
    # Above 25.0% -> Rejected
}

STATUS_MESSAGES = {
    "Accepted": "This paper falls within the commonly accepted originality threshold for academic submission (below 15% similarity).",
    "Needs Review": "This paper has a moderate similarity score. Many journals/institutions require manual review or revision in this range.",
    "Rejected": "This paper exceeds the typical academic threshold for originality (above 25% similarity) and would not be accepted in most academic or publication contexts."
}

def get_academic_status(similarity_score: float) -> tuple:
    """
    Map a similarity score percentage (0-100) to academic status, badge level, and standard message.
    Returns (status: str, status_level: str, message: str)
    """
    score = max(0.0, min(100.0, float(similarity_score)))
    if score <= ORIGINALITY_THRESHOLDS["ACCEPT_MAX"]:
        status = "Accepted"
        status_level = "success"  # Green
    elif score <= ORIGINALITY_THRESHOLDS["REVIEW_MAX"]:
        status = "Needs Review"
        status_level = "warning"  # Yellow/Amber
    else:
        status = "Rejected"
        status_level = "danger"   # Red

    message = STATUS_MESSAGES[status]
    return status, status_level, message


# ================= TEXT PREPROCESSING & TF-IDF VECTORIZER ================= #

def extract_clean_text_from_paper(paper_input) -> str:
    """
    Extract contiguous plain text from paper dictionary, JSON string, or raw text.
    Excludes the References list from comparison, as real academic tools do,
    because real references naturally repeat across papers on similar topics.
    """
    if isinstance(paper_input, str):
        try:
            parsed = json.loads(paper_input)
            if isinstance(parsed, dict):
                paper_input = parsed
        except Exception:
            text = paper_input.strip()
            # Strip trailing References section from raw text if present
            ref_match = re.search(r'\n\s*(?:(?:VI|VII|VIII|\d+)\.?\s*)?(?:REFERENCES|References|ಉಲ್ಲೇಖಗಳು)\b', text, re.IGNORECASE)
            if ref_match:
                text = text[:ref_match.start()].strip()
            return text

    if isinstance(paper_input, dict):
        parts = []
        if "title" in paper_input:
            parts.append(paper_input["title"])
        if "abstract" in paper_input:
            parts.append(paper_input["abstract"])
        for sec in paper_input.get("sections", []):
            if isinstance(sec, dict):
                heading = sec.get("heading", "")
                # Exclude any section designated for bibliographic references
                if heading and re.search(r'^\s*(?:references|ಉಲ್ಲೇಖ)', heading, re.IGNORECASE):
                    continue
                if heading:
                    parts.append(heading)
                paras = sec.get("paragraphs", [])
                if isinstance(paras, list):
                    parts.extend(paras)
                elif isinstance(paras, str):
                    parts.append(paras)
        # Note: paper_input.get("references", []) is intentionally omitted
        return " ".join(parts).strip()

    return str(paper_input).strip()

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
    'will', 'with', 'would', 'you', 'your', 'yours', 'yourself', 'yourselves'
}

def tokenize_words(text: str, filter_stop_words: bool = True) -> list:
    """Tokenize text into lowercase alphanumeric word tokens with optional stop word removal."""
    if not text:
        return []
    # Support Unicode characters (including Kannada and Latin scripts)
    words = re.findall(r'[\w\-]+', text.lower())
    if filter_stop_words:
        return [w for w in words if len(w) > 1 and w not in STOP_WORDS]
    return [w for w in words if len(w) > 1]

def extract_sentences(text: str) -> list:
    """Split text into individual sentences."""
    if not text:
        return []
    raw = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in raw if len(s.strip()) > 10]

def extract_word_ngrams(words: list, n: int = 3) -> set:
    """Extract contiguous word n-grams (shingles) from a list of words."""
    if len(words) < n:
        return set()
    return set(tuple(words[i:i+n]) for i in range(len(words) - n + 1))

def compute_tf_idf_cosine(doc1_tokens: list, doc2_tokens: list, all_docs_tokens: list) -> float:
    """
    Compute standard TF-IDF Cosine Similarity between two tokenized documents.
    """
    if not doc1_tokens or not doc2_tokens:
        return 0.0

    # Total corpus size
    N = max(2, len(all_docs_tokens))

    # Document frequencies across corpus
    df = Counter()
    for doc in all_docs_tokens:
        unique_terms = set(doc)
        for term in unique_terms:
            df[term] += 1

    # Vocabulary of both documents
    vocab = set(doc1_tokens).union(set(doc2_tokens))
    
    tf1 = Counter(doc1_tokens)
    tf2 = Counter(doc2_tokens)
    len1 = len(doc1_tokens)
    len2 = len(doc2_tokens)

    dot_product = 0.0
    norm1_sq = 0.0
    norm2_sq = 0.0

    for term in vocab:
        # Standard Smooth IDF: ln(1 + N / (1 + df)) + 1
        idf = math.log(1.0 + (N / (1.0 + df[term]))) + 1.0
        
        w1 = (tf1[term] / len1) * idf if term in tf1 else 0.0
        w2 = (tf2[term] / len2) * idf if term in tf2 else 0.0

        dot_product += w1 * w2
        norm1_sq += w1 * w1
        norm2_sq += w2 * w2

    if norm1_sq <= 0.0 or norm2_sq <= 0.0:
        return 0.0

    cosine = dot_product / (math.sqrt(norm1_sq) * math.sqrt(norm2_sq))
    return max(0.0, min(1.0, cosine))

def compute_ngram_sentence_overlap(query_text: str, corpus_doc_text: str, query_sentences: list, corpus_doc_sentences: list) -> tuple:
    """
    Compute verbatim word n-gram overlap ratio (3-word and 4-word shingles)
    and find the highest matching sentence between query and corpus document.
    Returns (overlap_ratio: float, matching_query_sentence: str, matching_corpus_sentence: str)
    """
    q_all_words = tokenize_words(query_text, filter_stop_words=False)
    c_all_words = tokenize_words(corpus_doc_text, filter_stop_words=False)

    if not q_all_words or not c_all_words:
        return 0.0, "", ""

    # Extract 3-gram and 4-gram shingles
    q_3grams = extract_word_ngrams(q_all_words, 3)
    c_3grams = extract_word_ngrams(c_all_words, 3)

    if not q_3grams or not c_3grams:
        # Fallback to Jaccard on words
        intersection = set(q_all_words).intersection(set(c_all_words))
        ratio = len(intersection) / max(len(set(q_all_words)), len(set(c_all_words)))
        return ratio, "", ""

    common_3grams = q_3grams.intersection(c_3grams)
    shingle_overlap = len(common_3grams) / max(1, len(q_3grams))

    # Find highest matching sentence for snippet display
    best_sent_sim = 0.0
    best_q_sent = ""
    best_c_sent = ""

    for q_s in query_sentences:
        q_swords = set(tokenize_words(q_s, filter_stop_words=False))
        if not q_swords:
            continue
        for c_s in corpus_doc_sentences:
            c_swords = set(tokenize_words(c_s, filter_stop_words=False))
            if not c_swords:
                continue
            shared = q_swords.intersection(c_swords)
            sent_jaccard = len(shared) / max(len(q_swords), len(c_swords))
            if sent_jaccard > best_sent_sim:
                best_sent_sim = sent_jaccard
                best_q_sent = q_s
                best_c_sent = c_s

    return max(0.0, min(1.0, shingle_overlap)), best_q_sent, best_c_sent



# ================= MAIN PLAGIARISM CHECK FUNCTION ================= #

def check_plagiarism(paper_data_or_text, db_conn=None, paper_id: int = None) -> dict:
    """
    Check the originality of a research paper against previously generated papers in the database.
    Calculates TF-IDF cosine similarity and sentence n-gram overlap.
    Reports honest, untampered mathematical similarity score (0% to 100%).
    """
    query_text = extract_clean_text_from_paper(paper_data_or_text)
    if not query_text:
        status, level, msg = get_academic_status(0.0)
        return {
            "similarity_score": 0.0,
            "originality_score": 100.0,
            "status": status,
            "status_level": level,
            "message": msg,
            "corpus_size": 0,
            "matched_paper_id": None,
            "matched_paper_title": None,
            "highest_similarity_segment": None
        }

    query_tokens = tokenize_words(query_text)
    query_sentences = extract_sentences(query_text)

    # 1. Retrieve local corpus from database
    corpus_records = []
    should_close_conn = False

    if db_conn is None:
        try:
            from database import get_db_connection
            db_conn = get_db_connection()
            should_close_conn = True
        except Exception as e:
            logger.warning("Could not connect to database for plagiarism check: %s", e)
            db_conn = None

    if db_conn:
        try:
            cursor = db_conn.cursor()
            if paper_id:
                cursor.execute("SELECT id, topic, subject, paper_data FROM generated_papers WHERE id != ?", (paper_id,))
            else:
                cursor.execute("SELECT id, topic, subject, paper_data FROM generated_papers")
            rows = cursor.fetchall()
            for r in rows:
                p_id = r["id"]
                p_topic = r["topic"]
                p_raw = r["paper_data"]
                c_text = extract_clean_text_from_paper(p_raw)
                if c_text:
                    corpus_records.append({
                        "id": p_id,
                        "title": p_topic,
                        "text": c_text,
                        "tokens": tokenize_words(c_text),
                        "sentences": extract_sentences(c_text)
                    })
        except Exception as db_err:
            logger.warning("Error fetching corpus papers from database: %s", db_err)
        finally:
            if should_close_conn:
                db_conn.close()

    corpus_size = len(corpus_records)
    if corpus_size == 0:
        # No reference corpus papers exist yet in DB
        status, level, msg = get_academic_status(0.0)
        return {
            "similarity_score": 0.0,
            "originality_score": 100.0,
            "status": status,
            "status_level": level,
            "message": msg,
            "corpus_size": 0,
            "matched_paper_id": None,
            "matched_paper_title": None,
            "highest_similarity_segment": None
        }

    # 2. Compute similarity against each document in corpus
    all_corpus_tokens = [rec["tokens"] for rec in corpus_records] + [query_tokens]
    
    highest_similarity = 0.0
    matched_id = None
    matched_title = None
    matched_snippet = None

    for rec in corpus_records:
        tfidf_sim = compute_tf_idf_cosine(query_tokens, rec["tokens"], all_corpus_tokens)
        ngram_sim, q_sent, c_sent = compute_ngram_sentence_overlap(query_text, rec["text"], query_sentences, rec["sentences"])
        
        # Combined weighted similarity: 60% TF-IDF Cosine + 40% Shingle/N-Gram Overlap
        combined_sim = (0.60 * tfidf_sim) + (0.40 * ngram_sim)
        # If identical text or exact match, combined_sim scales to 1.0
        if tfidf_sim > 0.95 and ngram_sim > 0.90:
            combined_sim = 1.0


        if combined_sim > highest_similarity:
            highest_similarity = combined_sim
            matched_id = rec["id"]
            matched_title = rec["title"]
            matched_snippet = q_sent if q_sent else rec["text"][:150]

    # Convert to percentage
    similarity_percentage = round(highest_similarity * 100.0, 2)
    originality_percentage = round(100.0 - similarity_percentage, 2)

    status, status_level, message = get_academic_status(similarity_percentage)

    return {
        "similarity_score": similarity_percentage,
        "originality_score": originality_percentage,
        "status": status,
        "status_level": status_level,
        "message": message,
        "corpus_size": corpus_size,
        "matched_paper_id": matched_id if similarity_percentage > 5.0 else None,
        "matched_paper_title": matched_title if similarity_percentage > 5.0 else None,
        "highest_similarity_segment": matched_snippet if similarity_percentage > 5.0 else None
    }
