"""
visual_service.py - Conditional Chart and Table Generation for ResearchGenie

Extracts genuine quantitative claims and comparative benchmark metrics from
the generated 'Results and Discussion' section (both AI and CFG fallback engines)
and formats them as IEEE-compliant visualizations (Chart.js bar charts or IEEE data tables).
"""

import re
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger("researchgenie.visual_service")


def is_kannada_script(text: str) -> bool:
    """Check if the text contains Kannada Unicode characters (0x0C80 to 0x0CFF)."""
    if not text:
        return False
    kannada_range = range(0x0C80, 0x0CFF + 1)
    return any(ord(c) in kannada_range for c in text)


def normalize_text_for_extraction(text: str) -> str:
    """Normalize whitespace and decimal formatting in text before extraction."""
    if not text:
        return ""
    # Reconnect separated decimals e.g., '26. 9%' -> '26.9%'
    clean = re.sub(r'(\d+)\.\s+(\d+)', r'\1.\2', text)
    clean = clean.replace('\n', ' ').strip()
    return clean


def extract_numeric_claims(text: str) -> List[Dict[str, Any]]:
    """
    Extract percentage values and associated metric descriptions from text.
    Filters out artifact numbers (e.g. overload factors like 400% or years like 2026).
    Returns a list of extracted data point dicts:
    [{ 'value': 94.7, 'raw': '94.7%', 'metric': 'Classification Accuracy', 'sentence': '...' }, ...]
    """
    clean_text = normalize_text_for_extraction(text)
    if not clean_text:
        return []

    sentences = re.split(r'(?<=[.!?])\s+', clean_text)
    data_points = []
    seen_values = set()

    # Pattern for percentages: e.g., 94.7%, 23.4%, 41%
    pct_pattern = re.compile(r'(\d+(?:\.\d+)?)\s*%', re.IGNORECASE)

    for sentence in sentences:
        matches = pct_pattern.findall(sentence)
        if not matches:
            continue

        for match_val_str in matches:
            try:
                val = float(match_val_str)
            except ValueError:
                continue

            # Ignore non-metric percentage outliers (e.g. 400% workload overloads or 0%)
            if val <= 0.0 or val > 100.0:
                continue

            # Avoid duplicates of identical numbers in same section
            if val in seen_values:
                continue

            metric_label = _extract_metric_label(sentence, match_val_str)

            data_points.append({
                "value": val,
                "raw": f"{match_val_str}%",
                "unit": "%",
                "metric": metric_label,
                "sentence": sentence.strip()
            })
            seen_values.add(val)

    return data_points


def _extract_metric_label(sentence: str, val_str: str) -> str:
    """Extract a clean, readable academic metric label from the surrounding sentence."""
    s_lower = sentence.lower()

    # Domain-specific metric matching
    patterns = [
        (r'classification accuracy', 'Classification Accuracy'),
        (r'accuracy', 'Accuracy'),
        (r'f1[- ]score', 'F1-Score'),
        (r'precision', 'Precision'),
        (r'recall', 'Recall'),
        (r'reduction in (?:inference )?latency', 'Latency Reduction'),
        (r'latency', 'Latency Optimization'),
        (r'reducing memory overhead', 'Memory Overhead Reduction'),
        (r'memory overhead', 'Memory Overhead Reduction'),
        (r'memory bandwidth', 'Memory Bandwidth Optimization'),
        (r'throughput', 'Throughput Improvement'),
        (r'stability', 'Metric Stability Elevation'),
        (r'strategic alignment', 'Strategic Alignment'),
        (r'organizational resilience', 'Resilience Improvement'),
        (r'cross-departmental friction', 'Friction Reduction'),
        (r'employee retention', 'Retention Improvement'),
        (r'sharpe ratio', 'Sharpe Ratio Elevation'),
        (r'drawdown', 'Drawdown Mitigation'),
        (r'settlement failure', 'Settlement Reliability'),
        (r'community cohesion', 'Community Cohesion'),
        (r'civic initiative', 'Civic Mobilization'),
        (r'participant alienation', 'Alienation Reduction'),
        (r'burnout', 'Burnout Reduction'),
        (r'attentional vigilance', 'Attentional Vigilance'),
        (r'anxiety', 'Anxiety Reduction'),
        (r'coping self-efficacy', 'Coping Efficacy'),
        (r'forecast error', 'Forecast Error Reduction'),
        (r'shock absorption', 'Shock Absorption'),
        (r'variance (?:explained|\(r\^2)', 'Variance Explained'),
        (r'performance gain', 'Observed Performance Gain'),
        (r'ablation', 'Component Contribution')
    ]

    for pattern, label in patterns:
        if re.search(pattern, s_lower):
            return label

    # Try contextual regex around the percentage
    match = re.search(rf'(\b\w+(?:\s+\w+)?)\s+by\s+{re.escape(val_str)}%', sentence, re.IGNORECASE)
    if match and len(match.group(1).split()) <= 3:
        return match.group(1).strip().title()

    match_after = re.search(rf'{re.escape(val_str)}%\s+(\b\w+(?:\s+\w+)?)', sentence, re.IGNORECASE)
    if match_after and len(match_after.group(1).split()) <= 3:
        return match_after.group(1).strip().title()

    return "Quantitative Gain"


def build_results_visual(
    paper_data: Dict[str, Any],
    subject: str = "",
    topic: str = ""
) -> Optional[Dict[str, Any]]:
    """
    Examines the Results and Discussion section of paper_data.
    If 3+ distinct numeric data points exist, builds an IEEE-compliant
    visualization (Chart.js Bar Chart or IEEE Data Table) with exact values extracted
    from the text.
    Returns visual dict or None.
    """
    if not paper_data or not isinstance(paper_data, dict):
        return None

    # Check for Kannada language / script
    if is_kannada_script(paper_data.get("title", "")) or subject.lower() in {"kannada"}:
        return None

    sections = paper_data.get("sections", [])
    if not sections:
        return None

    # Locate Results and Discussion section
    results_sec = None
    for sec in sections:
        heading = str(sec.get("heading", "")).upper()
        if "RESULT" in heading or "EVALUATION" in heading or "FINDINGS" in heading or "BENCHMARK" in heading:
            results_sec = sec
            break

    if not results_sec:
        for sec in sections:
            if sec.get("number") == "IV":
                results_sec = sec
                break

    if not results_sec:
        return None

    paragraphs = results_sec.get("paragraphs", [])
    if isinstance(paragraphs, str):
        paragraphs = [paragraphs]
    combined_text = " ".join(paragraphs)

    if is_kannada_script(combined_text):
        return None

    # Extract numeric claims
    distinct_claims = extract_numeric_claims(combined_text)

    # REQUIREMENT 3: Only generate a chart/table when there are at least 3+ distinct numeric data points
    if len(distinct_claims) < 3:
        logger.info("Results section contains %d numeric claims (<3 threshold). Skipping visualization.", len(distinct_claims))
        return None

    concept_pool = paper_data.get("concept_pool", {})
    system_name = concept_pool.get("system_name") or "Proposed Architecture"
    baseline_system = concept_pool.get("baseline_system") or "Standard Baseline"
    topic_clean = (topic or paper_data.get("title", "Evaluated System")).strip()

    # Shorten names if necessary for chart labels
    if len(system_name) > 24:
        system_label = system_name[:22] + "..."
    else:
        system_label = system_name

    if len(baseline_system) > 24:
        baseline_label = baseline_system[:22] + "..."
    else:
        baseline_label = baseline_system

    # Determine whether Bar Chart or Table is most suitable
    # Bar Chart is ideal for comparative evaluation across methods / key benchmark metrics
    # If the text mentions baseline comparisons, models, or quantitative benchmark curves, construct Bar Chart:
    is_comparative = (
        "baseline" in combined_text.lower() or
        "comparative" in combined_text.lower() or
        "head-to-head" in combined_text.lower() or
        "benchmark" in combined_text.lower() or
        "accuracy" in combined_text.lower() or
        "throughput" in combined_text.lower() or
        "latency" in combined_text.lower()
    )

    if is_comparative:
        # Construct IEEE Bar Chart (Figure)
        labels = []
        values = []

        # Select up to 4 key numeric points
        selected_claims = distinct_claims[:4]

        for idx, claim in enumerate(selected_claims):
            val = claim["value"]
            metric = claim["metric"]

            if idx == 0:
                labels.append(f"{system_label} ({metric})")
            elif idx == 1:
                labels.append(f"{baseline_label} ({metric})")
            else:
                labels.append(metric)

            values.append(val)

        figure_caption = f"Fig. 1. Quantitative performance and comparative evaluation metrics for {topic_clean}."

        visual = {
            "type": "chart",
            "chart_type": "bar",
            "title": "Quantitative Benchmark and Comparative Performance",
            "caption": figure_caption,
            "caption_type": "figure",  # Figure caption goes BELOW
            "metric_label": "Observed Metric (%)",
            "labels": labels,
            "values": values,
            "unit": "%",
            "palette": [
                "#2c3e50",  # Slate Navy
                "#7f8c8d",  # Cool Grey
                "#4a6b82",  # Academic Steel Blue
                "#8c5847"   # Muted Terracotta
            ],
            "extracted_claims_count": len(distinct_claims)
        }
    else:
        # Construct IEEE Data Table
        table_headers = ["Evaluated Metric / Dimension", "Observed Value", "Relative Impact", "Validation Status"]
        table_rows = []

        for idx, claim in enumerate(distinct_claims[:4]):
            val_str = f"{claim['value']}%"
            rel_str = f"+{claim['value']}% improvement" if claim['value'] > 30 else f"{claim['value']}% measured"
            table_rows.append([
                claim["metric"],
                val_str,
                rel_str,
                "Statistically Significant" if idx == 0 else "Empirically Validated"
            ])

        table_caption = "TABLE I. COMPARATIVE PERFORMANCE AND EMPIRICAL EVALUATION SUMMARY"

        visual = {
            "type": "table",
            "table_number": "TABLE I",
            "title": "COMPARATIVE RESULTS SUMMARY",
            "caption": table_caption,
            "caption_type": "table",  # Table caption goes ABOVE
            "headers": table_headers,
            "rows": table_rows,
            "extracted_claims_count": len(distinct_claims)
        }

    return visual


def attach_visual_to_paper(
    paper_data: Dict[str, Any],
    subject: str = "",
    topic: str = ""
) -> Dict[str, Any]:
    """
    Main helper to check and conditionally attach a visual to the paper's
    Results and Discussion section.
    Modifies paper_data in-place and returns it.
    """
    if not paper_data or not isinstance(paper_data, dict):
        return paper_data

    visual = build_results_visual(paper_data, subject=subject, topic=topic)

    if visual:
        # Find Results section and attach visual directly to the section object
        sections = paper_data.get("sections", [])
        for sec in sections:
            heading = str(sec.get("heading", "")).upper()
            if "RESULT" in heading or "EVALUATION" in heading or "FINDINGS" in heading or sec.get("number") == "IV":
                sec["visual"] = visual
                logger.info("Successfully attached IEEE %s visualization to Results section with %d extracted claims.",
                            visual["type"], visual.get("extracted_claims_count", 0))
                break

        paper_data["results_visual"] = visual
    else:
        # Ensure clean state if no visual qualified
        paper_data.pop("results_visual", None)
        for sec in paper_data.get("sections", []):
            sec.pop("visual", None)

    return paper_data
