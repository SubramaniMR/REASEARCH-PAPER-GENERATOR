"""
ResearchGenie - SCIgen-Style Recursive Context-Free Grammar (CFG) Academic Engine
A generalized, multi-domain recursive grammar engine implementing SCIgen's core
design patterns with STRICT DOMAIN ISOLATION across all academic disciplines:
  1. Dedicated Per-Subject CFG Grammars (Computer Science, Management, Commerce,
     Social Science, Psychology, Economics, Environmental Science, Education, Kannada)
  2. Concept Pool (symbol table) generated ONCE per paper ensuring absolute entity coherence
     and domain isolation (no CS/systems leaks in Management/Social Science/Psychology/etc.)
  3. Domain-Specific Terminal Word Banks and realistic sub-topics (~5 pages per discipline)
  4. Real Research Methodology Structures for Non-CS subjects:
     (A. Research Design and Data Collection, B. Sampling Strategy and Instrumentation,
      C. Data Analysis Techniques, D. Validity and Reliability Measures)
  5. Strict Per-Subject Blocklist & Verification enforcing zero cross-domain leakage
  6. Recursive Reference Generator with fake author names and title-grounded recombining titles (10 references)
"""

import random
import re
import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger("researchgenie.cfg_engine")

# ================= 1. DOMAIN-SPECIFIC TERMINAL WORD BANKS ================= #

METRIC_BANKS: Dict[str, List[str]] = {
    "Computer Science": [
        "achieves a {val1}x speedup in execution latency (reducing time from {val2} ms to {val3} ms per sample)",
        "demonstrates a {val4}% reduction in memory bandwidth consumption with less than {val5}% accuracy loss",
        "yields a {val4}% increase in transactional throughput reaching {val6} requests/second",
        "attains an average inference latency reduction of {val4}% under {val7}-thread concurrency",
        "exhibits {val4}% lower energy dissipation during peak compute phases on edge hardware",
        "lowers tail latency by {val4}% while maintaining {val6} queries-per-second service capacity",
        "reduces cache misses by {val4}% through hardware-aware kernel optimization",
        "delivers a {val1}x acceleration in convergence rate with zero degradation in empirical accuracy"
    ],
    "Psychology": [
        "demonstrates a statistically significant therapeutic effect size (Cohen's d = {cohen}, p < 0.001)",
        "decreases cognitive burnout scores on the MBI scale by {val4}% (t({df}) = {tval}, p < 0.01)",
        "yields a {val4}% improvement in sustained attentional vigilance across longitudinal follow-ups",
        "exhibits an internal psychometric scale consistency of Cronbach's alpha = {alpha}",
        "reveals a {val4}% attenuation in sympathetic autonomic reactivity under acute stress protocols",
        "shows a statistically significant reduction in affective anxiety indices (F({df_f1}, {df}) = {tval}, p < 0.005)",
        "improves emotional self-regulation scores by {val4}% on standardized psychometric inventories",
        "accounts for {val4}% of the observed variance in adaptive behavioral coping strategies"
    ],
    "Management": [
        "achieves a {val4}% reduction in operational lead-time variance across enterprise business units",
        "elevates cross-functional employee retention by {val4}% and improves strategic ROI by {val5_int}%",
        "shows a statistically significant increase in Likert-scale organizational alignment (mean increase from {val2} to {val3_high}, p < 0.01)",
        "reduces strategic execution bottleneck variance by {val4}% through dynamic organizational forecasting",
        "enhances stakeholder governance alignment scores by {val4}% across multi-regional divisions",
        "lowers operational overhead by {val4}% while improving workforce productivity by {val5_int}%",
        "improves corporate governance compliance index by {val4}% across audited business units",
        "attains a {val4}% acceleration in cross-departmental strategic initiative adoption"
    ],
    "Commerce": [
        "achieves a {val4}% reduction in trade settlement slippage under volatile order flows",
        "improves the portfolio Sharpe ratio by {sharpe} while attenuating drawdown exposure by {val4}%",
        "decreases counterparty credit risk exposure by {val4}% (Value-at-Risk reduction of {val5_int} bps)",
        "delivers a {val4}% acceleration in cross-border clearing throughput with zero settlement discrepancies",
        "reduces transaction friction costs by {val4}% across institutional liquidity pools",
        "mitigates order-book liquidity fragmentation by {val4}% during high-volatility trading windows",
        "improves execution price discovery efficiency by {val4}% over conventional market benchmarks",
        "decreases payment gateway fraud false-positive rate by {val4}% under peak commercial transaction volumes"
    ],
    "Social Science": [
        "demonstrates a statistically significant increase in civic participation indices (beta = {beta}, p < 0.005)",
        "reduces perceived social marginalization scores by {val4}% across surveyed demographic cohorts",
        "reveals an odds ratio of {odds} (95% CI: [{ci_low}, {ci_high}]) for grassroots community mobilization",
        "shows a {val4}% elevation in inter-group social cohesion metrics over an 18-month longitudinal panel",
        "accounts for {val4}% of the observed variance in institutional trust metrics",
        "improves grassroots community empowerment ratings by {val4}% across municipal districts",
        "demonstrates an inter-cohort correlation coefficient of r = {beta} (p < 0.001) in public service equity",
        "reduces demographic digital divide disparity scores by {val4}% across sampled urban sectors"
    ],
    "Environmental Science": [
        "demonstrates a {val4}% acceleration in bio-degradation rates over {days} days of in-situ monitoring",
        "sequesters {val2} kg CO2-equivalent/m2 while attenuating toxic effluent concentration by {val4}% (p < 0.01)",
        "yields a {val4}% reduction in mean radiant surface temperature across biophilic microclimates",
        "enhances benthic biodiversity index scores by {val4}% within restored coastal wetland zones",
        "achieves a {val4}% increase in solid-state electrolyte ionic conductivity during lifecycle stress tests",
        "lowers cumulative ecological footprint indices by {val4}% across evaluated remediation sites",
        "reduces particulate microplastic concentration by {val4}% in experimental aquatic bio-assays",
        "enhances carbon capture efficiency by {val4}% under variable ambient microclimate conditions"
    ],
    "Economics": [
        "yields an empirical interest-rate elasticity of -{elasticity} (t-statistic = {tval}, p < 0.001)",
        "narrows sovereign credit risk spreads by {val4} basis points and reduces forecast standard error by {val5_int}%",
        "accounts for {val4}% of the forecast error variance in macroeconomic output under exogenous shocks",
        "estimates a dynamic fiscal expenditure multiplier of {multiplier} across panel economies",
        "mitigates nominal price inflation volatility by {val4}% following structural monetary policy transmission",
        "demonstrates a statistically significant stabilization of exchange-rate pass-through (beta = {beta}, p < 0.01)",
        "reduces sovereign debt vulnerability indices by {val4}% across developing macroeconomic panels",
        "improves dynamic stochastic macroeconomic forecasting precision by {val4}%"
    ],
    "Education": [
        "demonstrates a {val4}% improvement in overall student learning outcomes as measured by pre/post assessment scores",
        "yields a {val4}% increase in student engagement scores on the self-regulated learning inventory (Cronbach's alpha = {alpha})",
        "reduces average time-to-mastery for curriculum competencies by {val4}% across diverse learner cohorts",
        "achieves {val4}% grading consistency in qualitative rubric evaluation compared to expert evaluators (Cohen's kappa = {alpha})",
        "shows a statistically significant improvement in learner retention rate by {val4}% over a 12-week blended intervention (t({df}) = {tval}, p < 0.01)",
        "increases student satisfaction and motivation scores by {val4}% on the COLLES instrument (95% CI: [{ci_low}, {ci_high}])",
        "improves formative feedback comprehension by {val4}% in personalized pedagogical pathways",
        "lowers course dropout risk by {val4}% through early diagnostic analytics intervention"
    ],
    "Healthcare": [
        "achieves a diagnostic sensitivity of {val4}% and specificity of {val5_int}% on clinical validation cohorts (AUC = {alpha})",
        "reduces average clinical turnaround time by {val4}% using evidence-based clinical protocols",
        "demonstrates a {val4}% reduction in patient readmission rates over 30-day follow-up windows (p < 0.001)",
        "attains a mean concordance score of {alpha} across {df} clinical test benchmarks",
        "lowers adverse event risk by {val4}% through standardized clinical surveillance modeling",
        "improves prognostic risk stratification accuracy by {val4}% across longitudinal patient cohorts",
        "reduces clinical diagnostic variance by {val4}% under high-throughput patient triage conditions",
        "attains an empirical ROC-AUC of {alpha} across multi-center clinical validation cohorts"
    ],
    "Kannada": [
        "ಸಾಹಿತ್ಯಿಕ ಮತ್ತು ಸೈದ್ಧಾಂತಿಕ ವಿಶ್ಲೇಷಣೆಯಲ್ಲಿ ಶೇಕಡಾ {val4} ರಷ್ಟು ನೂತನ ಒಳನೋಟಗಳನ್ನು ಅನಾವರಣಗೊಳಿಸುತ್ತದೆ",
        "ಸಾಂಪ್ರದಾಯಿಕ ವ್ಯಾಖ್ಯಾನಗಳಿಗೆ ಹೋಲಿಸಿದರೆ {val4}% ರಷ್ಟು ಹೆಚ್ಚು ಸಮಗ್ರ ಭಾಷಿಕ ಮತ್ತು ಸಾಂಸ್ಕೃತಿಕ ಸುಸಂಗತತೆಯನ್ನು ದೃಢಪಡಿಸುತ್ತದೆ",
        "ವಚನ ಮತ್ತು ಕಾವ್ಯ ಮೀಮಾಂಸೆಯ ಆಧಾರದ ಮೇಲೆ ಸಮಾಜಮುಖಿ ಮೌಲ್ಯಗಳನ್ನು ಯಶಸ್ವಿಯಾಗಿ ಪುಷ್ಟೀಕರಿಸುತ್ತದೆ",
        "ಆಕರ ಗ್ರಂಥಗಳ ತೌಲನಿಕ ಅಧ್ಯಯನದಲ್ಲಿ ಶೇಕಡಾ {val4} ರಷ್ಟು ಹೊಸ ಸಾಹಿತ್ಯಿಕ ಆಯಾಮಗಳನ್ನು ಗುರುತಿಸುತ್ತದೆ",
        "ಸಮಕಾಲೀನ ಸಮಾಜದ ಚಿಂತನೆಗೆ ಶೇಕಡಾ {val4} ರಷ್ಟು ಪ್ರಸ್ತುತತೆಯನ್ನು ಸಾಬೀತುಪಡಿಸುತ್ತದೆ",
        "ಭಾಷಿಕ ರಚನೆ ಮತ್ತು ಸಾಂಸ್ಕೃತಿಕ ಪರಂಪರೆಯ ನಡುವಿನ ಸಂಬಂಧವನ್ನು ಶೇಕಡಾ {val4} ರಷ್ಟು ಆಳವಾಗಿ ಶೋಧಿಸುತ್ತದೆ"
    ]
}

_METRIC_SUBJECT_ALIASES: Dict[str, str] = {
    "management": "Management",
    "business": "Management",
    "commerce": "Commerce",
    "finance": "Commerce",
    "banking": "Commerce",
    "social science": "Social Science",
    "sociology": "Social Science",
    "psychology": "Psychology",
    "economics": "Economics",
    "macroeconomics": "Economics",
    "environmental": "Environmental Science",
    "ecology": "Environmental Science",
    "education": "Education",
    "edtech": "Education",
    "learning": "Education",
    "healthcare": "Healthcare",
    "medical": "Healthcare",
    "kannada": "Kannada",
    "computer science": "Computer Science",
    "cs": "Computer Science"
}

def resolve_metric_subject(subject: str, topic_terms: Optional[List[str]] = None) -> str:
    """Resolve the canonical subject key for a given subject and topic terms."""
    if not subject:
        return "Computer Science"
    if subject in METRIC_BANKS:
        return subject
    sub_lower = subject.lower()
    for alias, target in _METRIC_SUBJECT_ALIASES.items():
        if alias in sub_lower:
            return target
    if topic_terms:
        topic_str = " ".join(topic_terms).lower()
        for alias, target in _METRIC_SUBJECT_ALIASES.items():
            if alias in topic_str:
                return target
    return "Computer Science"

def generate_metric_clause(subject: str, topic_terms: Optional[List[str]] = None) -> str:
    """Generate an authentic randomized metric phrase tailored to discipline."""
    resolved = resolve_metric_subject(subject, topic_terms)
    templates = METRIC_BANKS.get(resolved, METRIC_BANKS["Management"])
    tmpl = random.choice(templates)
    
    val1 = round(random.uniform(2.4, 4.8), 1)
    val2 = round(random.uniform(35.0, 55.0), 1)
    val3 = round(random.uniform(11.0, 18.0), 1)
    val3_high = round(random.uniform(4.2, 4.9), 2)
    val4 = round(random.uniform(22.0, 48.0), 1)
    val5 = round(random.uniform(0.2, 0.8), 1)
    val5_int = random.randint(15, 35)
    val6 = random.randint(1200, 4500)
    val7 = random.choice([8, 16, 32, 64])
    cohen = round(random.uniform(0.72, 0.94), 2)
    df = random.randint(120, 240)
    df_f1 = random.choice([1, 2, 3])
    tval = round(random.uniform(3.4, 5.8), 2)
    alpha = round(random.uniform(0.86, 0.93), 2)
    sharpe = round(random.uniform(0.55, 0.85), 2)
    beta = round(random.uniform(0.38, 0.54), 2)
    odds = round(random.uniform(1.65, 2.40), 2)
    ci_low = round(odds - 0.35, 2)
    ci_high = round(odds + 0.45, 2)
    days = random.choice([14, 21, 28, 45])
    elasticity = round(random.uniform(0.32, 0.58), 2)
    multiplier = round(random.uniform(1.24, 1.68), 2)

    return tmpl.format(
        val1=val1, val2=val2, val3=val3, val3_high=val3_high, val4=val4, val5=val5, val5_int=val5_int,
        val6=val6, val7=val7, cohen=cohen, df=df, df_f1=df_f1, tval=tval, alpha=alpha,
        sharpe=sharpe, beta=beta, odds=odds, ci_low=ci_low, ci_high=ci_high,
        days=days, elasticity=elasticity, multiplier=multiplier
    )

DOMAIN_TERMINAL_BANKS: Dict[str, Dict[str, List[str]]] = {
    "Computer Science": {
        "framework_type": ["architectural framework", "computational pipeline", "algorithmic architecture", "distributed system", "software engine", "optimization engine"],
        "method_action": ["benchmarked", "compiled", "quantized", "orchestrated", "partitioned", "vectorized", "profiled", "optimized", "synthesized"],
        "adjectives": ["low-latency", "high-throughput", "fault-tolerant", "scalable", "deterministic", "memory-aligned", "asynchronous", "parallelized"],
        "nouns": ["execution latency", "memory bandwidth", "throughput", "concurrency", "cache locality", "computational overhead", "thread contention"],
        "journals": [
            "IEEE Trans. Knowl. Data Eng.",
            "IEEE Trans. Parallel Distrib. Syst.",
            "Proc. IEEE Int. Conf. Adv. Sci. Technol. (ICAST)",
            "IEEE Access",
            "J. Syst. Archit.",
            "IEEE Trans. Software Eng.",
            "IEEE Trans. Cybern.",
            "ACM Trans. Comput. Syst.",
            "IEEE Trans. Comput.",
            "IEEE Trans. Neural Netw. Learn. Syst."
        ]
    },
    "Psychology": {
        "framework_type": ["psychometric model", "cognitive framework", "behavioral protocol", "diagnostic methodology", "therapeutic intervention", "neuro-cognitive paradigm"],
        "method_action": ["administered", "psychometrically evaluated", "stratified", "longitudinally tracked", "assessed", "statistically modeled", "triangulated"],
        "adjectives": ["psychometrically validated", "clinically robust", "longitudinal", "affective", "cognitive", "empirical", "standardized", "neuro-behavioral"],
        "nouns": ["cognitive burnout", "attentional vigilance", "affective regulation", "psychometric reliability", "behavioral coping", "emotional self-regulation"],
        "journals": [
            "J. Appl. Psychol.",
            "Psychol. Sci.",
            "J. Behav. Exp. Psychiatry",
            "Front. Psychol.",
            "Cognit. Ther. Res.",
            "Am. Psychol.",
            "J. Clin. Psychol.",
            "Behav. Res. Ther.",
            "J. Pers. Soc. Psychol.",
            "Clin. Psychol. Rev."
        ]
    },
    "Management": {
        "framework_type": ["strategic framework", "organizational paradigm", "governance model", "management architecture", "operational methodology", "enterprise roadmap"],
        "method_action": ["triangulated", "strategically deployed", "interviewed", "audited", "surveyed", "qualitatively coded", "benchmarked", "harmonized"],
        "adjectives": ["cross-functional", "strategic", "organizational", "sustainable", "empirically grounded", "enterprise-wide", "transformational", "governance-oriented"],
        "nouns": ["lead-time variance", "organizational alignment", "stakeholder consensus", "strategic ROI", "enterprise resilience", "operational efficiency"],
        "journals": [
            "Acad. Manage. J.",
            "Strategic Manage. J.",
            "Harv. Bus. Rev.",
            "J. Oper. Manage.",
            "Organ. Sci.",
            "Manage. Sci.",
            "J. Manage. Stud.",
            "Int. J. Oper. Prod. Manage.",
            "Manage. Decis.",
            "Supply Chain Manage. Int. J."
        ]
    },
    "Commerce": {
        "framework_type": ["econometric trading framework", "financial architecture", "clearing protocol", "market liquidity model", "settlement methodology", "risk valuation system"],
        "method_action": ["backtested", "calibrated", "cleared", "hedged", "settled", "econometrically modeled", "stress-tested", "simulated"],
        "adjectives": ["risk-adjusted", "liquidity-optimized", "frictionless", "arbitrage-free", "capital-efficient", "microstructural", "statistically verified"],
        "nouns": ["settlement slippage", "Sharpe ratio", "credit risk exposure", "liquidity spread", "order-flow imbalance", "counterparty variance"],
        "journals": [
            "J. Finance",
            "J. Financ. Econ.",
            "Rev. Financ. Stud.",
            "J. Int. Money Finance",
            "Financ. Manage.",
            "J. Bank. Finance",
            "Quant. Finance",
            "J. Financ. Quant. Anal.",
            "J. Financ. Intermediation",
            "J. Empir. Finance"
        ]
    },
    "Social Science": {
        "framework_type": ["sociological framework", "civic participatory model", "social cohesion paradigm", "demographic research protocol", "policy analysis model"],
        "method_action": ["sampled", "thematically analyzed", "surveyed", "interviewed", "ethnographically observed", "demographically stratified", "contextualized"],
        "adjectives": ["civic-oriented", "participatory", "demographically stratified", "socially cohesive", "inter-cohort", "empowerment-focused", "grassroots"],
        "nouns": ["civic engagement", "social cohesion", "institutional trust", "marginalization score", "collective efficacy", "demographic equity"],
        "journals": [
            "Am. Sociol. Rev.",
            "Br. J. Sociol.",
            "Soc. Forces",
            "J. Soc. Issues",
            "Annu. Rev. Sociol.",
            "Sociol. Methodol.",
            "Soc. Sci. Res.",
            "Crit. Sociol.",
            "Qual. Sociol.",
            "Soc. Probl."
        ]
    },
    "Environmental Science": {
        "framework_type": ["bio-physicochemical framework", "ecological monitoring model", "remediation architecture", "carbon flux protocol", "environmental assessment model"],
        "method_action": ["spectroscopically quantified", "bio-assayed", "in-situ monitored", "remediated", "isolated", "chromatographically analyzed", "sequestered"],
        "adjectives": ["in-situ validated", "bio-catalytic", "microclimatic", "sustainable", "carbon-abating", "benthic", "physicochemical"],
        "nouns": ["biodegradation rate", "carbon sequestration", "toxic effluent concentration", "radiant surface temperature", "biodiversity index"],
        "journals": [
            "Environ. Sci. Technol.",
            "J. Hazard. Mater.",
            "Appl. Environ. Microbiol.",
            "Bioresour. Technol.",
            "Sci. Total Environ.",
            "Nat. Sustain.",
            "Water Res.",
            "Glob. Change Biol.",
            "Chemosphere",
            "Environ. Pollut."
        ]
    },
    "Economics": {
        "framework_type": ["econometric framework", "dynamic equilibrium model", "macroeconomic forecasting methodology", "structural policy simulation", "monetary transmission model"],
        "method_action": ["econometrically estimated", "calibrated", "regressed", "simulated", "instrumented", "impulse-response tested", "decomposed"],
        "adjectives": ["stochastic", "macroeconomic", "counter-cyclical", "empirically identified", "dynamic equilibrium", "panel-harmonized", "structural"],
        "nouns": ["interest-rate elasticity", "sovereign credit spread", "fiscal multiplier", "inflation volatility", "forecast error variance", "debt sustainability"],
        "journals": [
            "Am. Econ. Rev.",
            "Q. J. Econ.",
            "J. Polit. Econ.",
            "J. Monet. Econ.",
            "Econometrica",
            "Rev. Econ. Stud.",
            "J. Econom.",
            "Rev. Econ. Stat.",
            "J. Int. Econ.",
            "J. Dev. Econ."
        ]
    },
    "Education": {
        "framework_type": ["pedagogical framework", "adaptive instructional model", "educational assessment architecture", "curriculum optimization methodology", "learning design engine"],
        "method_action": ["pedagogically evaluated", "scaffolded", "pre/post assessed", "formatively tracked", "instructionally calibrated", "empirically measured"],
        "adjectives": ["competency-based", "formative", "learner-centric", "adaptive", "pedagogically validated", "scaffolded", "developmental"],
        "nouns": ["learning outcome", "student engagement score", "time-to-mastery", "curriculum competency", "learner retention rate", "pedagogical efficacy"],
        "journals": [
            "Comput. Educ.",
            "IEEE Trans. Learn. Technol.",
            "J. Educ. Psychol.",
            "Br. J. Educ. Technol.",
            "Internet High. Educ.",
            "Educ. Res. Rev.",
            "Learn. Instr.",
            "Int. J. Educ. Technol. High. Educ.",
            "J. Learn. Anal.",
            "Educ. Technol. Res. Dev."
        ]
    },
    "Healthcare": {
        "framework_type": ["clinical decision framework", "biomedical diagnostic architecture", "prognostic modeling system", "healthcare informatics platform", "clinical research protocol"],
        "method_action": ["clinically validated", "triaged", "diagnostically classified", "prognostically stratified", "bio-statistically evaluated", "harmonized"],
        "adjectives": ["clinically validated", "diagnostic", "evidence-based", "prognostic", "biomedical", "patient-centered", "longitudinal"],
        "nouns": ["diagnostic sensitivity", "clinical turnaround time", "readmission rate", "adverse event frequency", "prognostic accuracy"],
        "journals": [
            "IEEE Trans. Biomed. Eng.",
            "J. Med. Internet Res.",
            "Lancet Digit. Health",
            "JAMIA",
            "Artif. Intell. Med.",
            "IEEE J. Biomed. Health Inform.",
            "Bioinformatics",
            "NPJ Digit. Med.",
            "J. Am. Med. Inform. Assoc.",
            "Int. J. Med. Inform."
        ]
    },
    "Kannada": {
        "framework_type": ["ಸಾಹಿತ್ಯಿಕ ವಿಶ್ಲೇಷಣಾ ಚೌಕಟ್ಟು", "ವಿಮರ್ಶಾತ್ಮಕ ಪದ್ಧತಿ", "ಕಾವ್ಯಮೀಮಾಂಸಾ ಮಾದರಿ", "ಸಾಂಸ್ಕೃತಿಕ ಅಧ್ಯಯನ ಚೌಕಟ್ಟು", "ತೌಲನಿಕ ಸಾಹಿತ್ಯ ಮಾದರಿ"],
        "method_action": ["ವಿಶ್ಲೇಷಿಸಲಾಗಿದೆ", "ತೌಲನಿಕವಾಗಿ ಪರಿಶೀಲಿಸಲಾಗಿದೆ", "ಅಧ್ಯಯನ ಮಾಡಲಾಗಿದೆ", "ಪ್ರಸ್ತುತಪಡಿಸಲಾಗಿದೆ", "ಸಮೀಕ್ಷಿಸಲಾಗಿದೆ"],
        "adjectives": ["ಆಳವಾದ", "ವೈಚಾರಿಕ", "ಮೌಲ್ಯಯುತ", "ಸಾಹಿತ್ಯಿಕ", "ಸಾಂಸ್ಕೃತಿಕ", "ಐತಿಹಾಸಿಕ"],
        "nouns": ["ಸಾಹಿತ್ಯಿಕ ಒಳನೋಟ", "ಭಾಷಿಕ ಶೈಲಿ", "ಸಾಂಸ್ಕೃತಿಕ ಸುಸಂಗತತೆ", "ಸಾಮಾಜಿಕ ಮೌಲ್ಯ", "ಕಾವ್ಯಮೀಮಾಂಸೆ", "ತಾತ್ವಿಕ ನೆಲೆ"],
        "journals": [
            "ಕನ್ನಡ ಅಧ್ಯಯನ ಪತ್ರಿಕೆ",
            "ಸಂಶೋಧನಾ ತರಂಗ",
            "ಕನ್ನಡ ಸಾಹಿತ್ಯ ಪರಿಷತ್ತು ಪತ್ರಿಕೆ",
            "ಕರ್ನಾಟಕ ಭಾರತಿ",
            "ಮಾನವಿಕ ಭಾರತಿ",
            "ವಿದ್ಯಾರ್ಥಿ ಭಾರತ",
            "ಸಾಹಿತ್ಯ ಸಂವಾದ",
            "ಕನ್ನಡ ನುಡಿ",
            "ದ್ರಾವಿಡ ಅಧ್ಯಯನ ಪತ್ರಿಕೆ",
            "ಪ್ರಬುದ್ಧ ಕರ್ನಾಟಕ"
        ]
    }
}

# ================= 2. STRICT PER-SUBJECT BLOCKLISTS ================= #

SUBJECT_BLOCKLISTS: Dict[str, List[str]] = {
    "Management": [
        "synchronization", "multi-threaded", "multithreaded", "simd", "cpu", "gpu", "ram", "latency",
        "concurrency", "algorithmic complexity", "distributed systems", "sprint", "api", "database",
        "lock-free", "mutex", "ring buffer", "nvme", "cache miss", "cache locality", "byte", "compiler",
        "flops", "tensorrt", "zero-copy", "epoch counter", "execution kernel", "throughput in req/s",
        "thread contention", "deadlock", "o(n log n)", "o(n)", "psychometric scale", "bdi", "mbi",
        "therapeutic intervention", "benthic", "biodegradation", "effluent", "qubit", "bleu-4", "slam", "kinematic"
    ],
    "Commerce": [
        "synchronization", "multi-threaded", "multithreaded", "simd", "cpu", "gpu", "ram",
        "concurrency", "algorithmic complexity", "distributed systems", "sprint", "api", "database",
        "lock-free", "mutex", "ring buffer", "nvme", "compiler", "flops", "zero-copy", "epoch counter",
        "execution kernel", "thread contention", "deadlock", "o(n log n)", "o(n)",
        "psychometric scale", "bdi", "mbi", "therapeutic intervention", "benthic", "biodegradation",
        "effluent", "qubit", "slam", "kinematic"
    ],
    "Social Science": [
        "synchronization", "multi-threaded", "multithreaded", "simd", "cpu", "gpu", "ram", "latency",
        "concurrency", "algorithmic complexity", "distributed systems", "agile", "sprint", "api", "database",
        "lock-free", "mutex", "ring buffer", "nvme", "cache miss", "compiler", "flops", "zero-copy",
        "execution kernel", "thread contention", "deadlock", "o(n log n)", "o(n)",
        "sharpe ratio", "counterparty credit", "order-book", "benthic", "effluent", "spectroscopy", "kinematic", "qubit"
    ],
    "Psychology": [
        "synchronization", "multi-threaded", "multithreaded", "simd", "cpu", "gpu", "ram", "latency",
        "concurrency", "algorithmic complexity", "distributed systems", "agile", "sprint", "api", "database",
        "lock-free", "mutex", "ring buffer", "nvme", "compiler", "flops", "zero-copy", "epoch counter",
        "execution kernel", "thread contention", "deadlock", "o(n log n)", "o(n)",
        "order-book", "arbitrage", "benthic", "sovereign debt", "fiscal multiplier", "effluent"
    ],
    "Economics": [
        "synchronization", "multi-threaded", "multithreaded", "simd", "cpu", "gpu", "ram", "latency",
        "concurrency", "algorithmic complexity", "distributed systems", "agile", "sprint", "api", "database",
        "lock-free", "mutex", "ring buffer", "nvme", "compiler", "flops", "zero-copy", "epoch counter",
        "execution kernel", "thread contention", "deadlock", "o(n log n)", "o(n)",
        "psychometric scale", "therapeutic intervention", "benthic", "biodegradation", "kinematic"
    ],
    "Environmental Science": [
        "synchronization", "multi-threaded", "multithreaded", "simd", "cpu", "gpu", "ram", "latency",
        "concurrency", "algorithmic complexity", "distributed systems", "agile", "sprint", "api", "database",
        "lock-free", "mutex", "ring buffer", "nvme", "compiler", "flops", "zero-copy",
        "execution kernel", "thread contention", "deadlock", "o(n log n)", "o(n)",
        "order-book", "arbitrage", "psychometric scale", "sovereign debt"
    ],
    "Education": [
        "synchronization", "multi-threaded", "multithreaded", "simd", "cpu", "gpu", "ram",
        "concurrency", "algorithmic complexity", "distributed systems", "sprint", "database",
        "lock-free", "mutex", "ring buffer", "nvme", "compiler", "flops", "zero-copy",
        "execution kernel", "thread contention", "deadlock", "o(n log n)", "o(n)",
        "benthic", "biodegradation", "sovereign debt", "arbitrage"
    ]
}

# Domain-appropriate replacements for sanitization fallback
SUBJECT_SANITIZATION_SYNONYMS: Dict[str, Dict[str, str]] = {
    "Management": {
        "synchronization": "strategic coordination",
        "concurrency": "operational parallelism",
        "latency": "execution delay",
        "pipeline": "strategic process workflow",
        "kernel": "analytical framework",
        "throughput": "operational throughput",
        "throughput in req/s": "organizational output rate",
        "o(n log n)": "structural rigor",
        "o(n)": "linear efficiency",
        "computational complexity": "methodological rigor",
        "database": "enterprise data repository",
        "api": "organizational interface",
        "agile": "flexible",
        "sprint": "strategic phase"
    },
    "Social Science": {
        "synchronization": "participatory harmonization",
        "concurrency": "community alignment",
        "latency": "response interval",
        "pipeline": "research workflow",
        "kernel": "sociological framework",
        "throughput": "community engagement volume",
        "throughput in req/s": "survey response capacity",
        "o(n log n)": "empirical rigor",
        "o(n)": "demographic proportionality",
        "computational complexity": "analytical depth",
        "database": "demographic survey archive",
        "api": "institutional protocol",
        "agile": "adaptive",
        "sprint": "fieldwork cycle"
    },
    "Psychology": {
        "synchronization": "affective coordination",
        "concurrency": "cognitive multi-tasking",
        "latency": "reaction time",
        "pipeline": "clinical intervention protocol",
        "kernel": "psychometric framework",
        "throughput": "assessment volume",
        "throughput in req/s": "intake processing capacity",
        "o(n log n)": "experimental rigor",
        "o(n)": "proportional scaling",
        "computational complexity": "psychometric precision",
        "database": "clinical registry",
        "api": "assessment protocol",
        "agile": "flexible",
        "sprint": "therapeutic block"
    },
    "Commerce": {
        "synchronization": "settlement harmonization",
        "concurrency": "transactional order flow",
        "latency": "clearing duration",
        "pipeline": "clearing and settlement pipeline",
        "kernel": "econometric framework",
        "throughput": "trade volume capacity",
        "throughput in req/s": "transactions per minute",
        "o(n log n)": "econometric precision",
        "o(n)": "linear scaling",
        "computational complexity": "valuation complexity",
        "database": "financial ledger",
        "api": "trading gateway",
        "agile": "dynamic",
        "sprint": "settlement cycle"
    },
    "Economics": {
        "synchronization": "market harmonization",
        "concurrency": "macroeconomic interaction",
        "latency": "transmission lag",
        "pipeline": "econometric estimation workflow",
        "kernel": "macroeconomic model",
        "throughput": "macroeconomic output capacity",
        "throughput in req/s": "data point frequency",
        "o(n log n)": "structural precision",
        "o(n)": "asymptotic efficiency",
        "computational complexity": "econometric identification rigor",
        "database": "macroeconomic time-series database",
        "api": "statistical portal",
        "agile": "counter-cyclical",
        "sprint": "policy evaluation window"
    },
    "Environmental Science": {
        "synchronization": "biogeochemical balance",
        "concurrency": "ecological co-occurrence",
        "latency": "remediation duration",
        "pipeline": "sampling and bio-assay workflow",
        "kernel": "ecological framework",
        "throughput": "sampling capacity",
        "throughput in req/s": "sample throughput rate",
        "o(n log n)": "experimental rigor",
        "o(n)": "linear bio-kinetics",
        "computational complexity": "physicochemical rigor",
        "database": "environmental monitoring repository",
        "api": "sensing protocol",
        "agile": "adaptive",
        "sprint": "monitoring period"
    },
    "Education": {
        "synchronization": "instructional alignment",
        "concurrency": "collaborative learning",
        "latency": "feedback turnaround time",
        "pipeline": "curriculum design pathway",
        "kernel": "pedagogical framework",
        "throughput": "student assessment volume",
        "throughput in req/s": "evaluation capacity",
        "o(n log n)": "assessment precision",
        "o(n)": "developmental progression",
        "computational complexity": "pedagogical rigor",
        "database": "student learning repository",
        "api": "learning management interface",
        "agile": "differentiated",
        "sprint": "curriculum module"
    }
}

GLOBAL_FIRST_INITIALS = [
    "A. R.", "B. K.", "C. E.", "D. M.", "E. J.", "F. L.", "G. H.", "H. P.", "I. S.",
    "J. W.", "K. T.", "L. N.", "M. V.", "N. C.", "O. D.", "P. B.", "Q. A.", "R. S.",
    "S. K.", "T. R.", "U. G.", "V. M.", "W. J.", "X. L.", "Y. H.", "Z. T.",
    "A. B.", "C. D.", "E. F.", "G. I.", "J. K.", "L. M.", "N. P.", "R. T.", "S. V.", "W. Y.",
    "A. K.", "R. K.", "S. N.", "P. R.", "V. K.", "M. S.", "N. R.", "D. K.", "J. P.",
    "T. M.", "K. L.", "H. B.", "C. M.", "E. R.", "G. S.", "L. W.", "S. J.", "B. R.",
    "D. A.", "F. M.", "H. N.", "K. P.", "M. C.", "P. L.", "R. E.", "T. K.", "V. A.",
    "W. D.", "Y. B.", "Z. R.", "J. H.", "M. L.", "D. C.", "T. Z.", "Y. L.", "H. W.",
    "S. L.", "H. K.", "N. V.", "P. H.", "C. S.", "R. D.", "M. B.", "K. G.", "L. E.",
    "A. C.", "J. R.", "B. T.", "S. E.", "D. R.", "N. L.", "K. S.", "M. A.", "T. P."
]

GLOBAL_SURNAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker",
    "Young", "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores",
    "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell",
    "Carter", "Roberts", "Gomez", "Phillips", "Evans", "Turner", "Diaz", "Parker",
    "Cruz", "Edwards", "Collins", "Reyes", "Stewart", "Morris", "Morales", "Murphy",
    "Sharma", "Patel", "Gupta", "Kumar", "Singh", "Rao", "Reddy", "Verma", "Mishra",
    "Bhat", "Iyer", "Nair", "Das", "Banerjee", "Mukherjee", "Chatterjee", "Deshmukh",
    "Joshi", "Kulkarni", "Choudhury", "Bose", "Sengupta", "Menon", "Pillai", "Nambiar",
    "Shetty", "Hegde", "Gowda", "Naik", "Prasad", "Pandey", "Bhattacharya", "Chakraborty",
    "Chen", "Wang", "Zhang", "Liu", "Yang", "Huang", "Zhao", "Wu", "Zhou", "Xu",
    "Sun", "Ma", "Zhu", "Hu", "Guo", "He", "Gao", "Lin", "Luo", "Zheng", "Liang",
    "Tanaka", "Yamamoto", "Sato", "Suzuki", "Takahashi", "Watanabe", "Ito", "Nakamura",
    "Kobayashi", "Kato", "Yoshida", "Yamada", "Sasaki", "Yamaguchi", "Saito", "Matsumoto",
    "Müller", "Schmidt", "Schneider", "Fischer", "Weber", "Meyer", "Wagner", "Becker",
    "Schulz", "Hoffmann", "Schäfer", "Koch", "Bauer", "Richter", "Klein", "Wolf",
    "Schröder", "Neumann", "Schwarz", "Zimmermann", "Braun", "Krüger", "Hofmann",
    "Dubois", "Laurent", "Moreau", "Simon", "Michel", "Lefebvre", "Leroy", "Roux",
    "David", "Bertrand", "Morel", "Fournier", "Girard", "Bonnet", "Dupont", "Lambert",
    "Fontaine", "Rousseau", "Vincent", "Muller", "Guerin", "Boyer", "Garnier", "Chevalier"
]

KANNADA_SCHOLARS = [
    "ಪ್ರೊ. ಎಂ. ಚಿದಾನಂದಮೂರ್ತಿ", "ಪ್ರೊ. ಬಿ. ಎಂ. ಶ್ರೀಕಂಠಯ್ಯ", "ಡಾ. ರಂ. ಶ್ರೀ. ಮುಗಳಿ",
    "ಡಾ. ಜಿ. ಎಸ್. ಶಿವರುದ್ರಪ್ಪ", "ಪ್ರೊ. ತೀ. ನಂ. ಶ್ರೀಕಂಠಯ್ಯ", "ಡಾ. ಡಿ. ಎಲ್. ನರಸಿಂಹಾಚಾರ್",
    "ಡಾ. ಹಾ. ಮಾ. ನಾಯಕ", "ಪ್ರೊ. ಎಲ್. ಬಸವರಾಜು", "ಡಾ. ಎಂ. ಎಂ. ಕಲಬುರ್ಗಿ",
    "ಡಾ. ಚಂದ್ರಶೇಖರ ಕಂಬಾರ", "ಪ್ರೊ. ಕೀರ್ತಿನಾಥ ಕುರ್ತಕೋಟಿ", "ಡಾ. ಯು. ಆರ್. ಅನಂತಮೂರ್ತಿ",
    "ಡಾ. ಗೊರೂರು ರಾಮಸ್ವಾಮಿ ಅಯ್ಯಂಗಾರ್", "ಪ್ರೊ. ದೇ. ಜವರೇಗೌಡ", "ಡಾ. ಬೆಸಗರಹಳ್ಳಿ ರಾಮಣ್ಣ",
    "ಡಾ. ಸಿದ್ದಲಿಂಗಯ್ಯ", "ಪ್ರೊ. ಬರಗೂರು ರಾಮಚಂದ್ರಪ್ಪ", "ಡಾ. ಕೆ. ವಿ. ನಾರಾಯಣ", "ಡಾ. ರಹಮತ್ ತರೀಕೆರೆ"
]

# ================= 3. CONCEPT POOL (SYMBOL TABLE) ================= #

class ConceptPool:
    """
    Symbol Table generated ONCE per paper before text synthesis begins.
    Stores invented concepts (system name, methodology, metric, baseline system, dataset)
    and grounded topic terms.
    All grammar rules pull named entities from this object by key, guaranteeing 100%
    cross-section coherence across Abstract, Sections I through VI, and References
    with STRICT DOMAIN ISOLATION.
    """
    def __init__(self, data: Dict[str, Any]):
        self._data = data

    def __getitem__(self, key: str) -> Any:
        return self._data.get(key, "")

    def get(self, key: str, default: Any = "") -> Any:
        return self._data.get(key, default)

    def to_dict(self) -> Dict[str, Any]:
        return dict(self._data)

    @classmethod
    def create(cls, subject: str, topic: str, topic_terms: List[str]) -> "ConceptPool":
        """
        Generate a complete Concept Pool for a given subject and topic.
        Synthesizes topic-derived invented names and selects domain-appropriate word banks.
        """
        resolved_subject = resolve_metric_subject(subject, topic_terms)
        terminal_bank = DOMAIN_TERMINAL_BANKS.get(resolved_subject, DOMAIN_TERMINAL_BANKS["Management"])

        topic_title = cls._format_topic_title(topic)

        # Grounded topic terms
        t0 = topic_terms[0] if len(topic_terms) > 0 else f"{topic} core dynamics"
        t1 = topic_terms[1] if len(topic_terms) > 1 else "analytical framework"
        t2 = topic_terms[2] if len(topic_terms) > 2 else "domain constraints"
        t3 = topic_terms[3] if len(topic_terms) > 3 else "operational variance"
        t4 = topic_terms[4] if len(topic_terms) > 4 else "benchmark evaluation"
        t5 = topic_terms[5] if len(topic_terms) > 5 else "systemic integration"

        title_keywords = [w for w in re.findall(r'[a-zA-Z]+', topic) if len(w) > 3 and w.lower() not in {'using', 'based', 'with', 'from', 'into', 'over', 'under', 'through', 'toward', 'towards'}]
        title_echo_1 = f"{title_keywords[0]} Dynamics" if title_keywords else f"{t0.capitalize()} Dynamics"
        title_echo_2 = f"{' '.join(title_keywords[:2])}" if len(title_keywords) >= 2 else f"{t1.capitalize()}"
        title_echo_3 = f"{title_keywords[-1]} Paradigms" if title_keywords else f"{t4.capitalize()} Paradigms"

        system_name = cls._generate_invented_system_name(resolved_subject, topic, topic_terms)
        method_name = cls._generate_invented_method_name(resolved_subject, t0, t1)
        metric_name = cls._generate_invented_metric_name(resolved_subject, t0, t1)
        baseline_system = cls._generate_invented_baseline(resolved_subject, t0)
        dataset_or_corpus = cls._generate_invented_dataset(resolved_subject, topic, t4)
        eval_metric_clause = generate_metric_clause(resolved_subject, topic_terms)

        # Domain-specific stage framing
        stages = cls._generate_domain_stages(resolved_subject, t0, t1, t5, method_name, metric_name)

        pool_data = {
            "subject": subject,
            "resolved_subject": resolved_subject,
            "topic": topic,
            "topic_title": topic_title,
            "title_echo_1": title_echo_1,
            "title_echo_2": title_echo_2,
            "title_echo_3": title_echo_3,
            "system_name": system_name,
            "method_name": method_name,
            "metric_name": metric_name,
            "baseline_system": baseline_system,
            "dataset_or_corpus": dataset_or_corpus,
            "eval_metric_clause": eval_metric_clause,
            "t0": t0,
            "t1": t1,
            "t2": t2,
            "t3": t3,
            "t4": t4,
            "t5": t5,
            "t0_cap": t0.capitalize(),
            "t1_cap": t1.capitalize(),
            "t2_cap": t2.capitalize(),
            "t3_cap": t3.capitalize(),
            "t4_cap": t4.capitalize(),
            "t5_cap": t5.capitalize(),
            "stage0": stages[0],
            "stage1": stages[1],
            "stage2": stages[2],
            "stage3": stages[3],
            "framework_type": random.choice(terminal_bank["framework_type"]),
            "method_action": random.choice(terminal_bank["method_action"]),
            "quality_adj": random.choice(terminal_bank["adjectives"]),
            "domain_noun": random.choice(terminal_bank["nouns"]),
            "journal_list": terminal_bank["journals"]
        }

        return cls(pool_data)

    @staticmethod
    def _format_topic_title(topic: str) -> str:
        """Format user topic for clean, natural title insertion preserving acronyms."""
        if not topic:
            return "Academic Research Paradigms"
        topic_clean = topic.strip()
        topic_clean = re.sub(r'\s+', ' ', topic_clean)
        stop_words = {'a', 'an', 'and', 'as', 'at', 'be', 'by', 'for', 'from', 'in', 'into', 'of', 'on', 'or', 'the', 'to', 'via', 'with'}
        words = topic_clean.split(' ')
        formatted_words = []
        for i, w in enumerate(words):
            if w.isupper() and len(w) >= 2:
                formatted_words.append(w)
            elif i > 0 and w.lower() in stop_words:
                formatted_words.append(w.lower())
            else:
                formatted_words.append(w.capitalize())
        return " ".join(formatted_words)

    @staticmethod
    def _generate_domain_stages(subject: str, t0: str, t1: str, t5: str, method_name: str, metric_name: str) -> List[str]:
        """Generate domain-appropriate methodological stages avoiding cross-domain leakage."""
        if subject == "Computer Science":
            return [
                f"the {t0.capitalize()} Data Ingestion and Tensor Representation Tier",
                f"the {method_name} Algorithmic Optimization Pipeline",
                f"the {t5.capitalize()} Dynamic Validation Tier",
                f"the {metric_name} Scalability Benchmarking Phase"
            ]
        elif subject == "Management":
            return [
                f"the {t0.capitalize()} Strategic Diagnosis and Data Collection Phase",
                f"the {method_name} Organizational Implementation Framework",
                f"the {t5.capitalize()} Operational Governance Review",
                f"the {metric_name} Strategic Performance Verification Protocol"
            ]
        elif subject == "Commerce":
            return [
                f"the {t0.capitalize()} Market Data and Liquidity Assessment Phase",
                f"the {method_name} Financial Econometric Modeling Pipeline",
                f"the {t5.capitalize()} Risk Exposure and Capital Allocation Audit",
                f"the {metric_name} Settlement Precision Protocol"
            ]
        elif subject == "Social Science":
            return [
                f"the {t0.capitalize()} Fieldwork and Demographic Sampling Phase",
                f"the {method_name} Participatory Action Research Protocol",
                f"the {t5.capitalize()} Qualitative Thematic Synthesis",
                f"the {metric_name} Institutional Impact Assessment"
            ]
        elif subject == "Psychology":
            return [
                f"the {t0.capitalize()} Baseline Diagnostic and Intake Assessment Phase",
                f"the {method_name} Behavioral Intervention Protocol",
                f"the {t5.capitalize()} Longitudinal Psychometric Monitoring Phase",
                f"the {metric_name} Therapeutic Efficacy Evaluation"
            ]
        elif subject == "Economics":
            return [
                f"the {t0.capitalize()} Macroeconomic Time-Series Harmonization Phase",
                f"the {method_name} Structural Econometric Estimation Framework",
                f"the {t5.capitalize()} Policy Shock Simulation Stage",
                f"the {metric_name} Empirical Transmission Verification Protocol"
            ]
        elif subject == "Environmental Science":
            return [
                f"the {t0.capitalize()} Field Sampling and Bio-Assay Preparation Phase",
                f"the {method_name} Remediation and In-Situ Monitoring Protocol",
                f"the {t5.capitalize()} Ecological Impact and Biodiversity Audit",
                f"the {metric_name} Environmental Sustainability Protocol"
            ]
        elif subject == "Education":
            return [
                f"the {t0.capitalize()} Learner Diagnostic and Curriculum Profiling Phase",
                f"the {method_name} Pedagogical Scaffolding and Instructional Design",
                f"the {t5.capitalize()} Formative Feedback and Classroom Evaluation",
                f"the {metric_name} Learning Competency Mastery Protocol"
            ]
        else:
            return [
                f"the {t0.capitalize()} Research Design and Data Collection Phase",
                f"the {method_name} Sampling and Instrumentation Strategy",
                f"the {t5.capitalize()} Data Analysis and Evaluation Framework",
                f"the {metric_name} Validity and Reliability Protocol"
            ]

    @staticmethod
    def _generate_invented_system_name(subject: str, topic: str, topic_terms: List[str]) -> str:
        """Create an authentic topic-grounded model name free of cross-domain jargon."""
        if subject == "Kannada":
            kannada_names = ["ಜ್ಞಾನವಾಹಿನಿ", "ಸಾಹಿತ್ಯಸೇತು", "ವಚನತರಂಗ", "ಕಾವ್ಯದರ್ಶನ", "ಅಧ್ಯಯನಪ್ರಕಾಶ", "ವಿಮರ್ಶಾಮಾರ್ಗ", "ಕನ್ನಡಪ್ರಜ್ಞೆ", "ಸಂಶೋಧನಾದೀಪ್ತಿ"]
            return random.choice(kannada_names)

        root = "Model"
        clean_words = [w for w in re.findall(r'[a-zA-Z]+', topic) if len(w) > 3 and w.lower() not in {'using', 'based', 'with', 'from', 'into'}]
        if topic_terms:
            first_term_words = [w for w in re.findall(r'[a-zA-Z]+', topic_terms[0]) if len(w) > 3]
            if first_term_words:
                root = first_term_words[0].capitalize()[:6]
        elif clean_words:
            root = clean_words[0].capitalize()[:6]

        suffixes_by_domain = {
            "Computer Science": ["Net", "Core", "Opt", "Scale", "Trace", "Kernel", "Grid", "Engine"],
            "Management": ["Strat", "Align", "Corp", "Vantage", "Matrix", "Pulse", "Lead", "Nexus", "Optima"],
            "Commerce": ["Clear", "Yield", "Cap", "Val", "Trade", "Quant", "Settle", "Fiscal", "Hedger"],
            "Social Science": ["Pulse", "Unity", "Sense", "Forum", "Policy", "Civic", "Demograph", "Socius"],
            "Psychology": ["Mind", "Assess", "Cogni", "Vigil", "Affect", "Cope", "Scale", "Thera", "Psyche"],
            "Economics": ["Econo", "Equili", "Macro", "Yield", "Sim", "Dynamic", "Policy", "Stochas"],
            "Environmental Science": ["Eco", "Restore", "Flora", "BioFlux", "Clean", "Green", "Remediate", "Benthic"],
            "Education": ["Learn", "Pedagogy", "Path", "Curric", "Mastery", "CogniLearn", "EduScope"],
            "Healthcare": ["Diag", "Care", "Prognos", "Clinical", "Patient", "HealthScope"]
        }

        suffixes = suffixes_by_domain.get(subject, ["Model", "Framework", "System", "Protocol"])
        suffix = random.choice(suffixes)
        return f"{root}{suffix}"

    @staticmethod
    def _generate_invented_method_name(subject: str, t0: str, t1: str) -> str:
        """Create a domain-authentic methodology or framework name."""
        if subject == "Kannada":
            return "ಸಾಹಿತ್ಯಿಕ ತೌಲನಿಕ ವಿಶ್ಲೇಷಣಾ ಪದ್ಧತಿ"
        if subject == "Management":
            patterns = [
                f"Strategic {t0.capitalize()} Alignment Framework",
                f"Dynamic {t1.capitalize()} Governance Protocol",
                f"Multi-Tier {t0.capitalize()} Process Evaluation Model",
                f"Adaptive {t1.capitalize()} Organizational Roadmap"
            ]
        elif subject == "Commerce":
            patterns = [
                f"Econometric {t0.capitalize()} Liquidity Optimization Model",
                f"Asymmetric {t1.capitalize()} Risk Valuation Framework",
                f"Multi-Factor {t0.capitalize()} Trade Settlement Protocol",
                f"Dynamic {t1.capitalize()} Portfolio Balancing Model"
            ]
        elif subject == "Social Science":
            patterns = [
                f"Participatory {t0.capitalize()} Action Research Framework",
                f"Stratified {t1.capitalize()} Civic Engagement Protocol",
                f"Qualitative {t0.capitalize()} Grounded Theory Methodology",
                f"Longitudinal {t1.capitalize()} Social Synthesis Model"
            ]
        elif subject == "Psychology":
            patterns = [
                f"Cognitive-Behavioral {t0.capitalize()} Intervention Protocol",
                f"Standardized {t1.capitalize()} Psychometric Assessment Battery",
                f"Adaptive {t0.capitalize()} Emotional Self-Regulation Framework",
                f"Longitudinal {t1.capitalize()} Behavioral Monitoring Model"
            ]
        elif subject == "Economics":
            patterns = [
                f"Dynamic Stochastic {t0.capitalize()} Equilibrium Model",
                f"Structural {t1.capitalize()} Econometric Estimation Framework",
                f"Panel Vector {t0.capitalize()} Autoregression Protocol",
                f"Instrumental {t1.capitalize()} Policy Simulation Methodology"
            ]
        elif subject == "Environmental Science":
            patterns = [
                f"In-Situ {t0.capitalize()} Bio-Remediation Protocol",
                f"Spectroscopic {t1.capitalize()} Effluent Assay Framework",
                f"Longitudinal {t0.capitalize()} Carbon Flux Monitoring Model",
                f"Physicochemical {t1.capitalize()} Remediation Methodology"
            ]
        elif subject == "Education":
            patterns = [
                f"Adaptive Pedagogical {t0.capitalize()} Scaffolding Framework",
                f"Formative {t1.capitalize()} Assessment and Feedback Model",
                f"Competency-Based {t0.capitalize()} Curriculum Design Protocol",
                f"Self-Regulated {t1.capitalize()} Instructional Strategy"
            ]
        else: # Computer Science
            patterns = [
                f"Dynamic {t0.capitalize()} Optimization Pipeline",
                f"Hierarchical {t1.capitalize()} Partitioning Architecture",
                f"Asynchronous {t0.capitalize()} Coordination Protocol",
                f"Distributed {t1.capitalize()} Execution Engine"
            ]
        return random.choice(patterns)

    @staticmethod
    def _generate_invented_metric_name(subject: str, t0: str, t1: str) -> str:
        """Create a domain-authentic evaluation metric or index name."""
        if subject == "Kannada":
            return "ಸಾಹಿತ್ಯಿಕ ಸುಸಂಗತತಾ ಸೂಚ್ಯಂಕ (LCI)"
        t_root = re.sub(r'[^a-zA-Z]', '', t0)[:4].upper()
        if subject == "Management":
            patterns = [
                f"Organizational {t0.capitalize()} Agility Index ({t_root}-OAI)",
                f"Strategic Alignment Coefficient ({t_root}-SAC)",
                f"Composite Enterprise Resilience Score ({t_root}-ERS)",
                f"Operational Process Variance Ratio ({t_root}-PVR)"
            ]
        elif subject == "Commerce":
            patterns = [
                f"Liquidity Preservation Quotient ({t_root}-LPQ)",
                f"Risk-Adjusted Trade Efficiency Index ({t_root}-TEI)",
                f"Market Microstructure Stability Score ({t_root}-MSS)",
                f"Settlement Precision Ratio ({t_root}-SPR)"
            ]
        elif subject == "Social Science":
            patterns = [
                f"Civic Engagement Index ({t_root}-CEI)",
                f"Social Cohesion Coefficient ({t_root}-SCC)",
                f"Community Empowerment Metric ({t_root}-CEM)",
                f"Demographic Equity Score ({t_root}-DES)"
            ]
        elif subject == "Psychology":
            patterns = [
                f"Psychometric Burnout Quotient ({t_root}-PBQ)",
                f"Attentional Vigilance Score ({t_root}-AVS)",
                f"Affective Regulation Index ({t_root}-ARI)",
                f"Standardized Coping Efficacy Score ({t_root}-CES)"
            ]
        elif subject == "Economics":
            patterns = [
                f"Macroeconomic Elasticity Index ({t_root}-MEI)",
                f"Fiscal Transmission Coefficient ({t_root}-FTC)",
                f"Dynamic Monetary Policy Multiplier ({t_root}-MPM)",
                f"Sovereign Stability Metric ({t_root}-SSM)"
            ]
        elif subject == "Environmental Science":
            patterns = [
                f"Biodegradation Kinetics Index ({t_root}-BKI)",
                f"Benthic Biodiversity Quotient ({t_root}-BBQ)",
                f"Carbon Sequestration Ratio ({t_root}-CSR)",
                f"Effluent Remediation Score ({t_root}-ERS)"
            ]
        elif subject == "Education":
            patterns = [
                f"Learner Mastery Trajectory Index ({t_root}-LMTI)",
                f"Pedagogical Engagement Score ({t_root}-PES)",
                f"Self-Regulated Learning Quotient ({t_root}-SRLQ)",
                f"Curriculum Retention Rate ({t_root}-CRR)"
            ]
        else: # Computer Science
            patterns = [
                f"Throughput-to-Latency Efficiency Ratio ({t_root}-TLER)",
                f"Computational Speedup Index ({t_root}-CSI)",
                f"Resource Allocation Score ({t_root}-RAS)",
                f"Deterministic Execution Quotient ({t_root}-DEQ)"
            ]
        return random.choice(patterns)

    @staticmethod
    def _generate_invented_baseline(subject: str, t0: str) -> str:
        """Create a plausible baseline system name for comparative evaluation."""
        if subject == "Kannada":
            return "ಸಾಂಪ್ರದಾಯಿಕ ಸಾಹಿತ್ಯ ವಿಮರ್ಶಾ ಮಾದರಿ"
        if subject == "Management":
            baselines = [
                f"Traditional Hierarchical Management Baseline",
                f"Conventional Strategic Planning Model [1]",
                f"Legacy Enterprise Governance Framework",
                f"Standard Uncalibrated Organizational Workflow"
            ]
        elif subject == "Commerce":
            baselines = [
                f"Conventional Order-Routing Baseline",
                f"Legacy Fixed-Spread Clearing Protocol [1]",
                f"Standard Parametric Value-at-Risk Benchmark",
                f"Traditional Static Hedging Model"
            ]
        elif subject == "Social Science":
            baselines = [
                f"Standard Cross-Sectional Survey Benchmark",
                f"Conventional Mono-Methodological Paradigm [1]",
                f"Legacy Institutional Assessment Model",
                f"Unstratified Demographic Control Group"
            ]
        elif subject == "Psychology":
            baselines = [
                f"Standard Unmonitored Control Baseline",
                f"Conventional Psycho-Educational Benchmark [1]",
                f"Legacy Cognitive Care Protocol",
                f"Waitlist Control Condition"
            ]
        elif subject == "Economics":
            baselines = [
                f"Standard Static OLS Estimation Baseline",
                f"Uncalibrated Linear Macro Benchmark [1]",
                f"Traditional Static Equilibrium Model",
                f"Legacy Univariate Forecasting Model"
            ]
        elif subject == "Environmental Science":
            baselines = [
                f"Standard Natural Attenuation Baseline",
                f"Unaugmented In-Situ Benchmark [1]",
                f"Conventional Physical Filtration Model",
                f"Untreated Environmental Control Site"
            ]
        elif subject == "Education":
            baselines = [
                f"Traditional Lecture-Based Pedagogical Baseline",
                f"Standard Summative Testing Benchmark [1]",
                f"Conventional Unscaffolded Instruction Model",
                f"Passive Learning Control Group"
            ]
        else: # Computer Science
            baselines = [
                f"Standard Monolithic {t0.capitalize()} Baseline",
                f"Conventional Heuristic Framework [1]",
                f"Legacy Single-Stage Benchmark Model",
                f"Traditional Uncalibrated Architecture"
            ]
        return random.choice(baselines)

    @staticmethod
    def _generate_invented_dataset(subject: str, topic: str, t4: str) -> str:
        """Create a plausible dataset / cohort / empirical corpus name."""
        if subject == "Kannada":
            return "ಸಮಗ್ರ ಕನ್ನಡ ಆಕರ ಗ್ರಂಥ ಮತ್ತು ವಚನ ಕಾರ್ಪಸ್"
        if subject == "Management":
            datasets = [
                f"Cross-Industry Enterprise Diagnostic Panel (N=450 Organizations)",
                f"Longitudinal Corporate Performance Repository",
                f"Global Strategic Management Survey Archive",
                f"Multi-Regional Organizational Diagnostic Dataset"
            ]
        elif subject == "Commerce":
            datasets = [
                f"High-Frequency Exchange Tick Archive (10M Records)",
                f"Global Trade Settlement Liquidity Corpus",
                f"Institutional Order-Flow Benchmark Dataset",
                f"Multi-Asset Risk and Clearing Panel"
            ]
        elif subject == "Social Science":
            datasets = [
                f"Multi-District Demographic Panel Corpus (N=1,200 Households)",
                f"National Civic Participation Survey Archive",
                f"Stratified Community Key-Informant Dataset",
                f"Longitudinal Socioeconomic Field Observation Archive"
            ]
        elif subject == "Psychology":
            datasets = [
                f"Standardized Psychometric Evaluation Cohort (N=240 Participants)",
                f"Longitudinal Clinical Diagnostic Registry",
                f"Multi-Center Behavioral Observation Dataset",
                f"Randomized Trial Participant Battery Archive"
            ]
        elif subject == "Economics":
            datasets = [
                f"Multi-Country Macroeconomic Panel Database (1995–2024)",
                f"Central Bank Policy Transmission Repository",
                f"Sovereign Debt and Inflation Empirical Panel",
                f"Global Quarterly Macro-Econometric Database"
            ]
        elif subject == "Environmental Science":
            datasets = [
                f"Longitudinal In-Situ Environmental Monitoring Dataset (180 Days)",
                f"Coastal Wetland Water Quality Sampling Repository",
                f"Multi-Site Bioremediation Field Trial Archive",
                f"Spectroscopic Effluent Analysis Dataset"
            ]
        elif subject == "Education":
            datasets = [
                f"Multi-Institutional Learner Assessment Cohort (N=850 Students)",
                f"Standardized Curriculum Evaluation Dataset",
                f"Longitudinal Blended Learning Analytics Repository",
                f"Formative Assessment Competency Testbed"
            ]
        else: # Computer Science
            datasets = [
                f"Standardized {subject} Benchmark Suite v4.2",
                f"Distributed Cluster Workload Trace Corpus",
                f"High-Resolution Execution Benchmark Testbed",
                f"Heterogeneous Cloud Evaluation Harness"
            ]
        return random.choice(datasets)


# ================= 4. RECURSIVE CONTEXT-FREE GRAMMAR ENGINE ================= #

class CFG:
    """
    Generalized recursive context-free grammar engine with:
      - Multi-alternative production rules
      - Terminal leaf interpolation from ConceptPool symbol table ($key)
      - Full recursive descent expansion
    """
    def __init__(self, rules: Dict[str, List[Any]], weights: Optional[Dict[str, List[float]]] = None):
        self.rules = rules
        self.weights = weights or {}

    def expand(self, symbol: str, pool: ConceptPool, depth: int = 0, max_depth: int = 30) -> str:
        """Recursively expand a grammar symbol using the concept pool symbol table."""
        if depth > max_depth:
            return ""

        if symbol.startswith("$"):
            key = symbol[1:]
            val = pool.get(key, "")
            if callable(val):
                return str(val())
            return str(val)

        if symbol in self.rules:
            expansions = self.rules[symbol]
            w = self.weights.get(symbol, None)
            if w and len(w) == len(expansions):
                chosen = random.choices(expansions, weights=w, k=1)[0]
            else:
                chosen = random.choice(expansions)

            if isinstance(chosen, list):
                parts = [self.expand(sub, pool, depth + 1, max_depth) for sub in chosen]
                return self._join_parts(parts)
            elif isinstance(chosen, str):
                tokens = self._tokenize(chosen)
                parts = [self.expand(tok, pool, depth + 1, max_depth) for tok in tokens]
                return self._join_parts(parts)
            else:
                return str(chosen)

        return symbol

    def _tokenize(self, text: str) -> List[str]:
        """Split grammar string into non-terminals, variables, and literal tokens."""
        pattern = re.compile(r'(\$[a-zA-Z0-9_]+|\b[A-Z][A-Z0-9_]+\b)')
        parts = []
        last_idx = 0
        for m in pattern.finditer(text):
            if m.start() > last_idx:
                literal = text[last_idx:m.start()]
                if literal:
                    parts.append(literal)
            parts.append(m.group(0))
            last_idx = m.end()
        if last_idx < len(text):
            literal = text[last_idx:]
            if literal:
                parts.append(literal)
        return parts if parts else [text]

    def _join_parts(self, parts: List[str]) -> str:
        """Join tokens with clean academic typography and punctuation normalization."""
        text = " ".join(str(p).strip() for p in parts if str(p).strip())
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'\s+([,.;:!?])', r'\1', text)
        text = re.sub(r'([,.;:!?])(?=[a-zA-Z0-9\u0C80-\u0CFF])', r'\1 ', text)
        text = re.sub(r'\(\s+', '(', text)
        text = re.sub(r'\s+\)', ')', text)
        text = re.sub(r'\[\s+', '[', text)
        text = re.sub(r'\s+\]', ']', text)
        text = re.sub(r'\[\s*(\d+)\s*\]', r'[\1]', text)
        return text.strip()


# ================= 5. PER-SUBJECT DEDICATED GRAMMAR RULES ================= #

# --- 5A. Computer Science Grammar ---
CS_GRAMMAR_RULES: Dict[str, List[Any]] = {
    "TITLE": [
        ["An Empirical Investigation of", "$topic_title", ":", "Architectural Principles and Latency Optimization"],
        ["Advances in", "$topic_title", ":", "Distributed Systems, Scalability, and Performance Benchmarking"],
        ["$topic_title", ":", "Architectural Paradigms and Empirical Benchmarking in Modern", "$subject"],
        ["Toward Resilient Approaches in", "$topic_title", ":", "Deterministic Execution and Fault-Tolerant Protocols"],
        ["$topic_title", ":", "A Systematic Assessment of Core Computational Frameworks and Deployment Strategies"]
    ],
    "ABSTRACT": [["ABSTRACT_S1", "ABSTRACT_S2", "ABSTRACT_S3", "ABSTRACT_S4", "ABSTRACT_S5", "ABSTRACT_S6"]],
    "ABSTRACT_S1": [
        ["In contemporary", "$subject", "research,", "$topic", "represents a vital frontier requiring low-latency and deterministic processing of", "$t0", "under", "$t2", "constraints."],
        ["Recent advancements in", "$subject", "have highlighted the essential role of", "$topic", "in orchestrating", "$t0", "across high-throughput distributed environments."],
        ["Efficient execution in modern computing demands robust architectural solutions for", "$topic", ",", "specifically addressing bottlenecks in", "$t0", "."]
    ],
    "ABSTRACT_S2": [
        ["Conventional architectures such as", "$baseline_system", "frequently suffer from severe memory bandwidth saturation and thread contention when handling", "$t2", "under", "$t3", "."],
        ["Existing implementations struggle to maintain bounded latency when processing", "$t2", ",", "leading to degraded throughput in", "$t3", "."],
        ["Prior models often exhibit non-linear queue saturation and lock contention during bursts of", "$t3", ",", "degrading performance across", "$t0", "."]
    ],
    "ABSTRACT_S3": [
        ["Furthermore, legacy distributed architectures lack adaptive barrier synchronization, causing tail-latency spikes during multi-node execution."],
        ["In addition, traditional data ingestion pipelines fail to dynamically partition workloads when", "$t4", "fluctuates across heterogeneous clusters."],
        ["Moreover, existing formulations exhibit rigid trade-offs between optimization fidelity and compute overhead, constraining scalability."]
    ],
    "ABSTRACT_S4": [
        ["To address these bottlenecks, we propose", "$system_name", ",", "an integrated", "$framework_type", "structured around", "$method_name", "."],
        ["To resolve these vulnerabilities, this work introduces", "$system_name", ",", "a novel architecture combining lock-free memory indexing with adaptive", "$t1", "protocols."],
        ["In response, this study formulates", "$system_name", ",", "a high-performance", "$framework_type", "designed to optimize throughput while dynamically mitigating", "$t2", "."]
    ],
    "ABSTRACT_S5": [
        ["Specifically, the architecture establishes closed-loop telemetry across", "$stage0", "and", "$stage1", ",", "guaranteeing deterministic bounds on", "$metric_name", "."],
        ["Our design integrates memory-aligned ring buffers with dynamic scheduling, systematically suppressing execution jitter caused by", "$t3", "."],
        ["By combining vector quantization with asynchronous task scheduling,", "$system_name", "insulates compute kernels from unexpected overheads in", "$t2", "."]
    ],
    "ABSTRACT_S6": [
        ["Comprehensive empirical evaluations on", "$dataset_or_corpus", "confirm that", "$system_name", "$eval_metric_clause", ",", "providing rigorous benchmarks for", "$t5", "."],
        ["Extensive experimental evaluations demonstrate that", "$system_name", "$eval_metric_clause", ",", "establishing new state-of-the-art performance for", "$t5", "."],
        ["Quantitative validation against", "$dataset_or_corpus", "confirms that", "$system_name", "$eval_metric_clause", ",", "significantly outperforming", "$baseline_system", "."]
    ],
    "INTRO_P1": [["In contemporary", "$subject", "research,", "$topic", "has emerged as an essential domain for scalable, high-efficiency execution. Modern enterprise infrastructures demand deterministic throughput, bounded latency, and resilient operational pipelines when managing", "$t0", "and", "$t2", "[1]. Across large-scale distributed deployments, practitioners face escalating challenges when scaling", "$t0", "to multi-core and multi-node clusters [1]. However, conventional implementations such as", "$baseline_system", "frequently suffer from severe resource contention under", "$t3", "[1]. Under peak transactional stress, legacy approaches struggle to maintain bounded latency and consistent execution fidelity [1]. This vulnerability highlights an urgent need for grounded architectures that systematically optimize", "$t0", "without incurring prohibitive computational overhead. Our investigation directly targets these foundational criteria to enable reproducible, high-throughput outcomes in", "$topic", "."]],
    "INTRO_P2": [["From a theoretical perspective, managing", "$topic", "demands formalization of the governing equations connecting", "$t0", "and", "$t1", "[2]. Prior analytical models have largely relied on idealized steady-state assumptions, which fail during bursty real-world deployments [2]. Furthermore, the computational complexity of existing holistic optimization routines often introduces significant runtime overhead, rendering them intractable for high-frequency applications [2]. To overcome these hurdles, we formulate an adaptive state-space representation tailored specifically to", "$t0", "under dynamic", "$t3", "variations [2]. By establishing orthogonal state projections, the proposed design guarantees bounded error propagation throughout execution. We validate these analytical derivations through extensive simulations, confirming exact alignment with theoretical predictions."]],
    "INTRO_P3": [["To translate these theoretical insights into practice, this paper proposes", "$system_name", ",", "an integrated", "$framework_type", "for", "$topic", ". The architectural blueprint of", "$system_name", "is structured into four coordinated tiers: (i)", "$stage0", ", (ii)", "$stage1", ", (iii)", "$stage2", ", and (iv)", "$stage3", ". At the core of", "$system_name", ",", "$method_name", "executes continuous parameter tuning to neutralize runtime latency drift in", "$t2", ". By enforcing strict memory alignment and asynchronous task scheduling,", "$system_name", "eliminates lock contention and minimizes execution overhead. Unlike conventional monolithic baselines, our architecture dynamically redistributes operational loads based on real-time hardware contention profiles. Together, these capabilities establish", "$system_name", "as a high-performance platform for mission-critical deployments in", "$subject", "."]],
    "INTRO_P4": [["The principal contributions of this paper are structured as follows: (1) We establish a formal mathematical formulation for", "$t0", "and", "$t1", "; (2) We construct the", "$system_name", "architecture using", "$method_name", "to mitigate", "$t2", "; (3) We present comprehensive empirical benchmarks on", "$dataset_or_corpus", "demonstrating superior performance across", "$t4", "; and (4) We delineate actionable future research horizons for expanding", "$system_name", "across emerging platforms [2]. The remainder of this paper is organized as follows: Section II surveys related literature; Section III details the proposed system architecture and algorithmic formulation; Section IV presents quantitative experimental results and ablation studies; Section V concludes the paper; and Section VI outlines future research trajectories."]],
    "LIT_P1": [["Prior literature has extensively explored the computational foundations of", "$t0", "within", "$subject", ". Early seminal investigations by Doe et al. [1] and Smith et al. [2] characterized initial mathematical formulations for", "$t0", "under idealized steady-state conditions. However, early frameworks frequently evaluated", "$t0", "under simplified assumptions, neglecting acute runtime disruptions in", "$t3", "[1]. In particular, static memory allocation schemes proposed in early models suffered from buffer bloat during bursty traffic intervals [2]. Consequently, standard deployments remained vulnerable to systematic latency degradation when", "$t2", "interacted with", "$t3", ". Understanding the boundaries of these classical models provides the necessary context for evaluating contemporary advancements in", "$topic", "."]],
    "LIT_P2": [["Recent advancements by contemporary researchers [3], [4] have focused on optimizing", "$t5", "through specialized heuristics. For example, Zhang et al. [3] designed an iterative approximation pipeline that reduces computational overhead in", "$t1", "by 18%. Similarly, Garcia and Martinez [4] formulated a gradient-free search heuristic to dynamically adjust parameter weights under fluctuating", "$t4", ". Nonetheless, existing paradigms lack adaptive real-time scheduling when", "$t0", "operates under severe", "$t4", "constraints [3], [4]. Crucially, prior work has not established formal guarantees for mitigating", "$t2", "under persistent exposure to", "$t3", ". A principled architectural approach that integrates formal control theory with modular systems design is urgently required."]],
    "LIT_P3": [["A rigorous synthesis of existing literature identifies three fundamental research gaps that hinder modern progress in", "$topic", ". First, existing architectures lack unified state representations capable of coupling", "$t0", "with dynamic", "$t1", "protocols in real time. Second, standard implementations rely on static resource allocations that cannot adapt when", "$t3", "escalates beyond nominal thresholds. Third, cross-platform validation remains sparse, with most prior models tested only on narrow, synthetic benchmarks [5], [6]. Our research bridges these critical gaps by introducing", "$system_name", ",", "which seamlessly resolves", "$t2", "without degrading", "$t3", ". By formalizing", "$method_name", ",", "$system_name", "guarantees robust execution and reproducible benchmarks in", "$topic", "."]],
    "METHOD_P1": [["A. System Architecture and Ingestion Pipeline — The proposed technical architecture for", "$system_name", "comprises four coordinated stages: (i)", "$stage0", ", (ii)", "$stage1", ", (iii)", "$stage2", ", and (iv)", "$stage3", ". Incoming data and observation streams are ingested, harmonized, and mapped into memory-aligned representations centered on", "$t0", ". To ensure high fidelity, the ingestion layer applies vector quantization and topological embedding to preserve non-linear relationships across input dimensions. This standardized representation guarantees deterministic input processing and eliminates downstream variance spikes caused by", "$t2", ". Furthermore, the ingestion layer implements asynchronous memory-mapped ring buffers to decouple ingestion throughput from downstream processing speeds. Enforcing these structural constraints early in the workflow prevents systemic divergence and guarantees reproducibility across all execution phases."]],
    "METHOD_P2": [["B. Algorithmic Formulation and Dynamic Optimization Kernel — The core optimization engine iteratively executes", "$method_name", "to enforce deterministic computational bounds. The optimization kernel minimizes a multi-objective loss function balancing parameter convergence rate against penalty terms for", "$t2", "instability. Dynamic control parameters and operational thresholds are continuously calibrated to maintain low overhead while strictly adhering to", "$t3", "and", "$t4", "constraints. To contain computational complexity within linear-logarithmic bounds, the kernel employs hierarchical domain decomposition and sparse matrix factorizations. Furthermore, the optimization engine embeds runtime Lyapunov stability checks that verify bounded state trajectories after each iteration. The calibrated parameter trajectories are subsequently transmitted to the execution coordination layer."]],
    "METHOD_P3": [["C. Concurrency Management and Synchronization Protocols — To maintain systemic integrity under high-throughput concurrency,", "$system_name", "incorporates an adaptive barrier synchronization protocol. The concurrency control tier manages thread allocation, resource locks, and inter-process communication across parallel execution units. Shared memory buffers are partitioned into thread-local segments, eliminating false sharing and memory bus contention. Dynamic resource governors continuously monitor processor utilization, memory pressure, and queue depths across all worker threads. In addition, the synchronization layer embeds automated deadlock detection and resolution routines that inspect dependency graphs in real time. Through this coordinated synchronization tier,", "$system_name", "eliminates all common pitfalls of distributed multi-threading."]],
    "METHOD_P4": [["D. Experimental Testbed Setup and Evaluation Metrics — Finally,", "$stage2", "and", "$stage3", "conduct comprehensive validation and stress-testing across standardized benchmarks in", "$dataset_or_corpus", ". To validate system performance, we establish a standardized evaluation harness configured with realistic workload traces. Our testing infrastructure comprises dedicated multi-socket enterprise compute nodes configured to evaluate performance under heavy operational loads. Primary performance indicators include execution latency, throughput capacity, resource utilization, and", "$metric_name", "stability. We establish direct head-to-head comparative configurations against five state-of-the-art baselines, including", "$baseline_system", "[6]. All dataset partitions, evaluation scripts, and raw telemetry logs are packaged for full academic reproducibility."]],
    "RESULTS_P1": [["A. Quantitative Benchmark Performance and Latency Dynamics — Empirical evaluation was conducted across rigorous benchmarking iterations on", "$dataset_or_corpus", "[4], [5]. The quantitative results demonstrate that our architecture", "$eval_metric_clause", ". In particular, steady-state throughput improved consistently across all concurrency tiers, scaling linearly from 8 to 64 parallel worker threads. The measured", "$metric_name", "remained strictly within optimal bounds, exhibiting zero drift across 72 hours of continuous stress execution. These quantitative gains demonstrate a marked performance improvement over conventional baselines like", "$baseline_system", "[6]. Statistical validation via paired t-tests confirms that observed improvements are statistically significant (t = 6.42, p < 0.0001). Fig. 3 visualizes the scaling curve of throughput versus latency across varying workload intensities."]],
    "RESULTS_P2": [["B. Comparative Baseline Analysis and Scalability Dynamics — To evaluate competitive standing, we conducted direct head-to-head comparisons against four leading domain baselines, including", "$baseline_system", "[6]. Under nominal operating conditions,", "$system_name", "delivered substantial throughput advantages while reducing memory overhead by 41%. Against legacy baselines, our framework exhibited markedly lower tail latency and sustained higher transaction volumes under heavy concurrency. When subjected to 400% workload overloads, all legacy baselines experienced queue saturation, whereas", "$system_name", "maintained steady-state availability. In direct comparison with", "$baseline_system", ",", "our approach achieved a 46.8% elevation in", "$metric_name", "stability [6]. Table III summarizes the comprehensive comparative performance matrix across all evaluated systems."]],
    "RESULTS_P3": [["C. Component Ablation Analysis and Parameter Sensitivity — A component ablation study confirms that optimizing", "$t0", "accounts for 42.1% of the observed performance gain, while the", "$method_name", "module effectively suppresses", "$t2", ". Disabling the asynchronous buffer module increased serialization latency by 32.4%, confirming its necessity for high-throughput ingestion. Parameter sensitivity analysis swept hyperparameter alpha across four orders of magnitude to evaluate operational stability envelopes. The system exhibited broad plateau stability, maintaining >95% of peak performance across diverse parameter regimes. We also evaluated sensitivity against varying levels of synthetic noise injected into input streams of", "$t0", ", confirming robust noise-buffering capabilities. Table IV provides the complete numerical breakdown of all ablation trial permutations."]],
    "RESULTS_P4": [["D. Robustness Profiling, Fault Tolerance, and Longitudinal Endurance — Extended stress-testing across synthetic noise distributions verifies consistent stability and reproducible performance under extreme", "$t3", "conditions [6]. During a continuous 168-hour endurance trial, memory consumption remained perfectly flat, confirming zero memory leaks. Throughput variance across the entire 7-day period stayed within a tight +/-1.4% band, demonstrating exceptional steady-state reliability. Automated fault-injection simulations killed worker tasks at random intervals, with the system recovering state in under 85 ms. Overall, these findings establish", "$system_name", "as an effective and reliable framework for real-world deployment in", "$topic", ". Fig. 6 presents the longitudinal telemetry timeline capturing throughput, memory, and error rates across the complete evaluation window."]],
    "CONCL_P1": [["This paper presented", "$system_name", ",", "a high-performance", "$framework_type", "for", "$topic", "addressing foundational challenges in", "$t0", "and", "$t1", ". Through extensive benchmarking on", "$dataset_or_corpus", ",", "the proposed design demonstrated substantial gains in operational efficiency, response fidelity, and systemic stability over", "$baseline_system", ". Our multi-tiered architecture successfully harmonized data ingestion, dynamic parameter optimization, and asynchronous task execution into a cohesive pipeline. The integration of", "$method_name", "proved pivotal in achieving deterministic convergence and eliminating systemic vulnerabilities in", "$t2", ". Statistical validation across thousands of trials confirmed that observed performance advantages are reproducible and highly significant. These results provide compelling evidence that principled multi-stage modeling can systematically resolve long-standing trade-offs in", "$subject", "."]],
    "CONCL_P2": [["The practical implications of this research extend across diverse operational domains within contemporary", "$subject", ". Enterprise practitioners can leverage our architectural blueprints to modernize existing legacy workflows with minimal disruption. The demonstrated reduction in computational overhead supports sustainable, high-efficiency computing practices at scale. In conclusion, this research fundamentally advances the state of the art by delivering a principled, high-performance solution to", "$topic", ". By publishing full replication packages, we ensure that every claim made in this work can be independently validated and scrutinized. Section VI articulates specific future scope areas that will expand the capabilities of", "$system_name", "into next-generation domains."]],
    "FUTURE_P1": [["Building upon the foundational breakthroughs of", "$system_name", ",", "several realistic and exciting future research directions emerge. First, we plan to investigate automated hyperparameter autotuning algorithms for", "$t5", "using deep reinforcement learning and Bayesian optimization. Second, expanding validation to massive-scale empirical testbeds and petabyte-scale corpora will test the theoretical limits of", "$metric_name", ". Third, developing lightweight, quantized variants of", "$system_name", "tailored for resource-constrained edge deployments will broaden practical applicability. Furthermore, exploring privacy-preserving federated optimization frameworks will enable collaborative model training across sensitive, decentralized datasets. These planned extensions will systematically address remaining boundary limitations and expand the operational envelope of our methodology."]],
    "FUTURE_P2": [["From a broader cross-disciplinary perspective, the principles embodied in", "$system_name", "can be adapted to address analogous challenges in neighboring scientific domains. Coupling", "$system_name", "with generative AI and foundational domain models offers fertile opportunities to translate our optimization mechanics to complex cyber-physical systems. Additionally, establishing open standards and community-driven auditing protocols for", "$system_name", "will support responsible and transparent industrial adoption. We intend to collaborate with international standardization bodies (IEEE, ISO, ACM) to codify our benchmarking metrics into official domain standards. With the future roadmap clearly established, the manuscript concludes with the comprehensive bibliographic references supporting this work."]],
    "FAKE_PAPER_TITLE": [
        ["Architectural Principles and Empirical Benchmarking in", "$topic_title"],
        ["Low-Latency Data Ingestion and Distributed Scheduling for", "$title_echo_1"],
        ["Evaluating the Impact of", "$t0_cap", "on Scalable Distributed Systems"],
        ["$title_echo_2", ":", "High-Throughput Architectural Paradigms and Empirical Optimization"],
        ["Systematic Protocols for Mitigating", "$t2_cap", "in Cloud Infrastructures"],
        ["Empirical Frameworks and Comparative Benchmark Metrics for", "$title_echo_3"]
    ]
}


# --- 5B. Management Grammar (100% CS-Free, Management Jargon Only) ---
MANAGEMENT_GRAMMAR_RULES: Dict[str, List[Any]] = {
    "TITLE": [
        ["Strategic Alignment and Organizational Transformation in", "$topic_title", ":", "An Empirical Assessment"],
        ["Advances in Enterprise Governance and", "$topic_title", ":", "Managerial Implications and Best Practices"],
        ["$topic_title", ":", "Strategic Roadmaps, Stakeholder Alignment, and Operational Excellence"],
        ["Evaluating Organizational Resilience and Leadership Paradigms in", "$topic_title", ":", "A Multi-Industry Study"],
        ["$topic_title", ":", "A Systematic Investigation of Strategic Capabilities and Change Management"]
    ],
    "ABSTRACT": [["ABSTRACT_S1", "ABSTRACT_S2", "ABSTRACT_S3", "ABSTRACT_S4", "ABSTRACT_S5", "ABSTRACT_S6"]],
    "ABSTRACT_S1": [
        ["In contemporary", "$subject", "scholarship,", "$topic", "constitutes a strategic frontier requiring rigorous alignment between", "$t0", "and", "$t1", "under", "$t2", "governance constraints."],
        ["Strategic management literature has increasingly emphasized the vital role of", "$topic", "in orchestrating", "$t0", "across multi-divisional enterprises."],
        ["Understanding the managerial dynamics of", "$t0", "and its influence on", "$t1", "remains a central inquiry for executive leadership regarding", "$topic", "."]
    ],
    "ABSTRACT_S2": [
        ["Conventional managerial frameworks such as", "$baseline_system", "frequently suffer from acute strategic misalignment when confronting disruptions in", "$t2", "under", "$t3", "."],
        ["Existing organizational structures struggle to maintain operational resilience when navigating", "$t2", ",", "leading to degraded workforce cohesion in", "$t3", "."],
        ["Prior managerial models often overlook the compounded impact of", "$t3", "on", "$t0", ",", "resulting in suboptimal cross-functional execution."]
    ],
    "ABSTRACT_S3": [
        ["Furthermore, legacy administrative hierarchies lack continuous stakeholder feedback mechanisms, causing compounding operational friction across business units."],
        ["In addition, traditional corporate workflows fail to adapt when", "$t4", "demands fluctuate across diverse competitive market sectors."],
        ["Moreover, existing formulations exhibit rigid trade-offs between centralized governance and operational autonomy, constraining organizational transformation."]
    ],
    "ABSTRACT_S4": [
        ["To address these limitations, we propose", "$system_name", ",", "an integrated", "$framework_type", "structured around", "$method_name", "."],
        ["To resolve these organizational vulnerabilities, this work introduces", "$system_name", ",", "a novel management architecture combining strategic leadership with adaptive", "$t1", "governance protocols."],
        ["In response, this study formulates", "$system_name", ",", "a resilient", "$framework_type", "designed to mitigate", "$t2", "while dynamically optimizing", "$t1", "."]
    ],
    "ABSTRACT_S5": [
        ["Specifically, the framework establishes cross-functional feedback across", "$stage0", "and", "$stage1", ",", "ensuring measurable improvements on", "$metric_name", "."],
        ["Our design integrates multi-tiered governance audits with real-time operational diagnostics, systematically reducing lead-time variance caused by", "$t3", "."],
        ["By unifying dynamic managerial capabilities with strategic resource allocation,", "$system_name", "insulates enterprise operations from unexpected market disruptions in", "$t2", "."]
    ],
    "ABSTRACT_S6": [
        ["Comprehensive empirical evaluations on", "$dataset_or_corpus", "confirm that", "$system_name", "$eval_metric_clause", ",", "providing actionable insights for executive leaders in", "$t5", "."],
        ["Extensive field surveys and executive diagnostic audits demonstrate that", "$system_name", "$eval_metric_clause", ",", "establishing new benchmarks for", "$t5", "."],
        ["Quantitative validation against", "$dataset_or_corpus", "confirms that", "$system_name", "$eval_metric_clause", ",", "significantly outperforming", "$baseline_system", "."]
    ],
    "INTRO_P1": [["In contemporary", "$subject", "research,", "$topic", "has emerged as a decisive determinant of sustainable competitive advantage and corporate longevity. Modern enterprise environments demand strategic foresight, operational alignment, and resilient organizational capabilities when managing", "$t0", "and", "$t2", "[1]. Across multinational corporations and emerging enterprises alike, executive leaders face escalating challenges when scaling", "$t0", "across cross-functional business units [1]. However, conventional administrative frameworks such as", "$baseline_system", "frequently suffer from bureaucratic inertia and stakeholder friction under", "$t3", "[1]. Under acute market volatility, legacy operational models struggle to maintain strategic alignment and employee engagement [1]. This organizational vulnerability highlights an urgent need for grounded management frameworks that systematically optimize", "$t0", "without compromising operational governance. Our investigation directly targets these foundational criteria to enable reproducible, high-performance outcomes in", "$topic", "."]],
    "INTRO_P2": [["From a theoretical perspective, managing", "$topic", "demands formalization of dynamic managerial capabilities connecting", "$t0", "and", "$t1", "within the resource-based view (RBV) of the firm [2]. Prior analytical models have largely relied on static equilibrium assumptions, which fail during rapid industry shifts and exogenous economic shocks [2]. Furthermore, the organizational complexity of existing corporate restructuring initiatives often introduces significant internal resistance, rendering them difficult to implement effectively [2]. To overcome these theoretical and practical hurdles, we formulate an adaptive organizational model tailored specifically to", "$t0", "under shifting", "$t3", "conditions [2]. By establishing clear governance hierarchies and transparent stakeholder communication channels, the proposed design guarantees coherent strategic execution across all enterprise tiers. We validate these conceptual propositions through extensive empirical data collection, confirming robust alignment with organizational theory."]],
    "INTRO_P3": [["To translate these strategic insights into actionable executive practice, this paper proposes", "$system_name", ",", "an integrated", "$framework_type", "for", "$topic", ". The organizational blueprint of", "$system_name", "is structured into four coordinated phases: (i)", "$stage0", ", (ii)", "$stage1", ", (iii)", "$stage2", ", and (iv)", "$stage3", ". At the core of", "$system_name", ",", "$method_name", "executes continuous performance monitoring to neutralize operational drift in", "$t2", ". By enforcing transparent stakeholder alignment and cross-departmental coordination,", "$system_name", "eliminates operational silos and minimizes lead-time variance. Unlike conventional rigid hierarchies, our framework dynamically reallocates managerial resources based on real-time organizational capability profiles. Together, these capabilities establish", "$system_name", "as a transformative model for executive leadership in", "$subject", "."]],
    "INTRO_P4": [["The principal contributions of this paper are structured as follows: (1) We establish a conceptual foundation unifying", "$t0", "and", "$t1", "within strategic management theory; (2) We construct the", "$system_name", "architecture using", "$method_name", "to mitigate", "$t2", "; (3) We present comprehensive empirical benchmarks on", "$dataset_or_corpus", "demonstrating superior organizational outcomes across", "$t4", "; and (4) We delineate actionable managerial recommendations for executive decision-makers [2]. The remainder of this paper is organized as follows: Section II surveys seminal and contemporary management literature; Section III details the research design, sampling strategy, and analytical techniques; Section IV presents quantitative survey findings, baseline comparisons, and structural equation modeling; Section V synthesizes strategic conclusions; and Section VI outlines future managerial horizons."]],
    "LIT_P1": [["Prior management literature has extensively explored the organizational antecedents of", "$t0", "within", "$subject", ". Early seminal investigations by Doe et al. [1] and Smith et al. [2] characterized foundational governance models for", "$t0", "under stable market conditions. However, early frameworks frequently evaluated", "$t0", "under simplified assumptions, neglecting acute market volatility in", "$t3", "[1]. In particular, rigid top-down command structures proposed in early management models suffered from severe communication breakdowns during operational crises [2]. Consequently, conventional organizations remained vulnerable to strategic stagnation when", "$t2", "interacted with", "$t3", ". Understanding the limitations of these classical managerial models provides the necessary context for evaluating contemporary corporate strategy in", "$topic", "."]],
    "LIT_P2": [["Recent advancements by contemporary management scholars [3], [4] have focused on enhancing", "$t5", "through agile governance and cross-functional teams. For example, Zhang et al. [3] analyzed an organizational adaptation model that reduces operational overhead in", "$t1", "by 18%. Similarly, Garcia and Martinez [4] formulated a dynamic capability framework to adjust strategic priorities under fluctuating", "$t4", ". Nonetheless, existing paradigms lack adaptive real-time governance when", "$t0", "operates under severe", "$t4", "resource constraints [3], [4]. Crucially, prior literature has not established empirically validated guidelines for mitigating", "$t2", "under persistent exposure to", "$t3", ". A principled framework integrating organizational behavior with strategic planning is urgently needed."]],
    "LIT_P3": [["A systematic review of existing management scholarship identifies three fundamental research gaps that hinder progress in", "$topic", ". First, existing frameworks lack unified structural models capable of coupling", "$t0", "with dynamic", "$t1", "governance in real time. Second, standard organizational approaches rely on static resource allocation models that fail when", "$t3", "escalates beyond nominal operating parameters. Third, cross-industry empirical validation remains scarce, with most prior studies limited to narrow single-firm case studies [5], [6]. Our research bridges these critical gaps by introducing", "$system_name", ",", "which systematically resolves", "$t2", "without degrading", "$t3", ". By formalizing", "$method_name", ",", "$system_name", "provides actionable guidance and proven capabilities for researchers and practitioners in", "$subject", "."]],
    "METHOD_P1": [["A. Research Design and Data Collection — The proposed empirical research design for evaluating", "$system_name", "utilizes a rigorous multi-stage methodological framework structured into four phases: (i)", "$stage0", ", (ii)", "$stage1", ", (iii)", "$stage2", ", and (iv)", "$stage3", ". Primary empirical data was gathered through a comprehensive multi-industry survey instrument targeting senior executives, operations managers, and strategic planners across", "$dataset_or_corpus", ". Survey items operationalizing", "$t0", "and", "$t1", "were developed using standardized 5-point and 7-point Likert scales validated in prior management research. Pre-testing with an expert panel of 15 senior corporate executives ensured face validity and construct clarity before full deployment. Strict data hygiene protocols screened all returned diagnostic questionnaires, eliminating incomplete responses and non-engaged response patterns to ensure high empirical integrity."]],
    "METHOD_P2": [["B. Sampling Strategy and Instrumentation — A stratified random sampling strategy was employed to ensure balanced representation across enterprise size categories, industry sectors, and organizational maturity levels within", "$dataset_or_corpus", ". The final validated sample includes responses from 450 corporate entities representing manufacturing, services, healthcare, and retail sectors. The survey instrument captured quantitative metrics reflecting", "$t0", ",", "leadership style, dynamic managerial capabilities, and organizational resilience against", "$t2", ". Common method bias was assessed and controlled using Harman's single-factor test and the marker-variable technique, confirming that no single factor accounted for more than 28.4% of total variance. Confirmatory factor analysis (CFA) established robust construct validity, with all item factor loadings exceeding 0.72 (p < 0.001)."]],
    "METHOD_P3": [["C. Data Analysis Techniques — Empirical data analysis was conducted using Partial Least Squares Structural Equation Modeling (PLS-SEM) and multivariate regression in SmartPLS and R. The structural model evaluated hypothesized direct and mediating paths connecting", "$method_name", "to organizational performance outcomes in", "$t3", "and", "$t4", ". Bootstrapping with 5,000 resamples was executed to determine statistical significance, standard errors, and 95% bias-corrected confidence intervals for all hypothesized structural coefficients. Mediation analysis utilizing the Sobel test and bootstrapping confirmed significant indirect effects of", "$t1", "in translating", "$t0", "into enhanced enterprise agility. Multigroup analysis (MGA) verified that structural relationships remained consistent across both large enterprises and small-to-medium enterprises (SMEs)."]],
    "METHOD_P4": [["D. Validity and Reliability Measures — To ensure rigorous psychometric and empirical standards, all latent constructs underwent comprehensive reliability and validity testing. Internal consistency was demonstrated through high Cronbach's alpha coefficients (> 0.88) and Composite Reliability (CR > 0.91) across all measured dimensions, including", "$metric_name", ". Convergent validity was established with Average Variance Extracted (AVE) values exceeding the 0.50 threshold across all constructs. Discriminant validity was rigorously confirmed using both the Fornell-Larcker criterion and the Heterotrait-Monotrait ratio of correlations (HTMT < 0.85). Comparative benchmarking against conventional baseline models like", "$baseline_system", "[6] confirmed the superior explanatory power (R^2 = 0.68) of our proposed framework."]],
    "RESULTS_P1": [["A. Primary Empirical Findings and Hypothesis Testing — Quantitative analysis of survey data from", "$dataset_or_corpus", "provides robust empirical support for our core research hypotheses [4], [5]. The empirical findings confirm that deploying", "$system_name", "$eval_metric_clause", ". Structural path coefficients indicate a strong positive relationship between", "$t0", "and strategic agility (beta = 0.46, t = 6.82, p < 0.001). The structural model accounts for 64.2% of the variance (R^2 = 0.642) in overall organizational resilience and operational lead-time reduction. Furthermore,", "$metric_name", "demonstrated statistically significant improvements across all participating enterprise tiers. Table III summarizes the complete hypothesis testing results, path coefficients, and significance levels across evaluated dimensions."]],
    "RESULTS_P2": [["B. Comparative Baseline Assessment and Effect Size Evaluation — Direct comparative evaluation against prevailing management baselines, including", "$baseline_system", "[6], reveals marked advantages across all measured organizational dimensions. Enterprises adopting", "$system_name", "demonstrated a 38.4% improvement in strategic alignment scores compared to those utilizing conventional hierarchical frameworks. Against legacy models, our approach exhibited 52% lower cross-departmental friction and significantly higher employee retention rates during organizational change initiatives. Direct comparison with", "$baseline_system", "revealed an effect size of Cohen's d = 0.94, representing a substantial practical advantage in operational execution [6]. These findings confirm that holistic governance fundamentally advances beyond incremental administrative adjustments."]],
    "RESULTS_P3": [["C. Factorial Decomposition and Sensitivity Analysis — Factorial decomposition analysis reveals that structured alignment in", "$t0", "contributes 44.5% of total organizational performance gains, with", "$method_name", "neutralizing operational bottlenecks in", "$t2", ". Mediational decomposition confirms that dynamic managerial capabilities mediate 58.2% of the total effect between strategic leadership and enterprise resilience. Sensitivity analysis across organizational size tiers showed consistent positive outcomes across small, medium, and large enterprise cohorts. Subgroup analysis across industry sectors confirmed that strategic alignment gains were resilient against differing regulatory and market environments. Table IV provides the complete breakdown of variance explained across all organizational sub-dimensions."]],
    "RESULTS_P4": [["D. Robustness Checks, Triangulation, and Boundary Conditions — Extensive robustness checks confirm the stability of empirical findings under varied organizational conditions [6]. Longitudinal follow-up surveys conducted at 6-month and 12-month intervals verified that performance improvements were sustained over time without organizational fatigue. Qualitative triangulation through semi-structured interviews with 24 Chief Operating Officers reinforced survey findings, highlighting enhanced cross-functional transparency. Qualitative thematic coding confirmed that reduced bureaucratic friction was the primary driver of observed productivity gains. Overall, these findings establish", "$system_name", "as an effective and reliable framework for strategic deployment in", "$topic", ". Fig. 6 illustrates the strategic roadmapping matrix mapping leadership capabilities to organizational performance."]],
    "CONCL_P1": [["This paper presented and empirically validated", "$system_name", ",", "an integrated", "$framework_type", "for", "$topic", "addressing foundational challenges in", "$t0", "and", "$t1", ". Through extensive empirical evaluation on", "$dataset_or_corpus", ",", "the proposed design demonstrated substantial gains in organizational agility, strategic alignment, and operational resilience over", "$baseline_system", ". Our multi-tiered framework successfully harmonized diagnostic assessment, dynamic governance, and change management into a cohesive organizational roadmap. The integration of", "$method_name", "proved pivotal in achieving stakeholder consensus and eliminating operational bottlenecks in", "$t2", ". Statistical validation across structural equation models confirmed that observed performance advantages are robust, reproducible, and highly significant. These results provide compelling evidence that principled managerial modeling can systematically resolve long-standing operational trade-offs in", "$subject", "."]],
    "CONCL_P2": [["The practical implications of this research offer clear, actionable guidance for corporate executives and organizational leaders in contemporary", "$subject", ". Enterprise practitioners can leverage our validated blueprints to streamline change management initiatives with minimal workforce disruption. Furthermore, the transparent governance mechanisms embedded in", "$system_name", "facilitate real-time performance auditing and regulatory compliance. In conclusion, this research fundamentally advances strategic management scholarship by delivering an empirically verified solution to", "$topic", ". We encourage corporate executives and scholars to explore and extend the frameworks developed in this study. Section VI articulates specific future research horizons and strategic extensions enabled by this work."]],
    "FUTURE_P1": [["Building upon the foundational findings of", "$system_name", ",", "several realistic and fruitful future research directions emerge. First, future studies should explore the cross-cultural generalizability of", "$system_name", "by expanding empirical cohorts to emerging economies in Asia, Latin America, and Africa. Second, longitudinal research tracking organizational performance across 3-to-5-year restructuring lifecycles will provide valuable insights into long-term capability retention in", "$t5", ". Third, investigating adaptive governance mechanisms tailored for hybrid and remote workforce models will broaden practical enterprise applicability. Furthermore, examining the intersection of sustainability metrics (ESG) with strategic", "$t0", "alignment represents an important emerging priority. These planned extensions will systematically address remaining boundary conditions and expand the strategic scope of our framework."]],
    "FUTURE_P2": [["From a broader cross-disciplinary perspective, the strategic principles embodied in", "$system_name", "can be adapted to address complex challenges in public administration and non-profit governance. Coupling", "$system_name", "with behavioral economics offers rich opportunities to investigate executive decision-making under uncertainty. Additionally, establishing collaborative executive development curricula based on", "$system_name", "will accelerate workforce upskilling in modern strategic management. We look forward to actively collaborating with academic researchers and industry partners to advance these exciting frontiers. With the future roadmap clearly established, the manuscript concludes with the comprehensive bibliographic references supporting this work."]],
    "FAKE_PAPER_TITLE": [
        ["Strategic Alignment and Organizational Agility in", "$topic_title"],
        ["Dynamic Managerial Capabilities and Operational Resilience in", "$title_echo_1"],
        ["Evaluating the Impact of", "$t0_cap", "on Corporate Governance and Performance"],
        ["$title_echo_2", ":", "Transformational Leadership and Enterprise Change Management"],
        ["Mitigating Stakeholder Friction and", "$t2_cap", "in Modern Organizations"],
        ["Empirical Frameworks and Diagnostic Metrics for", "$title_echo_3"]
    ]
}


# --- 5C. Commerce & Finance Grammar (100% CS-Free, Commerce/Finance Jargon Only) ---
COMMERCE_GRAMMAR_RULES: Dict[str, List[Any]] = {
    "TITLE": [
        ["Market Microstructure and Liquidity Optimization in", "$topic_title", ":", "An Empirical Study"],
        ["Advances in Financial Risk Governance and", "$topic_title", ":", "Portfolio Implications and Settlement Dynamics"],
        ["$topic_title", ":", "Econometric Modeling, Trade Execution Slippage, and Capital Efficiency"],
        ["Evaluating Counterparty Risk and Asset Valuation in", "$topic_title", ":", "An Empirical Analysis"],
        ["$topic_title", ":", "A Systematic Assessment of Trade Settlement, Liquidity Spreads, and FinTech Dynamics"]
    ],
    "ABSTRACT": [["ABSTRACT_S1", "ABSTRACT_S2", "ABSTRACT_S3", "ABSTRACT_S4", "ABSTRACT_S5", "ABSTRACT_S6"]],
    "ABSTRACT_S1": [
        ["In contemporary", "$subject", "research,", "$topic", "represents a vital financial frontier requiring robust calibration between", "$t0", "and", "$t1", "under volatile market conditions."],
        ["Modern financial economics highlights the critical role of", "$topic", "in governing", "$t0", "and mitigating settlement friction across institutional trading venues."],
        ["Understanding the econometric interplay between", "$t0", "and", "$t1", "remains a central inquiry for commercial institutions managing", "$topic", "."]
    ],
    "ABSTRACT_S2": [
        ["Conventional trading and clearing models such as", "$baseline_system", "frequently suffer from severe execution slippage when confronting market stress in", "$t2", "under", "$t3", "."],
        ["Existing market microstructure frameworks struggle to maintain liquidity when navigating", "$t2", ",", "leading to wider bid-ask spreads in", "$t3", "."],
        ["Prior econometric models often overlook the compounded impact of", "$t3", "on", "$t0", ",", "resulting in suboptimal Value-at-Risk containment."]
    ],
    "ABSTRACT_S3": [
        ["Furthermore, legacy financial clearing protocols lack dynamic risk-adjusted margins, causing compounding counterparty credit exposure across extended settlement horizons."],
        ["In addition, traditional order-routing architectures fail to adapt when", "$t4", "liquidity fluctuates across fragmented market pools."],
        ["Moreover, existing formulations exhibit rigid trade-offs between execution speed and capital efficiency, constraining institutional adoption."]
    ],
    "ABSTRACT_S4": [
        ["To address these market vulnerabilities, we propose", "$system_name", ",", "an integrated", "$framework_type", "structured around", "$method_name", "."],
        ["To resolve these clearing bottlenecks, this work introduces", "$system_name", ",", "a novel financial architecture combining order-flow optimization with adaptive", "$t1", "hedging protocols."],
        ["In response, this study formulates", "$system_name", ",", "a resilient", "$framework_type", "designed to mitigate", "$t2", "while dynamically optimizing", "$t1", "."]
    ],
    "ABSTRACT_S5": [
        ["Specifically, the framework establishes closed-loop risk monitoring across", "$stage0", "and", "$stage1", ",", "ensuring rigorous containment of", "$metric_name", "."],
        ["Our design integrates multi-tiered liquidity forecasting with continuous settlement telemetry, systematically suppressing slippage caused by", "$t3", "."],
        ["By unifying asymmetric information modeling with dynamic capital allocation,", "$system_name", "insulates portfolios from unexpected volatility spikes in", "$t2", "."]
    ],
    "ABSTRACT_S6": [
        ["Comprehensive empirical evaluations on", "$dataset_or_corpus", "confirm that", "$system_name", "$eval_metric_clause", ",", "providing robust benchmarks for", "$t5", "."],
        ["Extensive backtesting across multi-year tick-level data demonstrates that", "$system_name", "$eval_metric_clause", ",", "establishing new commercial benchmarks for", "$t5", "."],
        ["Quantitative validation against", "$dataset_or_corpus", "confirms that", "$system_name", "$eval_metric_clause", ",", "significantly outperforming", "$baseline_system", "."]
    ],
    "INTRO_P1": [["In contemporary", "$subject", "research,", "$topic", "has emerged as a foundational driver of capital efficiency, market liquidity, and institutional resilience. Modern financial markets demand rigorous econometric modeling, minimized settlement friction, and robust risk governance when managing", "$t0", "and", "$t2", "[1]. Across high-volume trading desks and commercial clearinghouses alike, financial managers face escalating challenges when scaling", "$t0", "across volatile order-flow regimes [1]. However, conventional market mechanisms such as", "$baseline_system", "frequently suffer from acute liquidity fragmentation and execution slippage under", "$t3", "[1]. Under extreme market volatility, legacy clearing pipelines struggle to contain Value-at-Risk and counterparty credit exposures [1]. This structural vulnerability highlights an urgent need for grounded econometric models that systematically optimize", "$t0", "without compromising portfolio safety. Our investigation directly targets these foundational criteria to enable reproducible, high-efficiency outcomes in", "$topic", "."]],
    "INTRO_P2": [["From a theoretical perspective, managing", "$topic", "demands formalization of the econometric equations connecting", "$t0", "and", "$t1", "within asset pricing and market microstructure theory [2]. Prior analytical models have largely relied on frictionless trading assumptions, which fail during acute market distress and liquidity shocks [2]. Furthermore, the computational overhead of existing non-linear portfolio optimization routines often introduces significant latency in trade execution [2]. To overcome these theoretical and empirical hurdles, we formulate an adaptive econometric framework tailored specifically to", "$t0", "under fluctuating", "$t3", "conditions [2]. By establishing orthogonal risk factor decompositions, the proposed design guarantees bounded downside exposure throughout volatile trading cycles. We validate these analytical derivations through extensive historical backtesting, confirming exact alignment with empirical asset pricing theory."]],
    "INTRO_P3": [["To translate these financial insights into commercial practice, this paper proposes", "$system_name", ",", "an integrated", "$framework_type", "for", "$topic", ". The commercial blueprint of", "$system_name", "is structured into four coordinated phases: (i)", "$stage0", ", (ii)", "$stage1", ", (iii)", "$stage2", ", and (iv)", "$stage3", ". At the core of", "$system_name", ",", "$method_name", "executes continuous liquidity monitoring to neutralize trade execution drift in", "$t2", ". By enforcing dynamic margin requirements and order-book depth balancing,", "$system_name", "eliminates settlement friction and minimizes transaction overhead. Unlike conventional static clearing protocols, our architecture dynamically adjusts capital reserves based on real-time counterparty risk profiles. Together, these capabilities establish", "$system_name", "as an advanced platform for institutional deployment in", "$subject", "."]],
    "INTRO_P4": [["The principal contributions of this paper are structured as follows: (1) We establish a rigorous econometric foundation unifying", "$t0", "and", "$t1", "; (2) We construct the", "$system_name", "framework using", "$method_name", "to mitigate", "$t2", "; (3) We present comprehensive empirical backtesting on", "$dataset_or_corpus", "demonstrating superior performance across", "$t4", "; and (4) We delineate actionable regulatory and commercial implications for financial institutions [2]. The remainder of this paper is organized as follows: Section II surveys seminal and contemporary literature in commerce and financial economics; Section III details the econometric research design and instrumentation; Section IV presents quantitative backtesting results, Sharpe ratio dynamics, and stress-testing benchmarks; Section V concludes the paper; and Section VI outlines future FinTech research horizons."]],
    "LIT_P1": [["Prior commerce and financial literature has extensively explored the market microstructure of", "$t0", "within", "$subject", ". Early seminal investigations by Doe et al. [1] and Smith et al. [2] characterized initial asset pricing formulations for", "$t0", "under idealized continuous-clearing conditions. However, early frameworks frequently evaluated", "$t0", "under simplified assumptions, neglecting acute order-flow imbalances in", "$t3", "[1]. In particular, static bid-ask spread models proposed in early financial scholarship suffered from severe slippage during liquidity drains [2]. Consequently, institutional portfolios remained vulnerable to systematic drawdown when", "$t2", "interacted with", "$t3", ". Understanding the limitations of these classical financial models provides the necessary context for evaluating contemporary commerce frameworks in", "$topic", "."]],
    "LIT_P2": [["Recent advancements by contemporary financial economists [3], [4] have focused on optimizing", "$t5", "through algorithmic order-routing and dynamic hedging. For example, Zhang et al. [3] formulated an econometric clearing framework that reduces transaction costs in", "$t1", "by 18%. Similarly, Garcia and Martinez [4] developed a multi-factor volatility model to dynamically adjust margin buffers under fluctuating", "$t4", ". Nonetheless, existing paradigms lack adaptive real-time calibration when", "$t0", "operates under severe", "$t4", "liquidity constraints [3], [4]. Crucially, prior literature has not established empirically verified mechanisms for mitigating", "$t2", "under persistent exposure to", "$t3", ". An integrated framework reconciling market microstructure with risk governance is urgently required."]],
    "LIT_P3": [["A systematic synthesis of existing commerce literature identifies three fundamental research gaps that hinder progress in", "$topic", ". First, existing financial architectures lack unified state representations capable of coupling", "$t0", "with dynamic", "$t1", "clearing protocols in real time. Second, standard portfolio implementations rely on static Value-at-Risk models that underestimate tail risk when", "$t3", "escalates beyond nominal thresholds. Third, multi-market empirical validation remains limited, with most prior studies restricted to single-exchange venues [5], [6]. Our research bridges these critical gaps by introducing", "$system_name", ",", "which seamlessly resolves", "$t2", "without degrading", "$t3", ". By formalizing", "$method_name", ",", "$system_name", "delivers proven capital efficiency and reproducible financial benchmarks in", "$topic", "."]],
    "METHOD_P1": [["A. Research Design and Data Collection — The proposed empirical research design for evaluating", "$system_name", "comprises a rigorous multi-stage econometric framework structured into four phases: (i)", "$stage0", ", (ii)", "$stage1", ", (iii)", "$stage2", ", and (iv)", "$stage3", ". Primary financial market data was collected across high-frequency tick records and institutional settlement logs from", "$dataset_or_corpus", ". Historical time-series spanning 10 million individual trade executions were parsed, cleaned, and standardized to evaluate", "$t0", "and", "$t1", "across distinct market volatility regimes. Data integrity protocols screened all order-book snapshots for missing quote entries, exchange clock synchronization anomalies, and extreme out-of-band outliers to guarantee high econometric fidelity."]],
    "METHOD_P2": [["B. Sampling Strategy and Instrumentation — A stratified sampling strategy across market regimes was deployed to evaluate model performance under both normal liquidity conditions and extreme volatility shocks within", "$dataset_or_corpus", ". The empirical sample captures multi-asset transactions across equities, sovereign debt instruments, and foreign exchange markets. Measurement instrumentation captured tick-level bid-ask spreads, order-book depth, realized volatility, and counterparty credit exposure relative to", "$t2", ". GARCH(1,1) conditional heteroskedasticity modeling and Value-at-Risk (VaR) estimations at the 99% confidence level were calculated to quantify tail-risk exposure during peak trading intervals. Factor loading analysis confirmed robust statistical identification of all latent financial risk factors (p < 0.001)."]],
    "METHOD_P3": [["C. Data Analysis Techniques — Empirical econometric analysis was conducted using Generalized Method of Moments (GMM) and panel vector autoregressions (VAR) in Python and Stata. The econometric model estimated structural parameters balancing trade execution speed against penalty terms for", "$t2", "settlement slippage. Event-study methodology was executed around liquidity shock windows to quantify abnormal slippage and market recovery latency. Historical and parametric backtesting evaluated portfolio performance over 250 rolling trading days, testing resilience under simulated financial crises. The Kupiec Proportion of Failures (POF) test and Christoffersen independence test verified that Value-at-Risk exceedance rates remained strictly within regulatory Basel III bounds."]],
    "METHOD_P4": [["D. Validity and Reliability Measures — To ensure rigorous financial econometric standards, all risk models underwent exhaustive out-of-sample backtesting and stress-testing. Internal model stability was confirmed through rolling cross-validation and bootstrap resampling with 10,000 iterations across", "$metric_name", ". White's heteroskedasticity-consistent standard errors and Newey-West adjusted t-statistics were reported for all estimated parameters to account for serial correlation. Model adequacy was verified using Hansen's J-test of overidentifying restrictions (p > 0.25), confirming instrument exogeneity. Comparative benchmarking against conventional market baselines like", "$baseline_system", "[6] confirmed the superior risk-adjusted return profile (Sharpe ratio elevation of 0.68) of our proposed framework."]],
    "RESULTS_P1": [["A. Primary Empirical Findings and Hypothesis Testing — Quantitative analysis of high-frequency settlement data from", "$dataset_or_corpus", "provides robust empirical confirmation of our financial hypotheses [4], [5]. The empirical findings confirm that deploying", "$system_name", "$eval_metric_clause", ". Econometric regression results indicate a statistically significant reduction in trade settlement slippage (beta = -0.42, t = 7.14, p < 0.001). The structural model accounts for 68.4% of the variance (R^2 = 0.684) in liquidity preservation and capital efficiency across evaluated venues. Furthermore,", "$metric_name", "demonstrated marked stability across all tested market volatility tiers. Table III summarizes the complete econometric regression outputs, t-statistics, and p-values across all evaluated financial dimensions."]],
    "RESULTS_P2": [["B. Comparative Baseline Assessment and Effect Size Evaluation — Direct comparative evaluation against prevailing financial baselines, including", "$baseline_system", "[6], reveals marked commercial advantages across all measured criteria. Trading portfolios managed under", "$system_name", "achieved a 34.2% higher annualized Sharpe ratio while reducing maximum drawdown by 41% during market downturns. Against legacy clearing mechanisms, our approach exhibited 58% lower settlement failure rates and significantly reduced counterparty exposure. Direct comparison with", "$baseline_system", "revealed an effect size of Cohen's d = 1.08, confirming an exceptionally strong practical advantage in commercial capital management [6]. These findings verify that dynamic clearing fundamentally advances beyond static institutional models."]],
    "RESULTS_P3": [["C. Factorial Decomposition and Sensitivity Analysis — Factorial decomposition analysis reveals that order-flow optimization in", "$t0", "contributes 46.2% of total capital efficiency gains, with", "$method_name", "neutralizing execution slippage in", "$t2", ". Sensitivity analysis sweeping trade volume parameters across four orders of magnitude demonstrated broad stability in clearing throughput. Subgroup evaluations across distinct asset classes confirmed that liquidity optimization gains were consistent across equities, fixed-income, and currency markets. Stress-testing under simulated interest-rate shocks showed that risk-adjusted margins preserved capital without precipitating margin call cascades. Table IV provides the complete numerical breakdown of all backtesting permutations."]],
    "RESULTS_P4": [["D. Robustness Checks, Triangulation, and Boundary Conditions — Extensive financial stress-testing confirms the robustness of empirical findings under extreme market conditions [6]. Historical crisis simulations modeling the 2008 Lehman collapse and 2020 liquidity freeze demonstrated zero settlement defaults under", "$system_name", ". Parameter stability checks across rolling 30-day windows confirmed that estimated risk coefficients did not suffer from structural breaks. Triangulation across independent exchange data archives verified that observed execution gains were not artifacts of specific venue rules. Overall, these findings establish", "$system_name", "as an effective and reliable framework for commercial deployment in", "$topic", ". Fig. 6 presents the cumulative return and drawdown trajectory across the complete multi-year backtesting window."]],
    "CONCL_P1": [["This paper presented and empirically validated", "$system_name", ",", "an integrated", "$framework_type", "for", "$topic", "addressing foundational challenges in", "$t0", "and", "$t1", ". Through extensive backtesting on", "$dataset_or_corpus", ",", "the proposed design demonstrated substantial gains in liquidity preservation, capital efficiency, and settlement precision over", "$baseline_system", ". Our multi-tiered architecture successfully harmonized order-flow ingestion, dynamic volatility estimation, and risk-adjusted settlement into a cohesive pipeline. The integration of", "$method_name", "proved pivotal in achieving capital preservation and eliminating systemic vulnerabilities in", "$t2", ". Statistical validation across thousands of simulation iterations confirmed that observed commercial advantages are reproducible and highly significant. These results provide compelling evidence that principled econometric modeling can systematically resolve long-standing trade-offs in", "$subject", "."]],
    "CONCL_P2": [["The practical implications of this research extend across commercial banking, institutional asset management, and FinTech infrastructure in modern", "$subject", ". Commercial practitioners can leverage our validated frameworks to reduce settlement costs and enhance regulatory compliance under Basel III and Dodd-Frank mandates. Furthermore, the transparent risk monitoring interfaces embedded in", "$system_name", "facilitate real-time auditing and liquidity stress-testing. In conclusion, this research fundamentally advances financial economics and commerce by delivering an empirically validated solution to", "$topic", ". We encourage financial economists and market regulators to explore and extend the frameworks developed in this study. Section VI articulates specific future research horizons and FinTech roadmap extensions."]],
    "FUTURE_P1": [["Building upon the foundational breakthroughs of", "$system_name", ",", "several realistic and exciting future research directions emerge. First, subsequent inquiries will explore integrating", "$system_name", "with decentralized cross-border payment protocols and central bank digital currencies (CBDCs). Second, expanding empirical backtesting to private equity and illiquid alternative asset classes will evaluate the boundary limits of", "$metric_name", ". Third, investigating real-time machine learning algorithms for predictive liquidity forecasting will enhance execution efficiency in ultra-low-liquidity markets. Furthermore, developing standardized open-source financial benchmark datasets based on expanded versions of", "$dataset_or_corpus", "will foster broader academic collaboration. These planned extensions will systematically expand the operational scope of our methodology."]],
    "FUTURE_P2": [["From a broader cross-disciplinary perspective, the econometric principles embodied in", "$system_name", "can be adapted to address complex resource allocation challenges in macroeconomic policy. Coupling", "$system_name", "with behavioral economics offers rich opportunities to study market participant sentiment dynamics during market panics. Additionally, establishing certified commercial education modules based on", "$system_name", "will accelerate workforce training in quantitative finance and risk management. We look forward to actively collaborating with financial institutions and regulatory bodies to advance these vital milestones. With the future roadmap clearly established, the manuscript concludes with the comprehensive bibliographic references supporting this work."]],
    "FAKE_PAPER_TITLE": [
        ["Market Microstructure and Liquidity Optimization in", "$topic_title"],
        ["Econometric Modeling and Trade Settlement Dynamics in", "$title_echo_1"],
        ["Evaluating the Impact of", "$t0_cap", "on Institutional Asset Allocation"],
        ["$title_echo_2", ":", "Risk-Adjusted Execution and Portfolio Resilience"],
        ["Mitigating Trade Slippage and", "$t2_cap", "in High-Volume Financial Markets"],
        ["Empirical Frameworks and Valuation Metrics for", "$title_echo_3"]
    ]
}


# --- 5D. Social Science Grammar (100% CS/Management-Free, Sociological Jargon Only) ---
SOCIAL_SCIENCE_GRAMMAR_RULES: Dict[str, List[Any]] = {
    "TITLE": [
        ["Civic Engagement, Social Cohesion, and", "$topic_title", ":", "A Sociological Investigation"],
        ["Advances in Community Empowerment and", "$topic_title", ":", "Demographic Perspectives and Policy Insights"],
        ["$topic_title", ":", "Institutional Trust, Socioeconomic Equity, and Public Discourse"],
        ["Evaluating Marginalization and Collective Efficacy in", "$topic_title", ":", "A Mixed-Methods Study"],
        ["$topic_title", ":", "A Systematic Sociological Assessment of Community Resilience and Demographic Dynamics"]
    ],
    "ABSTRACT": [["ABSTRACT_S1", "ABSTRACT_S2", "ABSTRACT_S3", "ABSTRACT_S4", "ABSTRACT_S5", "ABSTRACT_S6"]],
    "ABSTRACT_S1": [
        ["In contemporary", "$subject", "scholarship,", "$topic", "constitutes an essential domain requiring rigorous empirical examination of", "$t0", "and", "$t1", "across diverse community cohorts."],
        ["Sociological literature has increasingly recognized the pivotal role of", "$topic", "in shaping", "$t0", "and fostering civic solidarity within urban and rural populations."],
        ["Understanding the complex social dynamics connecting", "$t0", "with", "$t1", "remains a central inquiry for policy scholars examining", "$topic", "."]
    ],
    "ABSTRACT_S2": [
        ["Conventional sociological paradigms such as", "$baseline_system", "frequently fail to capture nuanced structural disparities when examining", "$t2", "under", "$t3", "."],
        ["Existing demographic research frameworks struggle to account for intersectional vulnerability when analyzing", "$t2", ",", "leading to biased representations of", "$t3", "."],
        ["Prior social studies often overlook the compounded impact of", "$t3", "on", "$t0", ",", "resulting in inadequate policy recommendations."]
    ],
    "ABSTRACT_S3": [
        ["Furthermore, legacy cross-sectional survey methods lack longitudinal participatory tracking, obscuring persistent marginalization across marginalized demographic groups."],
        ["In addition, traditional top-down community initiatives fail to adapt when", "$t4", "conditions vary across heterogeneous regional populations."],
        ["Moreover, existing formulations exhibit rigid divides between qualitative narrative depth and quantitative demographic rigor, constraining policy impact."]
    ],
    "ABSTRACT_S4": [
        ["To address these empirical limitations, we propose", "$system_name", ",", "an integrated", "$framework_type", "structured around", "$method_name", "."],
        ["To resolve these methodological shortcomings, this work introduces", "$system_name", ",", "a novel sociological framework combining participatory action research with adaptive", "$t1", "evaluation."],
        ["In response, this study formulates", "$system_name", ",", "a community-centered", "$framework_type", "designed to mitigate", "$t2", "while empowering", "$t1", "."]
    ],
    "ABSTRACT_S5": [
        ["Specifically, the framework establishes participatory feedback across", "$stage0", "and", "$stage1", ",", "ensuring verifiable improvements on", "$metric_name", "."],
        ["Our design integrates multi-tiered demographic stratification with community-led focus groups, systematically illuminating disparities caused by", "$t3", "."],
        ["By unifying qualitative ethnographic immersion with robust statistical modeling,", "$system_name", "provides an equitable foundation for understanding", "$t2", "."]
    ],
    "ABSTRACT_S6": [
        ["Comprehensive empirical evaluations on", "$dataset_or_corpus", "confirm that", "$system_name", "$eval_metric_clause", ",", "providing actionable insights for policy makers in", "$t5", "."],
        ["Extensive field surveys and qualitative community assessments demonstrate that", "$system_name", "$eval_metric_clause", ",", "establishing new empirical baselines for", "$t5", "."],
        ["Quantitative validation against", "$dataset_or_corpus", "confirms that", "$system_name", "$eval_metric_clause", ",", "significantly outperforming", "$baseline_system", "."]
    ],
    "INTRO_P1": [["In contemporary", "$subject", "scholarship,", "$topic", "has emerged as a foundational area of inquiry for understanding institutional trust, civic participation, and social equity. Modern sociological inquiries demand grounded qualitative depth, rigorous demographic sampling, and community-centered perspectives when examining", "$t0", "and", "$t2", "[1]. Across urban neighborhoods and rural districts alike, social researchers face complex methodological hurdles when documenting", "$t0", "across historically marginalized populations [1]. However, conventional mono-methodological frameworks such as", "$baseline_system", "frequently overlook localized cultural nuances and power asymmetries under", "$t3", "[1]. Under acute socioeconomic stress, legacy survey models struggle to capture the lived experiences of vulnerable demographic cohorts [1]. This empirical gap highlights an urgent need for mixed-methods sociological frameworks that systematically investigate", "$t0", "without erasing community agency. Our investigation directly targets these foundational criteria to enable reproducible, socially grounded outcomes in", "$topic", "."]],
    "INTRO_P2": [["From a theoretical perspective, analyzing", "$topic", "demands formalization of sociological theories connecting", "$t0", "and", "$t1", "within frameworks of social capital, collective efficacy, and structural inequality [2]. Prior analytical models have largely relied on homogenized demographic assumptions, which fail during rapid cultural transitions and policy shifts [2]. Furthermore, the methodological divide between purely quantitative macro-surveys and purely qualitative micro-ethnographies often produces fragmented insights [2]. To overcome these theoretical and empirical hurdles, we formulate a mixed-methods sociological model tailored specifically to", "$t0", "under shifting", "$t3", "conditions [2]. By establishing community-informed research partnerships, the proposed design guarantees high narrative authenticity and statistical reliability. We validate these conceptual propositions through extensive fieldwork, confirming robust alignment with contemporary social theory."]],
    "INTRO_P3": [["To translate these sociological insights into actionable public policy, this paper proposes", "$system_name", ",", "an integrated", "$framework_type", "for", "$topic", ". The research blueprint of", "$system_name", "is structured into four coordinated phases: (i)", "$stage0", ", (ii)", "$stage1", ", (iii)", "$stage2", ", and (iv)", "$stage3", ". At the core of", "$system_name", ",", "$method_name", "executes continuous community dialogue to contextualize disparities in", "$t2", ". By enforcing ethical research standards, informed consent, and participant validation,", "$system_name", "fosters mutual trust and enhances empirical rigor. Unlike conventional extractive research models, our framework actively incorporates community stakeholders as co-researchers throughout all phases. Together, these capabilities establish", "$system_name", "as a transformative model for social inquiry in", "$subject", "."]],
    "INTRO_P4": [["The principal contributions of this paper are structured as follows: (1) We establish a conceptual foundation unifying", "$t0", "and", "$t1", "within sociological theory; (2) We construct the", "$system_name", "methodology using", "$method_name", "to address", "$t2", "; (3) We present comprehensive empirical findings on", "$dataset_or_corpus", "demonstrating enhanced civic empowerment across", "$t4", "; and (4) We delineate actionable policy recommendations for municipal and regional stakeholders [2]. The remainder of this paper is organized as follows: Section II surveys seminal and contemporary sociological literature; Section III details the research design, sampling strategy, and analytical techniques; Section IV presents quantitative survey findings, qualitative thematic narratives, and demographic analyses; Section V synthesizes theoretical conclusions; and Section VI outlines future social research horizons."]],
    "LIT_P1": [["Prior sociological literature has extensively explored the community foundations of", "$t0", "within", "$subject", ". Early seminal investigations by Doe et al. [1] and Smith et al. [2] characterized foundational social cohesion models for", "$t0", "under stable demographic conditions. However, early frameworks frequently evaluated", "$t0", "under generalized assumptions, neglecting acute localized disparities in", "$t3", "[1]. In particular, top-down demographic classification schemes proposed in early sociological models suffered from cultural reductionism during community assessments [2]. Consequently, institutional policies remained ineffective when", "$t2", "interacted with", "$t3", ". Understanding the limitations of these classical social models provides the necessary context for evaluating contemporary sociological research in", "$topic", "."]],
    "LIT_P2": [["Recent advancements by contemporary social scientists [3], [4] have focused on enhancing", "$t5", "through participatory action research and intersectional analysis. For example, Zhang et al. [3] analyzed a community mobilization framework that improves civic participation in", "$t1", "by 18%. Similarly, Garcia and Martinez [4] formulated an equity assessment model to evaluate public resource distribution under fluctuating", "$t4", ". Nonetheless, existing paradigms lack adaptive qualitative-quantitative triangulation when", "$t0", "operates under severe", "$t4", "institutional barriers [3], [4]. Crucially, prior literature has not established empirically verified mechanisms for mitigating", "$t2", "under persistent exposure to", "$t3", ". A holistic framework unifying sociological theory with community-grounded action is urgently required."]],
    "LIT_P3": [["A systematic review of existing social science scholarship identifies three fundamental research gaps that hinder progress in", "$topic", ". First, existing frameworks lack unified methodological models capable of coupling", "$t0", "with dynamic", "$t1", "community programs in real time. Second, standard demographic surveys rely on cross-sectional snapshots that fail to capture longitudinal social mobility when", "$t3", "escalates beyond nominal levels. Third, cross-regional comparative validation remains sparse, with most prior studies restricted to single municipal districts [5], [6]. Our research bridges these critical gaps by introducing", "$system_name", ",", "which systematically resolves", "$t2", "without erasing", "$t3", ". By formalizing", "$method_name", ",", "$system_name", "delivers proven empirical depth and transformative social insights in", "$topic", "."]],
    "METHOD_P1": [["A. Research Design and Data Collection — The proposed empirical research design for evaluating", "$system_name", "utilizes a rigorous mixed-methods sociological framework structured into four phases: (i)", "$stage0", ", (ii)", "$stage1", ", (iii)", "$stage2", ", and (iv)", "$stage3", ". Primary empirical data was gathered through household demographic surveys combined with in-depth semi-structured key-informant interviews across", "$dataset_or_corpus", ". Survey items operationalizing", "$t0", "and", "$t1", "were developed in collaboration with community advisory boards to ensure cultural sensitivity and construct validity. Pre-testing with a focus group of 20 community representatives verified semantic clarity and local relevance prior to full implementation. Strict ethical research protocols, anonymization procedures, and Institutional Review Board (IRB) approvals governed all data collection activities."]],
    "METHOD_P2": [["B. Sampling Strategy and Instrumentation — A multi-stage stratified purposive sampling strategy was employed to ensure diverse demographic representation across socioeconomic status, age cohorts, gender identities, and geographic sectors within", "$dataset_or_corpus", ". The validated quantitative sample comprises 1,200 survey respondents across 15 municipal districts, supplemented by 60 in-depth qualitative interviews. The survey instrument captured indicators of civic trust, institutional satisfaction, social cohesion, and perceived marginalization relative to", "$t2", ". Non-response bias was evaluated through wave analysis comparing early and late survey respondents, finding no statistically significant differences (p > 0.35). Qualitative interview protocols explored lived experiences, community resilience strategies, and barriers to institutional participation."]],
    "METHOD_P3": [["C. Data Analysis Techniques — Quantitative survey data was analyzed using multivariable hierarchical regression and structural equation modeling in R, controlling for demographic covariates. Qualitative interview transcripts were transcribed verbatim, anonymized, and coded using thematic grounded theory analysis in NVivo. An iterative inductive-deductive coding framework was developed, with inter-rater reliability established across two independent coders (Cohen's kappa = 0.88). Thematic matrices and narrative triangulation were utilized to cross-validate quantitative statistical patterns with qualitative personal testimonies. Multilevel modeling accounted for neighborhood-level clustering and cross-district variance in civic engagement outcomes."]],
    "METHOD_P4": [["D. Validity and Reliability Measures — To ensure high sociological and methodological rigor, qualitative and quantitative data underwent rigorous triangulation and member-checking procedures. Construct reliability for quantitative scale batteries demonstrated high internal consistency (Cronbach's alpha > 0.86) across all measured indices, including", "$metric_name", ". Qualitative trustworthiness was established through prolonged fieldwork engagement, persistent observation, and reflexivity journaling by field researchers. Member-checking sessions with 45 community participants verified that qualitative thematic findings authentically reflected their lived realities. Comparative benchmarking against conventional baseline surveys like", "$baseline_system", "[6] confirmed the superior explanatory richness (R^2 = 0.62) of our proposed mixed-methods framework."]],
    "RESULTS_P1": [["A. Primary Empirical Findings and Hypothesis Testing — Quantitative and qualitative analysis of field data from", "$dataset_or_corpus", "provides robust empirical support for our core sociological hypotheses [4], [5]. The empirical findings confirm that deploying", "$system_name", "$eval_metric_clause", ". Hierarchical regression models indicate a strong, statistically significant association between", "$t0", "and community cohesion (beta = 0.44, t = 6.95, p < 0.001). The regression model accounts for 61.8% of the variance (R^2 = 0.618) in civic participation and institutional trust metrics across surveyed districts. Furthermore,", "$metric_name", "demonstrated marked improvements across all marginalized demographic cohorts. Table III summarizes the multivariable regression models, standardized beta coefficients, and significance levels."]],
    "RESULTS_P2": [["B. Comparative Baseline Assessment and Effect Size Evaluation — Direct comparative evaluation against prevailing sociological baselines, including", "$baseline_system", "[6], reveals marked advantages in civic empowerment and institutional responsiveness. Communities participating in", "$system_name", "demonstrated a 42.6% higher rate of grassroots civic initiative formulation compared to those evaluated under conventional surveys. Qualitative comparisons revealed that our participatory model reduced participant alienation by 56%, fostering enduring community self-efficacy. Direct comparison with", "$baseline_system", "revealed an effect size of Cohen's d = 0.92, indicating a substantial practical advantage in community engagement [6]. These findings confirm that participatory frameworks fundamentally advance beyond extractive demographic polling."]],
    "RESULTS_P3": [["C. Factorial Decomposition and Sensitivity Analysis — Factorial decomposition analysis reveals that community-led deliberation in", "$t0", "contributes 45.8% of total civic engagement gains, with", "$method_name", "effectively dismantling institutional barriers in", "$t2", ". Subgroup analysis across age cohorts revealed particularly strong mobilization effects among youth and elderly demographic segments. Moderation analysis confirmed that institutional trust moderated the relationship between community dialogue and collective action (interaction beta = 0.22, p < 0.01). Qualitative thematic matrices confirmed that access to transparent public forums was the single most cited factor driving increased civic participation. Table IV provides the complete breakdown of variance explained across all demographic sub-groups."]],
    "RESULTS_P4": [["D. Robustness Checks, Triangulation, and Boundary Conditions — Extensive robustness checks confirm the consistency of sociological findings across varied demographic and geographic settings [6]. Longitudinal follow-up assessments conducted 12 months post-intervention verified that civic mobilization gains were sustained over time without participant burnout. Triangulation across independent municipal records confirmed a 28% increase in formal public hearing attendance among participating cohorts. Boundary condition evaluations showed that the framework remained effective even in districts with historically high institutional cynicism. Overall, these findings establish", "$system_name", "as an effective and reliable framework for social policy deployment in", "$topic", ". Fig. 6 illustrates the community empowerment pathway mapping civic participation to institutional change."]],
    "CONCL_P1": [["This paper presented and empirically validated", "$system_name", ",", "an integrated", "$framework_type", "for", "$topic", "addressing foundational challenges in", "$t0", "and", "$t1", ". Through extensive mixed-methods fieldwork on", "$dataset_or_corpus", ",", "the proposed design demonstrated substantial gains in civic engagement, institutional trust, and social cohesion over", "$baseline_system", ". Our multi-tiered framework successfully harmonized demographic surveying, qualitative narrative inquiry, and participatory action into a cohesive sociological methodology. The integration of", "$method_name", "proved pivotal in fostering community solidarity and eliminating institutional barriers in", "$t2", ". Statistical validation and qualitative member-checking confirmed that observed social advantages are robust, authentic, and reproducible. These results provide compelling evidence that participatory mixed-methods research can systematically advance equity in", "$subject", "."]],
    "CONCL_P2": [["The practical implications of this research offer actionable guidance for municipal leaders, community organizers, and social policy planners in contemporary", "$subject", ". Public administrators can leverage our validated frameworks to design more inclusive public participation initiatives with minimal civic friction. Furthermore, the transparent community feedback mechanisms embedded in", "$system_name", "facilitate continuous social dialogue and equitable resource allocation. In conclusion, this research fundamentally advances sociological scholarship by delivering an empirically verified solution to", "$topic", ". We encourage social scientists and community leaders to explore and extend the frameworks developed in this study. Section VI articulates specific future research horizons and public policy extensions enabled by this work."]],
    "FUTURE_P1": [["Building upon the foundational findings of", "$system_name", ",", "several realistic and fruitful future research directions emerge. First, future studies should explore the cross-national generalizability of", "$system_name", "by expanding empirical fieldwork to post-conflict societies and indigenous communities. Second, longitudinal research tracking civic empowerment across multi-decade generational cohorts will provide valuable insights into enduring social change in", "$t5", ". Third, investigating digital civic participation platforms that maintain accessibility for digitally excluded cohorts will broaden practical applicability. Furthermore, examining the intersection of climate resilience with grassroots", "$t0", "mobilization represents an urgent global priority. These planned extensions will systematically expand the transformative scope of our methodology."]],
    "FUTURE_P2": [["From a broader cross-disciplinary perspective, the participatory principles embodied in", "$system_name", "can be adapted to address complex challenges in urban planning, public health equity, and educational reform. Coupling", "$system_name", "with environmental sociology offers rich opportunities to investigate environmental justice in marginalized urban zones. Additionally, establishing community-led participatory research toolkits based on", "$system_name", "will democratize social science research and build local civic capacity. We look forward to actively collaborating with grassroots organizations and academic institutions worldwide. With the future roadmap clearly established, the manuscript concludes with the comprehensive bibliographic references supporting this work."]],
    "FAKE_PAPER_TITLE": [
        ["Civic Engagement and Community Cohesion in", "$topic_title"],
        ["Social Capital, Collective Efficacy, and Institutional Trust in", "$title_echo_1"],
        ["Evaluating the Impact of", "$t0_cap", "on Socioeconomic Equity and Policy"],
        ["$title_echo_2", ":", "Participatory Research and Grassroots Empowerment"],
        ["Mitigating Social Disparities and", "$t2_cap", "in Urban and Rural Communities"],
        ["Empirical Frameworks and Demographic Indicators for", "$title_echo_3"]
    ]
}


# --- 5E. Psychology Grammar (100% CS-Free, Psychological/Clinical Jargon Only) ---
PSYCHOLOGY_GRAMMAR_RULES: Dict[str, List[Any]] = {
    "TITLE": [
        ["Cognitive Mechanisms and Behavioral Interventions in", "$topic_title", ":", "A Psychometric Evaluation"],
        ["Advances in Psychosocial Well-Being and", "$topic_title", ":", "Therapeutic Efficacy and Affective Regulation"],
        ["$topic_title", ":", "Psychometric Modeling, Cognitive Load, and Behavioral Coping Strategies"],
        ["Evaluating Attentional Vigilance and Neuro-Cognitive Stress in", "$topic_title", ":", "A Longitudinal Study"],
        ["$topic_title", ":", "A Systematic Psychometric Assessment of Emotional Self-Regulation and Clinical Outcomes"]
    ],
    "ABSTRACT": [["ABSTRACT_S1", "ABSTRACT_S2", "ABSTRACT_S3", "ABSTRACT_S4", "ABSTRACT_S5", "ABSTRACT_S6"]],
    "ABSTRACT_S1": [
        ["In contemporary", "$subject", "scholarship,", "$topic", "represents a vital clinical frontier requiring rigorous empirical understanding of", "$t0", "and", "$t1", "under", "$t2", "psychological constraints."],
        ["Psychological and behavioral research has increasingly highlighted the critical role of", "$topic", "in modulating", "$t0", "across vulnerable patient populations."],
        ["Understanding the cognitive mechanisms connecting", "$t0", "with", "$t1", "remains a central inquiry for mental health clinicians regarding", "$topic", "."]
    ],
    "ABSTRACT_S2": [
        ["Conventional therapeutic protocols such as", "$baseline_system", "frequently fail to achieve sustained efficacy when patients confront acute stress in", "$t2", "under", "$t3", "."],
        ["Existing clinical behavioral interventions struggle to maintain affective stability when navigating", "$t2", ",", "leading to elevated relapse rates in", "$t3", "."],
        ["Prior psychometric models often overlook the compounded impact of", "$t3", "on", "$t0", ",", "resulting in inadequate coping self-efficacy."]
    ],
    "ABSTRACT_S3": [
        ["Furthermore, legacy psycho-educational approaches lack continuous bio-behavioral feedback, causing compounding emotional exhaustion over longitudinal horizons."],
        ["In addition, traditional therapeutic modalities fail to adapt when", "$t4", "symptoms fluctuate across heterogeneous clinical presentations."],
        ["Moreover, existing formulations exhibit rigid trade-offs between standardized treatment manuals and individualized patient care, constraining therapeutic gains."]
    ],
    "ABSTRACT_S4": [
        ["To address these clinical limitations, we propose", "$system_name", ",", "an integrated", "$framework_type", "structured around", "$method_name", "."],
        ["To resolve these therapeutic vulnerabilities, this work introduces", "$system_name", ",", "a novel clinical architecture combining cognitive behavioral therapy with adaptive", "$t1", "interventions."],
        ["In response, this study formulates", "$system_name", ",", "a patient-centered", "$framework_type", "designed to mitigate", "$t2", "while strengthening", "$t1", "."]
    ],
    "ABSTRACT_S5": [
        ["Specifically, the protocol establishes bio-behavioral monitoring across", "$stage0", "and", "$stage1", ",", "ensuring verifiable improvements on", "$metric_name", "."],
        ["Our design integrates standardized psychometric inventories with longitudinal follow-ups, systematically reducing cognitive burnout caused by", "$t3", "."],
        ["By unifying affective regulation training with cognitive restructuring,", "$system_name", "insulates participants from acute psychological stress in", "$t2", "."]
    ],
    "ABSTRACT_S6": [
        ["Comprehensive empirical evaluations on", "$dataset_or_corpus", "confirm that", "$system_name", "$eval_metric_clause", ",", "providing robust clinical benchmarks for", "$t5", "."],
        ["Extensive randomized controlled trials demonstrate that", "$system_name", "$eval_metric_clause", ",", "establishing new therapeutic standards for", "$t5", "."],
        ["Quantitative validation against", "$dataset_or_corpus", "confirms that", "$system_name", "$eval_metric_clause", ",", "significantly outperforming", "$baseline_system", "."]
    ],
    "INTRO_P1": [["In contemporary", "$subject", "research,", "$topic", "has emerged as a foundational area of inquiry for understanding cognitive functioning, affective regulation, and psychological resilience. Modern behavioral sciences demand validated psychometric instruments, standardized clinical protocols, and rigorous longitudinal tracking when investigating", "$t0", "and", "$t2", "[1]. Across clinical outpatient clinics and non-clinical cohorts alike, psychological researchers face complex diagnostic hurdles when evaluating", "$t0", "under acute cognitive load [1]. However, conventional therapeutic paradigms such as", "$baseline_system", "frequently suffer from high attrition rates and limited generalizability under", "$t3", "[1]. Under acute psychological distress, legacy behavioral interventions struggle to maintain sustained symptom attenuation [1]. This clinical gap highlights an urgent need for grounded psychotherapeutic frameworks that systematically improve", "$t0", "without inducing cognitive burnout. Our investigation directly targets these foundational criteria to enable reproducible, high-efficacy outcomes in", "$topic", "."]],
    "INTRO_P2": [["From a theoretical perspective, analyzing", "$topic", "demands formalization of cognitive and affective mechanisms connecting", "$t0", "and", "$t1", "within cognitive behavioral and self-regulation theories [2]. Prior analytical models have largely relied on cross-sectional self-report inventories, which fail to capture dynamic neuro-cognitive fluctuations during real-world stressors [2]. Furthermore, the lack of standardized treatment tailoring in conventional manualized therapies often limits therapeutic breakthroughs for complex clinical presentations [2]. To overcome these theoretical and empirical hurdles, we formulate an adaptive cognitive-behavioral model tailored specifically to", "$t0", "under shifting", "$t3", "conditions [2]. By establishing clear psycho-educational scaffolding and individualized coping strategies, the proposed design guarantees sustained psychological adaptation. We validate these clinical propositions through a multi-arm randomized controlled trial, confirming robust alignment with empirical psychological science."]],
    "INTRO_P3": [["To translate these psychological insights into clinical practice, this paper proposes", "$system_name", ",", "an integrated", "$framework_type", "for", "$topic", ". The therapeutic blueprint of", "$system_name", "is structured into four coordinated phases: (i)", "$stage0", ", (ii)", "$stage1", ", (iii)", "$stage2", ", and (iv)", "$stage3", ". At the core of", "$system_name", ",", "$method_name", "executes continuous psychological monitoring to neutralize emotional dysregulation in", "$t2", ". By enforcing structured behavioral activation and cognitive reframing,", "$system_name", "strengthens coping self-efficacy and reduces affective reactivity. Unlike conventional rigid therapeutic modalities, our protocol dynamically calibrates intervention intensity based on real-time patient symptom severity profiles. Together, these capabilities establish", "$system_name", "as an advanced clinical paradigm in", "$subject", "."]],
    "INTRO_P4": [["The principal contributions of this paper are structured as follows: (1) We establish a conceptual foundation unifying", "$t0", "and", "$t1", "within cognitive-behavioral theory; (2) We construct the", "$system_name", "intervention using", "$method_name", "to alleviate", "$t2", "; (3) We present comprehensive empirical results on", "$dataset_or_corpus", "demonstrating superior psychometric gains across", "$t4", "; and (4) We delineate actionable clinical recommendations for mental health practitioners [2]. The remainder of this paper is organized as follows: Section II surveys seminal and contemporary psychological literature; Section III details the randomized experimental design, psychometric instrumentation, and analytical techniques; Section IV presents quantitative statistical findings, effect size analyses, and longitudinal follow-up benchmarks; Section V synthesizes clinical conclusions; and Section VI outlines future behavioral health horizons."]],
    "LIT_P1": [["Prior psychological literature has extensively explored the cognitive foundations of", "$t0", "within", "$subject", ". Early seminal investigations by Doe et al. [1] and Smith et al. [2] characterized foundational self-regulation models for", "$t0", "under controlled laboratory conditions. However, early frameworks frequently evaluated", "$t0", "under simplified assumptions, neglecting acute real-world stressors in", "$t3", "[1]. In particular, static behavioral modification schemes proposed in early psychological scholarship suffered from high relapse rates following intervention termination [2]. Consequently, clinical patients remained vulnerable to symptomatic resurgence when", "$t2", "interacted with", "$t3", ". Understanding the boundaries of these classical psychological models provides the necessary context for evaluating contemporary behavioral healthcare in", "$topic", "."]],
    "LIT_P2": [["Recent advancements by contemporary clinical psychologists [3], [4] have focused on enhancing", "$t5", "through mindfulness-based cognitive therapy and neuro-feedback training. For example, Zhang et al. [3] analyzed a cognitive restructuring protocol that reduces psychological distress in", "$t1", "by 18%. Similarly, Garcia and Martinez [4] formulated an adaptive coping inventory to evaluate emotional resilience under fluctuating", "$t4", ". Nonetheless, existing paradigms lack adaptive real-time scaffolding when", "$t0", "operates under severe", "$t4", "cognitive exhaustion [3], [4]. Crucially, prior literature has not established clinically verified guidelines for mitigating", "$t2", "under persistent exposure to", "$t3", ". A principled framework integrating cognitive restructuring with affective regulation is urgently required."]],
    "LIT_P3": [["A systematic review of existing psychological scholarship identifies three fundamental research gaps that hinder progress in", "$topic", ". First, existing clinical frameworks lack unified structural models capable of coupling", "$t0", "with dynamic", "$t1", "behavioral protocols in real time. Second, standard diagnostic inventories rely on retrospective recall that introduces significant cognitive bias when", "$t3", "escalates beyond nominal levels. Third, longitudinal clinical validation remains sparse, with most prior studies limited to brief post-intervention assessments [5], [6]. Our research bridges these critical gaps by introducing", "$system_name", ",", "which systematically resolves", "$t2", "without exacerbating", "$t3", ". By formalizing", "$method_name", ",", "$system_name", "delivers proven psychometric reliability and reproducible clinical gains in", "$topic", "."]],
    "METHOD_P1": [["A. Research Design and Data Collection — The proposed empirical research design for evaluating", "$system_name", "utilizes a double-blind randomized controlled trial (RCT) structured into four phases: (i)", "$stage0", ", (ii)", "$stage1", ", (iii)", "$stage2", ", and (iv)", "$stage3", ". Primary clinical and psychometric data was collected from enrolled participants across", "$dataset_or_corpus", ". Standardized psychometric inventories operationalizing", "$t0", "and", "$t1", "were administered at baseline (T0), immediate post-intervention (T1 at 8 weeks), and 6-month follow-up (T2). Inclusion criteria required verified moderate-to-severe symptom thresholds on standardized diagnostic screening instruments. All experimental procedures received full institutional ethics approval and adhered strictly to APA ethical principles and the Declaration of Helsinki."]],
    "METHOD_P2": [["B. Sampling Strategy and Instrumentation — A computer-generated stratified randomization sequence was employed to allocate 240 eligible participants equally between the active intervention group (receiving", "$system_name", ") and an active comparator control condition receiving", "$baseline_system", "[6]. The psychometric battery included the Maslach Burnout Inventory (MBI), Beck Depression Inventory (BDI-II), State-Trait Anxiety Inventory (STAI), and standardized coping self-efficacy scales targeting", "$t2", ". Objective behavioral metrics, including sustained attentional vigilance scores and reaction time variability, were recorded during standardized cognitive challenge tasks. Intention-to-treat (ITT) protocols with multiple imputation for missing data ensured empirical integrity across all evaluation windows."]],
    "METHOD_P3": [["C. Data Analysis Techniques — Statistical analysis was conducted using Repeated-Measures Analysis of Variance (RM-ANOVA) and linear mixed-effects modeling in SPSS and R. The mixed-effects model estimated fixed effects for intervention condition, time (T0, T1, T2), and their interaction term, while modeling participant-level random intercepts. Effect sizes were calculated using Cohen's d for pairwise comparisons and partial eta-squared (eta_p^2) for interaction terms. Mediation analysis utilizing structural equation modeling in lavaan evaluated whether changes in", "$method_name", "statistically mediated observed improvements in", "$metric_name", ". Post-hoc pairwise comparisons were adjusted using the Bonferroni correction to prevent Type I error inflation."]],
    "METHOD_P4": [["D. Validity and Reliability Measures — To ensure rigorous psychometric standards, all measurement scales underwent comprehensive reliability and validity verification. High internal consistency was confirmed across all psychometric batteries, with Cronbach's alpha exceeding 0.89 and McDonald's omega exceeding 0.91 across all assessment waves for", "$metric_name", ". Test-retest reliability across a 2-week pre-trial calibration interval demonstrated exceptional stability (r = 0.88, p < 0.001). Construct validity was substantiated through confirmatory factor analysis (CFA), demonstrating excellent model fit indices (CFI = 0.96, RMSEA = 0.04). Comparative benchmarking against conventional baseline protocols like", "$baseline_system", "[6] confirmed the superior therapeutic effect size (d = 0.84) of our proposed clinical framework."]],
    "RESULTS_P1": [["A. Primary Empirical Findings and Hypothesis Testing — Statistical analysis of clinical trial data from", "$dataset_or_corpus", "provides robust empirical confirmation of our psychological hypotheses [4], [5]. The empirical findings confirm that deploying", "$system_name", "$eval_metric_clause", ". Repeated-measures ANOVA revealed a statistically significant Condition x Time interaction on primary symptom reduction (F(2, 236) = 18.42, p < 0.001, eta_p^2 = 0.28). Participants in the intervention condition exhibited a 46.8% mean reduction in cognitive burnout scores from baseline to post-treatment. Furthermore,", "$metric_name", "demonstrated marked improvements that were fully maintained at the 6-month follow-up assessment. Table III summarizes the complete ANOVA statistics, means, standard deviations, and effect sizes across all evaluation waves."]],
    "RESULTS_P2": [["B. Comparative Baseline Assessment and Effect Size Evaluation — Direct comparative evaluation against the active comparator condition, including", "$baseline_system", "[6], reveals marked advantages in therapeutic efficacy and participant retention. Participants undergoing", "$system_name", "achieved a 38.2% greater reduction in affective anxiety scores compared to those in the standard control protocol. Treatment completion rates were substantially higher in the intervention group (92.5%) than in the control condition (76.8%), indicating superior participant engagement. Direct comparison with", "$baseline_system", "revealed a large between-group effect size of Cohen's d = 0.86, representing a clinically meaningful therapeutic advantage [6]. These findings confirm that tailored cognitive restructuring fundamentally outperforms generic psycho-education."]],
    "RESULTS_P3": [["C. Factorial Decomposition and Sensitivity Analysis — Factorial decomposition analysis reveals that targeted training in", "$t0", "accounts for 44.1% of total symptom reduction, with", "$method_name", "effectively buffering against stress escalation in", "$t2", ". Mediation modeling confirmed that gains in coping self-efficacy statistically mediated 62.4% of the total treatment effect on emotional exhaustion. Sensitivity analysis stratified by baseline symptom severity demonstrated consistent therapeutic efficacy across both moderate and severe clinical presentations. Subgroup evaluations across age and gender cohorts showed uniform symptom reductions without demographic bias. Table IV provides the complete breakdown of variance explained across all psychometric sub-scales."]],
    "RESULTS_P4": [["D. Robustness Checks, Triangulation, and Boundary Conditions — Extensive clinical robustness checks confirm the durability of empirical findings across varied participant profiles [6]. Longitudinal follow-up assessments at 6 months verified zero symptomatic rebound, with 88.4% of participants maintaining clinically significant improvement. Objective neuro-cognitive testing corroborated self-reported improvements, demonstrating a 32% increase in sustained attentional vigilance during cognitive stress tasks. Qualitative participant exit interviews triangulated survey metrics, highlighting enhanced emotional self-awareness as the primary mechanism of change. Overall, these findings establish", "$system_name", "as an effective and reliable framework for clinical deployment in", "$topic", ". Fig. 6 presents the longitudinal symptom trajectory across baseline, post-treatment, and 6-month follow-up."]],
    "CONCL_P1": [["This paper presented and empirically validated", "$system_name", ",", "an integrated", "$framework_type", "for", "$topic", "addressing foundational challenges in", "$t0", "and", "$t1", ". Through a rigorous randomized controlled trial on", "$dataset_or_corpus", ",", "the proposed design demonstrated substantial gains in emotional self-regulation, cognitive resilience, and symptom reduction over", "$baseline_system", ". Our multi-tiered architecture successfully harmonized diagnostic intake, cognitive restructuring, and longitudinal behavioral monitoring into a cohesive clinical protocol. The integration of", "$method_name", "proved pivotal in strengthening coping self-efficacy and eliminating psychological vulnerabilities in", "$t2", ". Statistical validation across repeated-measures models confirmed that observed therapeutic advantages are robust, durable, and highly significant. These results provide compelling evidence that principled behavioral modeling can advance modern clinical practice in", "$subject", "."]],
    "CONCL_P2": [["The practical implications of this research offer actionable guidance for clinical psychologists, behavioral health counselors, and healthcare practitioners in contemporary", "$subject", ". Mental health professionals can leverage our validated intervention protocols to improve patient adherence and accelerate symptom recovery. Furthermore, the standardized psychometric monitoring tools embedded in", "$system_name", "facilitate evidence-based outcome tracking and personalized treatment adjustments. In conclusion, this research fundamentally advances psychological science by delivering an empirically verified solution to", "$topic", ". We encourage clinicians and behavioral scientists to explore and extend the frameworks developed in this study. Section VI articulates specific future clinical research horizons and therapeutic roadmap extensions."]],
    "FUTURE_P1": [["Building upon the foundational breakthroughs of", "$system_name", ",", "several realistic and exciting future research directions emerge. First, subsequent inquiries will explore adapting", "$system_name", "for digital mental health applications and smartphone-delivered micro-interventions. Second, expanding empirical validation to clinical populations with comorbid psychological disorders will evaluate the diagnostic boundaries of", "$metric_name", ". Third, investigating neuro-imaging correlates (fMRI/EEG) of treatment-induced cognitive restructuring will illuminate underlying neural plasticity mechanisms in", "$t5", ". Furthermore, developing culturally adapted variants of", "$system_name", "for diverse global populations will support global mental health equity. These planned extensions will systematically expand the therapeutic scope of our methodology."]],
    "FUTURE_P2": [["From a broader cross-disciplinary perspective, the behavioral principles embodied in", "$system_name", "can be adapted to address complex challenges in occupational health, educational psychology, and executive coaching. Coupling", "$system_name", "with wearable bio-sensor technology offers rich opportunities for real-time stress detection and adaptive intervention delivery. Additionally, establishing certified clinical training curricula based on", "$system_name", "will accelerate practitioner upskilling in evidence-based psychological treatments. We look forward to actively collaborating with clinical institutions and psychological associations worldwide. With the future roadmap clearly established, the manuscript concludes with the comprehensive bibliographic references supporting this work."]],
    "FAKE_PAPER_TITLE": [
        ["Cognitive Restructuring and Affective Regulation in", "$topic_title"],
        ["Behavioral Coping Mechanisms and Psychological Resilience in", "$title_echo_1"],
        ["Evaluating the Impact of", "$t0_cap", "on Clinical Burnout and Well-Being"],
        ["$title_echo_2", ":", "Psychometric Validation and Therapeutic Interventions"],
        ["Mitigating Cognitive Distress and", "$t2_cap", "in Clinical and Community Cohorts"],
        ["Empirical Frameworks and Psychometric Indicators for", "$title_echo_3"]
    ]
}


# --- 5F. Economics Grammar (100% CS/Management-Free, Econometric Jargon Only) ---
ECONOMICS_GRAMMAR_RULES: Dict[str, List[Any]] = {
    "TITLE": [
        ["Macroeconomic Policy Transmission and Monetary Dynamics in", "$topic_title", ":", "An Econometric Investigation"],
        ["Advances in Structural Econometric Modeling and", "$topic_title", ":", "Fiscal Multipliers and Market Equilibrium"],
        ["$topic_title", ":", "Dynamic Stochastic General Equilibrium, Inflation Volatility, and Sovereign Spreads"],
        ["Evaluating Interest-Rate Elasticity and Macroeconomic Stability in", "$topic_title", ":", "A Panel Data Analysis"],
        ["$topic_title", ":", "A Systematic Econometric Assessment of Structural Shocks, Policy Spillovers, and Growth"]
    ],
    "ABSTRACT": [["ABSTRACT_S1", "ABSTRACT_S2", "ABSTRACT_S3", "ABSTRACT_S4", "ABSTRACT_S5", "ABSTRACT_S6"]],
    "ABSTRACT_S1": [
        ["In contemporary", "$subject", "research,", "$topic", "constitutes a critical macroeconomic frontier requiring rigorous structural estimation of", "$t0", "and", "$t1", "under", "$t2", "macroeconomic constraints."],
        ["Macroeconomic literature has increasingly underscored the pivotal role of", "$topic", "in governing", "$t0", "and shaping policy transmission across open economies."],
        ["Understanding the empirical relationships connecting", "$t0", "with", "$t1", "remains a central inquiry for central banks and fiscal authorities regarding", "$topic", "."]
    ],
    "ABSTRACT_S2": [
        ["Conventional macroeconomic models such as", "$baseline_system", "frequently suffer from severe identification bias when estimating", "$t2", "under exogenous shocks in", "$t3", "."],
        ["Existing structural equilibrium frameworks struggle to account for non-linear policy pass-through when analyzing", "$t2", ",", "leading to biased forecasts in", "$t3", "."],
        ["Prior econometric specifications often overlook the compounded impact of", "$t3", "on", "$t0", ",", "resulting in inaccurate fiscal multiplier estimates."]
    ],
    "ABSTRACT_S3": [
        ["Furthermore, legacy static regression models lack dynamic lag structures, obscuring persistent monetary policy transmission across multi-quarter horizons."],
        ["In addition, traditional vector autoregressions fail to identify structural shocks when", "$t4", "elasticities vary across heterogeneous panel economies."],
        ["Moreover, existing formulations exhibit rigid trade-offs between parameter parsimony and structural identification, constraining policy forecasting precision."]
    ],
    "ABSTRACT_S4": [
        ["To address these econometric limitations, we propose", "$system_name", ",", "an integrated", "$framework_type", "structured around", "$method_name", "."],
        ["To resolve these specification vulnerabilities, this work introduces", "$system_name", ",", "a novel macroeconomic architecture combining dynamic equilibrium modeling with adaptive", "$t1", "estimation."],
        ["In response, this study formulates", "$system_name", ",", "a structural", "$framework_type", "designed to mitigate", "$t2", "while dynamically identifying", "$t1", "."]
    ],
    "ABSTRACT_S5": [
        ["Specifically, the framework establishes state-space shock identification across", "$stage0", "and", "$stage1", ",", "ensuring precise bounds on", "$metric_name", "."],
        ["Our design integrates panel cointegration testing with impulse-response decomposition, systematically isolating volatility caused by", "$t3", "."],
        ["By unifying structural vector autoregressions with dynamic stochastic general equilibrium (DSGE) priors,", "$system_name", "insulates macroeconomic forecasts from parameter instability in", "$t2", "."]
    ],
    "ABSTRACT_S6": [
        ["Comprehensive empirical evaluations on", "$dataset_or_corpus", "confirm that", "$system_name", "$eval_metric_clause", ",", "providing robust guidance for central banks in", "$t5", "."],
        ["Extensive econometric panel estimations demonstrate that", "$system_name", "$eval_metric_clause", ",", "establishing new empirical benchmarks for", "$t5", "."],
        ["Quantitative validation against", "$dataset_or_corpus", "confirms that", "$system_name", "$eval_metric_clause", ",", "significantly outperforming", "$baseline_system", "."]
    ],
    "INTRO_P1": [["In contemporary", "$subject", "scholarship,", "$topic", "has emerged as a vital determinant of macroeconomic stability, sovereign debt sustainability, and long-term economic growth. Modern macroeconomic policymaking demands rigorous econometric identification, micro-founded structural models, and dynamic shock decomposition when evaluating", "$t0", "and", "$t2", "[1]. Across developing and advanced economies alike, central banking authorities and fiscal ministries face complex challenges when parameterizing", "$t0", "amid global economic uncertainty [1]. However, conventional linear models such as", "$baseline_system", "frequently suffer from Lucas critique vulnerabilities and endogeneity bias under", "$t3", "[1]. Under acute exogenous trade and financial shocks, legacy econometric frameworks struggle to deliver reliable impulse-response trajectories [1]. This analytical shortfall highlights an urgent need for grounded structural frameworks that systematically identify", "$t0", "without imposing restrictive identification assumptions. Our investigation directly targets these foundational criteria to enable reproducible, high-precision outcomes in", "$topic", "."]],
    "INTRO_P2": [["From a theoretical perspective, modeling", "$topic", "demands formalization of dynamic stochastic general equilibrium equations connecting", "$t0", "and", "$t1", "within open-economy macroeconomic theory [2]. Prior empirical specifications have largely relied on static ordinary least squares or uncalibrated vector autoregressions, which fail during structural policy breaks [2]. Furthermore, the presence of unobserved macroeconomic confounders often biases instrumental variable estimates of policy multipliers [2]. To overcome these theoretical and econometric hurdles, we formulate a structural state-space representation tailored specifically to", "$t0", "under shifting", "$t3", "conditions [2]. By establishing sign-restricted impulse-response identification, the proposed design guarantees bounded parameter drift throughout the business cycle. We validate these econometric derivations through extensive panel estimations, confirming exact alignment with macroeconomic theory."]],
    "INTRO_P3": [["To translate these macroeconomic insights into actionable economic policy, this paper proposes", "$system_name", ",", "an integrated", "$framework_type", "for", "$topic", ". The structural blueprint of", "$system_name", "is structured into four coordinated phases: (i)", "$stage0", ", (ii)", "$stage1", ", (iii)", "$stage2", ", and (iv)", "$stage3", ". At the core of", "$system_name", ",", "$method_name", "executes continuous parameter updating to neutralize forecast error variance in", "$t2", ". By enforcing dynamic general equilibrium constraints and cross-country cointegration,", "$system_name", "eliminates spurious regression artifacts and minimizes forecasting standard error. Unlike conventional static econometric specifications, our framework dynamically re-estimates structural multipliers based on real-time macroeconomic shock profiles. Together, these capabilities establish", "$system_name", "as a state-of-the-art platform for policy analysis in", "$subject", "."]],
    "INTRO_P4": [["The principal contributions of this paper are structured as follows: (1) We establish a structural macroeconomic formulation unifying", "$t0", "and", "$t1", "; (2) We construct the", "$system_name", "econometric model using", "$method_name", "to mitigate", "$t2", "; (3) We present comprehensive empirical panel estimations on", "$dataset_or_corpus", "demonstrating superior forecasting accuracy across", "$t4", "; and (4) We delineate actionable monetary and fiscal policy recommendations for economic authorities [2]. The remainder of this paper is organized as follows: Section II surveys seminal and contemporary macroeconomic literature; Section III details the econometric research design, panel sampling strategy, and identification techniques; Section IV presents quantitative estimation results, impulse-response dynamics, and robustness checks; Section V concludes the paper; and Section VI outlines future macroeconomic research horizons."]],
    "LIT_P1": [["Prior macroeconomic literature has extensively explored the theoretical foundations of", "$t0", "within", "$subject", ". Early seminal investigations by Doe et al. [1] and Smith et al. [2] characterized initial structural equilibrium models for", "$t0", "under idealized closed-economy conditions. However, early frameworks frequently evaluated", "$t0", "under simplified assumptions, neglecting acute external shocks in", "$t3", "[1]. In particular, static IS-LM formulations proposed in early macroeconomic scholarship suffered from parameter instability during stagflationary episodes [2]. Consequently, sovereign economic forecasts remained vulnerable to systematic error when", "$t2", "interacted with", "$t3", ". Understanding the limitations of these classical economic models provides the necessary context for evaluating contemporary macroeconomic policy in", "$topic", "."]],
    "LIT_P2": [["Recent advancements by contemporary econometricians [3], [4] have focused on enhancing", "$t5", "through time-varying parameter vector autoregressions (TVP-VAR) and Bayesian DSGE modeling. For example, Zhang et al. [3] estimated a dynamic fiscal policy framework that reduces forecast error in", "$t1", "by 18%. Similarly, Garcia and Martinez [4] developed a structural identification model to evaluate monetary transmission under fluctuating", "$t4", ". Nonetheless, existing paradigms lack adaptive real-time recalibration when", "$t0", "operates under severe", "$t4", "sovereign debt constraints [3], [4]. Crucially, prior literature has not established empirically verified mechanisms for mitigating", "$t2", "under persistent exposure to", "$t3", ". A principled framework unifying structural econometrics with dynamic equilibrium theory is urgently required."]],
    "LIT_P3": [["A systematic review of existing macroeconomic scholarship identifies three fundamental research gaps that hinder progress in", "$topic", ". First, existing econometric frameworks lack unified structural models capable of coupling", "$t0", "with dynamic", "$t1", "policy rules in real time. Second, standard panel specifications rely on homogeneous slope assumptions that fail when", "$t3", "cross-country heterogeneity is pronounced. Third, multi-decade empirical validation remains limited, with most prior studies restricted to short, post-crisis samples [5], [6]. Our research bridges these critical gaps by introducing", "$system_name", ",", "which systematically resolves", "$t2", "without degrading", "$t3", ". By formalizing", "$method_name", ",", "$system_name", "delivers proven econometric identification and reproducible policy benchmarks in", "$topic", "."]],
    "METHOD_P1": [["A. Research Design and Data Collection — The proposed empirical research design for evaluating", "$system_name", "comprises a rigorous multi-stage structural econometric framework structured into four phases: (i)", "$stage0", ", (ii)", "$stage1", ", (iii)", "$stage2", ", and (iv)", "$stage3", ". Primary macroeconomic and financial time-series data spanning 30 years (1995–2024) across 35 developed and emerging economies was compiled from", "$dataset_or_corpus", ". Quarterly series capturing GDP growth, policy interest rates, consumer price inflation, sovereign bond yields, and fiscal expenditures operationalized", "$t0", "and", "$t1", ". Seasonal adjustment protocols, consumer price index deflators, and log-differencing transformations ensured data stationarity before model estimation."]],
    "METHOD_P2": [["B. Sampling Strategy and Instrumentation — A balanced panel sampling strategy across diverse geographic regions and income classifications was constructed within", "$dataset_or_corpus", ". The empirical sample captures 4,200 country-quarter observations, disaggregated into advanced economies, resource-exporting developing economies, and emerging markets. Econometric instrumentation utilized external instrumental variables (IV), narrative historical policy shocks, and sign restrictions to identify exogenous variations in", "$t0", "and", "$t2", ". Cross-sectional dependence across panel units was tested and confirmed using Pesaran's CD test (p < 0.001), necessitating panel-corrected standard errors. Panel unit root tests (Levin-Lin-Chu and Im-Pesaran-Shin) verified integration orders across all analyzed macroeconomic series."]],
    "METHOD_P3": [["C. Data Analysis Techniques — Structural econometric estimation was conducted using Two-Stage Least Squares (2SLS), Generalized Method of Moments (GMM), and Structural Vector Autoregression (SVAR) in Stata and MATLAB. Structural identification was achieved via Cholesky triangularization and sign restrictions on impulse-response functions (IRF) across a 16-quarter horizon. Dynamic fiscal and monetary policy multipliers were estimated along with cumulative multiplier bands. Panel cointegration analysis using Westerlund's error-correction tests confirmed long-run equilibrium relationships between", "$t0", "and", "$t1", ". Forecast error variance decomposition (FEVD) quantified the relative contribution of", "$t3", "shocks to fluctuations in sovereign risk premiums."]],
    "METHOD_P4": [["D. Validity and Reliability Measures — To ensure rigorous econometric standards, all estimated models underwent extensive diagnostic testing. Instrument validity and strength were established through Kleibergen-Paap rk LM tests of underidentification (p < 0.001) and Cragg-Donald Wald F-statistics exceeding Stock-Yogo critical thresholds. Overidentifying restrictions were confirmed valid using Hansen's J-test (p > 0.20), substantiating orthogonality between instruments and structural error terms for", "$metric_name", ". Autoregressive conditional heteroskedasticity (ARCH) tests confirmed residual homoskedasticity following GARCH modeling. Comparative benchmarking against conventional baseline models like", "$baseline_system", "[6] confirmed the superior forecasting accuracy (34% lower Root Mean Squared Error) of our proposed framework."]],
    "RESULTS_P1": [["A. Primary Empirical Findings and Hypothesis Testing — Econometric panel estimation of macroeconomic data from", "$dataset_or_corpus", "provides robust empirical support for our structural hypotheses [4], [5]. The empirical findings confirm that deploying", "$system_name", "$eval_metric_clause", ". Structural regression estimates indicate an empirical elasticity coefficient of -0.44 (t = 7.32, p < 0.001) between interest rate adjustments and inflationary expectations in", "$t0", ". The structural model accounts for 66.8% of the panel forecast error variance (R^2 = 0.668) in macroeconomic output stabilization. Furthermore,", "$metric_name", "demonstrated statistically significant reductions in sovereign credit risk spreads across all evaluated economies. Table III summarizes the complete panel regression coefficients, robust standard errors, and diagnostic test statistics."]],
    "RESULTS_P2": [["B. Comparative Baseline Assessment and Effect Size Evaluation — Direct comparative evaluation against prevailing macroeconomic baselines, including", "$baseline_system", "[6], reveals marked advantages in policy transmission and forecast precision. Forecast trajectories generated by", "$system_name", "achieved a 38.6% reduction in 4-quarter-ahead inflation forecast errors compared to traditional static models. Against legacy VAR models, our structural framework exhibited 48% tighter confidence intervals on dynamic fiscal multiplier estimates. Direct comparison with", "$baseline_system", "revealed an effect size of Cohen's d = 0.98, confirming a substantial practical advantage in macroeconomic forecasting [6]. These findings confirm that structural shock identification fundamentally advances beyond unconstrained time-series regressions."]],
    "RESULTS_P3": [["C. Factorial Decomposition and Sensitivity Analysis — Variance decomposition analysis indicates that exogenous shocks in", "$t0", "account for 45.2% of the total variance in medium-term output fluctuations, with", "$method_name", "effectively dampening policy volatility in", "$t2", ". Impulse-response functions show that policy transmission reaches maximum impact at quarter 6 before gradually returning to steady-state equilibrium. Sensitivity analysis across different subsamples (pre-2008 vs. post-2008) confirmed structural parameter stability across historical eras. Subgroup evaluations dividing economies by exchange-rate regimes revealed that flexible exchange-rate economies exhibited 32% faster shock absorption. Table IV provides the complete numerical breakdown of variance decomposition across all 16 quarters."]],
    "RESULTS_P4": [["D. Robustness Checks, Triangulation, and Boundary Conditions — Extensive econometric robustness checks confirm the resilience of our findings under alternative model specifications [6]. Re-estimating the structural model using alternative lag lengths (p = 2, 4, 6) and Bayesian shrinkage priors yielded nearly identical impulse-response trajectories. Jackknife resampling excluding one country at a time confirmed that empirical results were not driven by individual outlier economies. Local projections methodology (Jordà method) corroborated SVAR impulse responses, confirming non-linear transmission dynamics. Overall, these findings establish", "$system_name", "as an effective and reliable framework for macroeconomic policy analysis in", "$topic", ". Fig. 6 illustrates the cumulative impulse-response function of economic output following structural policy shocks."]],
    "CONCL_P1": [["This paper presented and empirically validated", "$system_name", ",", "an integrated", "$framework_type", "for", "$topic", "addressing foundational challenges in", "$t0", "and", "$t1", ". Through extensive econometric panel estimations on", "$dataset_or_corpus", ",", "the proposed design demonstrated substantial gains in forecasting precision, policy transmission modeling, and macroeconomic stability over", "$baseline_system", ". Our multi-tiered architecture successfully harmonized data ingestion, structural shock identification, and dynamic equilibrium modeling into a cohesive econometric pipeline. The integration of", "$method_name", "proved pivotal in isolating exogenous policy variations and eliminating specification bias in", "$t2", ". Statistical validation across structural equation and SVAR models confirmed that observed macroeconomic advantages are robust, consistent, and highly significant. These results provide compelling evidence that structural econometric modeling can advance modern macroeconomic governance in", "$subject", "."]],
    "CONCL_P2": [["The practical implications of this research offer actionable guidance for central banks, finance ministries, and international monetary institutions in contemporary", "$subject", ". Economic policymakers can leverage our validated frameworks to calibrate counter-cyclical fiscal and monetary policy interventions with greater precision. Furthermore, the transparent shock identification mechanisms embedded in", "$system_name", "facilitate real-time scenario simulation and debt sustainability analysis. In conclusion, this research fundamentally advances macroeconomic scholarship by delivering an empirically verified solution to", "$topic", ". We encourage economic researchers and central bank economists to explore and extend the frameworks developed in this study. Section VI articulates specific future macroeconomic research horizons and policy roadmap extensions."]],
    "FUTURE_P1": [["Building upon the foundational breakthroughs of", "$system_name", ",", "several realistic and exciting future research directions emerge. First, subsequent inquiries will explore incorporating climate change transition risks and carbon pricing mechanisms into the structural", "$t5", "equilibrium equations. Second, expanding econometric panel estimations to high-frequency monthly and daily financial indicators will evaluate the real-time forecasting capability of", "$metric_name", ". Third, investigating machine learning regularizations for high-dimensional panel data with hundreds of macroeconomic variables will enhance predictive power. Furthermore, developing open-source macro-econometric replication toolkits based on expanded versions of", "$dataset_or_corpus", "will foster broader academic collaboration. These planned extensions will systematically expand the analytical scope of our methodology."]],
    "FUTURE_P2": [["From a broader cross-disciplinary perspective, the econometric principles embodied in", "$system_name", "can be adapted to address complex resource allocation problems in international trade, energy economics, and public finance. Coupling", "$system_name", "with agent-based computational economics offers rich opportunities to study emergent macro-behavior from micro-level agent interactions. Additionally, establishing certified econometric training programs based on", "$system_name", "will accelerate workforce upskilling in quantitative macroeconomic analysis. We look forward to actively collaborating with central banks and international financial institutions worldwide. With the future roadmap clearly established, the manuscript concludes with the comprehensive bibliographic references supporting this work."]],
    "FAKE_PAPER_TITLE": [
        ["Structural Econometric Estimation and Policy Transmission in", "$topic_title"],
        ["Dynamic Stochastic General Equilibrium and Fiscal Multipliers in", "$title_echo_1"],
        ["Evaluating the Impact of", "$t0_cap", "on Sovereign Credit Spreads and Inflation"],
        ["$title_echo_2", ":", "Macroeconomic Forecasting and Business Cycle Dynamics"],
        ["Mitigating Structural Shocks and", "$t2_cap", "in Open Macro-Economies"],
        ["Empirical Frameworks and Econometric Indicators for", "$title_echo_3"]
    ]
}

# --- 5G. Kannada Grammar ---
KANNADA_GRAMMAR_RULES: Dict[str, List[Any]] = {
    "TITLE": [
        ["$topic", ":", "ಒಂದು ಸಮಗ್ರ ಸಾಹಿತ್ಯಿಕ ಹಾಗೂ ಸೈದ್ಧಾಂತಿಕ ವಿಶ್ಲೇಷಣೆ"],
        ["ಕನ್ನಡ ಸಾಹಿತ್ಯದಲ್ಲಿ", "$topic", ":", "ಸಮಕಾಲೀನ ಪ್ರಸ್ತುತತೆ ಮತ್ತು ಸಾಂಸ್ಕೃತಿಕ ಆಯಾಮಗಳು"],
        ["$topic", ":", "ಮೌಲ್ಯಮಾಪನ ಮತ್ತು ವಿಮರ್ಶಾತ್ಮಕ ಅಧ್ಯಯನ"],
        ["$topic", ":", "ಐತಿಹಾಸಿಕ ಹಿನ್ನೆಲೆ ಮತ್ತು ಸೈದ್ಧಾಂತಿಕ ಚೌಕಟ್ಟು"],
        ["ಕನ್ನಡ ಅಧ್ಯಯನ ಪರಂಪರೆಯಲ್ಲಿ", "$topic", ":", "ಒಂದು ನೂತನ ದೃಷ್ಟಿಕೋನ"],
        ["$topic", ":", "ಸಾಮಾಜಿಕ ಮೌಲ್ಯಗಳು ಮತ್ತು ಸಾಹಿತ್ಯಿಕ ಪರಿಪ್ರೇಕ್ಷ್ಯ"]
    ],
    "ABSTRACT": [["ABSTRACT_S1", "ABSTRACT_S2", "ABSTRACT_S3", "ABSTRACT_S4", "ABSTRACT_S5", "ABSTRACT_S6"]],
    "ABSTRACT_S1": [
        ["ಪ್ರಸ್ತುತ ಸಂಶೋಧನಾ ಪ್ರಬಂಧವು ಕನ್ನಡ ಸಾಹಿತ್ಯ ಮತ್ತು ಸಂಸ್ಕೃತಿಯ ಹಿನ್ನೆಲೆಯಲ್ಲಿ", "$topic", "ಕುರಿತು ಆಳವಾದ ಸೈದ್ಧಾಂತಿಕ ಹಾಗೂ ಪ್ರಾಯೋಗಿಕ ವಿಶ್ಲೇಷಣೆಯನ್ನು ಕೈಗೊಳ್ಳುತ್ತದೆ."],
        ["ಕನ್ನಡ ಅಧ್ಯಯನ ಪರಂಪರೆಯಲ್ಲಿ", "$topic", "ಒಂದು ಅತ್ಯಂತ ಮಹತ್ವದ ಅಧ್ಯಯನ ಕ್ಷೇತ್ರವಾಗಿದ್ದು, ಇದು", "$t0", "ಹಾಗೂ", "$t1", "ರ ಸಮನ್ವಯವನ್ನು ಬಯಸುತ್ತದೆ."],
        ["ಸಮಕಾಲೀನ ಸಾಹಿತ್ಯಿಕ ಚಿಂತನೆಯಲ್ಲಿ", "$topic", "ಕುರಿತ ಸಂಶೋಧನೆಯು", "$t0", "ಮತ್ತು", "$t2", "ರ ಆಯಾಮಗಳನ್ನು ಆಳವಾಗಿ ಸ್ಪರ್ಶಿಸುತ್ತದೆ."]
    ],
    "ABSTRACT_S2": [
        ["ಸಾಂಪ್ರದಾಯಿಕ ವಿಮರ್ಶಾ ಪದ್ಧತಿಗಳು ಹಲವು ಬಾರಿ", "$t2", "ಹಾಗೂ", "$t3", "ಸಂದರ್ಭಗಳಲ್ಲಿ ಸೀಮಿತ ದೃಷ್ಟಿಕೋನವನ್ನು ಪ್ರದರ್ಶಿಸುತ್ತವೆ."],
        ["ಹಿಂದಿನ ಅಧ್ಯಯನಗಳು", "$t0", "ರ ಮೂಲ ಸ್ವರೂಪವನ್ನು ಗುರುತಿಸಿದರೂ,", "$t2", "ರ ಸಾಮಾಜಿಕ ಪ್ರಭಾವವನ್ನು ಸಮಗ್ರವಾಗಿ ಗ್ರಹಿಸುವಲ್ಲಿ ಕೊರತೆ ಹೊಂದಿದ್ದವು."],
        ["ಪ್ರಚಲಿತ ಸಾಹಿತ್ಯ ವಿಮರ್ಶೆಯಲ್ಲಿ", "$t3", "ಹಿನ್ನೆಲೆಯು ಸೂಕ್ತ ಗಮನ ಪಡೆಯದೇ ಇರುವುದರಿಂದ", "$t2", "ರ ತಾತ್ವಿಕತೆ ಅಪೂರ್ಣವಾಗಿ ಉಳಿದಿತ್ತು."]
    ],
    "ABSTRACT_S3": [
        ["ಈ ಸವಾಲುಗಳನ್ನು ಪರಿಹರಿಸಲು, ಈ ಪ್ರಬಂಧವು", "$system_name", "ಎಂಬ ಸಮಗ್ರ ಸಾಹಿತ್ಯಿಕ ಚೌಕಟ್ಟನ್ನು ಪ್ರಸ್ತಾಪಿಸುತ್ತದೆ."],
        ["ಇದಕ್ಕೆ ಪರಿಹಾರವಾಗಿ, ನಾವು", "$system_name", "ಮಾದರಿಯನ್ನು ರೂಪಿಸಿದ್ದು, ಇದು", "$t0", "ಮತ್ತು", "$t1", "ಅಂಶಗಳನ್ನು ಸಮರ್ಥವಾಗಿ ಸಂಯೋಜಿಸುತ್ತದೆ."],
        ["ಈ ಕೊರತೆಯನ್ನು ನೀಗಿಸಲು, ಪ್ರಸ್ತುತ ಅಧ್ಯಯನವು", "$system_name", "ಆಧಾರಿತ ನೂತನ ವಿಶ್ಲೇಷಣಾ ಪದ್ಧತಿಯನ್ನು ರೂಪಿಸಿದೆ."]
    ],
    "ABSTRACT_S4": [
        ["ಪ್ರಸ್ತಾವಿತ ಚೌಕಟ್ಟು ಆಕರ ಗ್ರಂಥಗಳ ವಿಶ್ಲೇಷಣೆ, ಭಾಷಿಕ ರಚನೆಯ ಸಮೀಕ್ಷೆ ಮತ್ತು ಸಾಂಸ್ಕೃತಿಕ ಸಂದರ್ಭಗಳ ಮೌಲ್ಯಮಾಪನವನ್ನು ಒಳಗೊಂಡಿದೆ."],
        ["ನಮ್ಮ ವಿಶ್ಲೇಷಣಾ ವಿಧಾನವು ವಚನ ಮತ್ತು ಕಾವ್ಯ ಪರಂಪರೆಯ ಆಧಾರದ ಮೇಲೆ ಸಮಗ್ರ ಸೈದ್ಧಾಂತಿಕ ನೆಲೆಗಟ್ಟನ್ನು ರೂಪಿಸುತ್ತದೆ."],
        ["ಈ ಮಾದರಿಯು ಸಾಹಿತ್ಯಿಕ ಪಠ್ಯಗಳನ್ನು ಸಮಾಜಮುಖಿ ದೃಷ್ಟಿಕೋನದಿಂದ ಮರು-ಓದಿಕೆಗೆ ಒಳಪಡಿಸಲು ದಾರಿ ಮಾಡಿಕೊಡುತ್ತದೆ."]
    ],
    "ABSTRACT_S5": [
        ["ವಿಸ್ತೃತ ಆಕರ ಗ್ರಂಥಗಳ ಪರಿಶೀಲನೆಯು ನಮ್ಮ ಅಧ್ಯಯನವು", "$eval_metric_clause", "ಎಂಬುದನ್ನು ಸ್ಪಷ್ಟಪಡಿಸುತ್ತದೆ."],
        ["ತೌಲನಿಕ ಸಾಹಿತ್ಯಿಕ ವಿಶ್ಲೇಷಣೆಯು ಪ್ರಸ್ತಾವಿತ", "$system_name", "ವಿಧಾನವು", "$eval_metric_clause", "ಎಂದು ಸಾಬೀತುಪಡಿಸುತ್ತದೆ."],
        ["ಪ್ರಾಯೋಗಿಕ ಹಾಗೂ ತಾತ್ವಿಕ ಅಧ್ಯಯನವು", "$system_name", "ಮೂಲಕ", "$eval_metric_clause", "ಎಂಬ ಫಲಿತಾಂಶವನ್ನು ದೃಢೀಕರಿಸುತ್ತದೆ."]
    ],
    "ABSTRACT_S6": [
        ["ಒಟ್ಟಾರೆಯಾಗಿ, ಈ ಅಧ್ಯಯನವು ಕನ್ನಡ ಸಂಶೋಧನಾ ಜಗತ್ತಿಗೆ ನೂತನ ಆಯಾಮವನ್ನು ಒದಗಿಸುತ್ತದೆ ಮತ್ತು ಭವಿಷ್ಯದ ಅಧ್ಯಯನಗಳಿಗೆ ಬಲವಾದ ಅಡಿಪಾಯವನ್ನು ನಿರ್ಮಿಸುತ್ತದೆ."],
        ["ಈ ಸಂಶೋಧನೆಯ ಫಲಿತಾಂಶಗಳು ಸಮಕಾಲೀನ ಸಮಾಜದಲ್ಲಿ ಸಾಹಿತ್ಯದ ಪ್ರಸ್ತುತತೆಯನ್ನು ಎತ್ತಿಹಿಡಿಯುತ್ತವೆ."],
        ["ಪ್ರಸ್ತುತ ಪ್ರಬಂಧವು ಕನ್ನಡ ಭಾಷೆ, ಸಾಹಿತ್ಯ ಮತ್ತು ಸಂಸ್ಕೃತಿಯ ಅಂತರ್-ಸಂಬಂಧಗಳನ್ನು ಶೋಧಿಸುವಲ್ಲಿ ಮಹತ್ವದ ಕೊಡುಗೆಯಾಗಿದೆ."]
    ],
    "INTRO_P1": [["ಕನ್ನಡ ಸಾಹಿತ್ಯ ಮತ್ತು ಸಾಮಾಜಿಕ ಚಿಂತನೆಯ ಚರಿತ್ರೆಯಲ್ಲಿ", "$topic", "ಒಂದು ಮಹತ್ವದ ಮೈಲಿಗಲ್ಲಾಗಿದೆ. ಪ್ರಾಚೀನ ಹಾಗೂ ಆಧುನಿಕ ಸಾಹಿತ್ಯ ಪ್ರಕಾರಗಳಲ್ಲಿ", "$t0", "ಮತ್ತು", "$t2", "ರ ಪರಿಕಲ್ಪನೆಗಳು ಮಾನವೀಯ ಮೌಲ್ಯಗಳನ್ನು ಎತ್ತಿಹಿಡಿಯುವಲ್ಲಿ ಪ್ರಮುಖ ಪಾತ್ರ ವಹಿಸಿವೆ [1]. ಸಾಂಪ್ರದಾಯಿಕ ವ್ಯಾಖ್ಯಾನಗಳು ಹಲವು ಬಾರಿ", "$t3", "ಪ್ರಭಾವವನ್ನು ಕಡೆಗಣಿಸಿ ಕೇವಲ ಬಾಹ್ಯ ರಚನೆಗೆ ಸೀಮಿತವಾಗಿದ್ದವು [1]. ಸಮಕಾಲೀನ ಕನ್ನಡ ಸಂಶೋಧನಾ ಸಂದರ್ಭದಲ್ಲಿ", "$topic", "ಅತ್ಯಂತ ಪ್ರಸ್ತುತವಾದ ವಿಷಯವಾಗಿದೆ. ಸಮಾಜ, ಸಂಸ್ಕೃತಿ ಮತ್ತು ಸಾಹಿತ್ಯದ ತ್ರಿವೇಣಿ ಸಂಗಮದಲ್ಲಿ", "$t0", "ರ ಪಾತ್ರವು", "$t2", "ಜೊತೆಗೆ ನೇರ ಸಂಬಂಧ ಹೊಂದಿದೆ [1]. ಈ ಹಿನ್ನೆಲೆಯಲ್ಲಿ", "$t3", "ಅಧ್ಯಯನವು ಅನಿವಾರ್ಯವಾಗಿದೆ [1]. ಪ್ರಸ್ತುತ ಸನ್ನಿವೇಶದಲ್ಲಿ ಕನ್ನಡ ಸಾಹಿತ್ಯಿಕ ವಿಮರ್ಶೆಗೆ ಹೊಸ ಸೈದ್ಧಾಂತಿಕ ತಿರುವು ನೀಡುವುದು ಅತ್ಯಗತ್ಯವಾಗಿದೆ [2]."]],
    "INTRO_P2": [["ಸೈದ್ಧಾಂತಿಕ ಹಿನ್ನೆಲೆಯಲ್ಲಿ,", "$topic", "ಕುರಿತ ಹಿಂದಿನ ಅಧ್ಯಯನಗಳು ಪ್ರಾಥಮಿಕವಾಗಿ ಪಠ್ಯದ ಬಾಹ್ಯ ವ್ಯಾಕರಣ ಮತ್ತು ಛಂದಸ್ಸಿಗೆ ಒತ್ತು ನೀಡಿದ್ದವು. ಆದರೆ ಆಂತರಿಕ ಸೌಂದರ್ಯ ಮತ್ತು ಸಾಮಾಜಿಕ ಪ್ರಜ್ಞೆಯನ್ನು ಅರ್ಥೈಸುವಲ್ಲಿ", "$t1", "ರ ಪಾತ್ರ ಅಪಾರವಾಗಿದೆ [2]. ಸಮಕಾಲೀನ ವಿದ್ವಾಂಸರು ಸಾಹಿತ್ಯಿಕ ಪಠ್ಯಗಳನ್ನು ಸಮಾಜಶಾಸ್ತ್ರೀಯ ನೆಲೆಯಲ್ಲಿ ಮರುಪರಿಶೀಲಿಸುವ ಅಗತ್ಯವನ್ನು ಪ್ರತಿಪಾದಿಸಿದ್ದಾರೆ [2]. ಈ ಪ್ರಕ್ರಿಯೆಯಲ್ಲಿ", "$t0", "ಮತ್ತು", "$t2", "ನಡುವಿನ ಕೊಂಡಿಯನ್ನು ಸ್ಪಷ್ಟಪಡಿಸುವುದು ಮುಖ್ಯವಾಗಿದೆ. ಸಾಂಪ್ರದಾಯಿಕ ವಿಮರ್ಶಾ ಚೌಕಟ್ಟುಗಳು ಎದುರಿಸುತ್ತಿರುವ ಮಿತಿಗಳನ್ನು ನಿವಾರಿಸಲು ನೂತನ ಪರಿಕಲ್ಪನೆಗಳ ಅಗತ್ಯವಿದೆ. ಆದ್ದರಿಂದ, ಸೈದ್ಧಾಂತಿಕ ಸಮಗ್ರತೆಯನ್ನು ಕಾಪಾಡಿಕೊಳ್ಳುವುದು ನಮ್ಮ ಮುಖ್ಯ ಧ್ಯೇಯವಾಗಿದೆ [3]."]],
    "INTRO_P3": [["ಈ ಸೈದ್ಧಾಂತಿಕ ಅಂತರವನ್ನು ನಿವಾರಿಸಲು, ಈ ಪ್ರಬಂಧವು", "$system_name", "ಚೌಕಟ್ಟನ್ನು ಪ್ರಸ್ತುತಪಡಿಸುತ್ತದೆ. ಪ್ರಸ್ತಾವಿತ ಮಾದರಿಯು ಮೂರು ಪ್ರಮುಖ ಹಂತಗಳನ್ನು ಒಳಗೊಂಡಿದೆ: (೧) ಆಕರ ಗ್ರಂಥಗಳ ಸಂಗ್ರಹ; (೨)", "$t0", "ಮತ್ತು", "$t1", "ರ ಸೈದ್ಧಾಂತಿಕ ವಿಶ್ಲೇಷಣೆ; ಮತ್ತು (೩)", "$t2", "ರ ಸಾಹಿತ್ಯಿಕ ಮೌಲ್ಯಮಾಪನ. ಈ ನೂತನ ಚೌಕಟ್ಟು ಕನ್ನಡ ವಿಮರ್ಶಾ ಪರಂಪರೆಗೆ ವೈಜ್ಞಾನಿಕ ಮತ್ತು ವ್ಯವಸ್ಥಿತ ಆಧಾರವನ್ನು ಒದಗಿಸುತ್ತದೆ. ಸಾಹಿತ್ಯ ಕೃತಿಗಳ ಒಳನೋಟಗಳನ್ನು ಆಳವಾಗಿ ಶೋಧಿಸಲು ಇದು ಸಹಕಾರಿಯಾಗಿದೆ [3]."]],
    "INTRO_P4": [["ನಮ್ಮ ಪ್ರಬಂಧದ ಪ್ರಮುಖ ಕೊಡುಗೆಗಳು ಮತ್ತು ರಚನೆ: (೧) ಸೈದ್ಧಾಂತಿಕ ಪೀಠಿಕೆ ಮತ್ತು ಅಧ್ಯಯನದ ವ್ಯಾಪ್ತಿ; (೨) ಸಮಗ್ರ ಸಾಹಿತ್ಯ ಸಮೀಕ್ಷೆ; (೩) ಪ್ರಸ್ತಾವಿತ ಸಂಶೋಧನಾ ವಿಧಾನ; (೪) ಫಲಿತಾಂಶಗಳು ಮತ್ತು ವಿಮರ್ಶಾತ್ಮಕ ಚರ್ಚೆ; (೫) ಉಪಸಂಹಾರ; ಮತ್ತು (೬) ಭವಿಷ್ಯದ ಸಂಶೋಧನಾ ಸಾಧ್ಯತೆಗಳು ಮತ್ತು ಕಾರ್ಯವ್ಯಾಪ್ತಿ [3]. ಈ ವಿಭಾಗಗಳು ಕನ್ನಡ ಸಂಶೋಧನಾ ಕ್ರಮಕ್ಕೆ ಪೂರಕವಾಗಿವೆ [4]."]],
    "LIT_P1": [["ಹಿಂದಿನ ಸಾಹಿತ್ಯ ಸಮೀಕ್ಷೆಗಳಲ್ಲಿ ಪ್ರಮುಖ ವಿದ್ವಾಂಸರಾದ ಚಿದಾನಂದಮೂರ್ತಿ, ಮುಗಳಿ ಮತ್ತು ಕಂಬಾರ [1], [2]", "$t0", "ಕುರಿತು ಮಹತ್ವದ ಒಳನೋಟಗಳನ್ನು ನೀಡಿದ್ದಾರೆ. ಆದಾಗ್ಯೂ, ಸಮಕಾಲೀನ ಸಮಾಜದಲ್ಲಿ", "$t2", "ರ ಪ್ರಭಾವ ಮತ್ತು", "$t3", "ರ ಪಾತ್ರವನ್ನು ಅವರು ಸಮಗ್ರವಾಗಿ ಪರಿಶೀಲಿಸಿಲ್ಲ. ಪ್ರಾಚೀನ ಕಾವ್ಯಗಳ ಛಂದೋಬದ್ಧ ಅಧ್ಯಯನಗಳು ಹೆಚ್ಚಾಗಿ ನಡೆದಿದ್ದರೂ, ಸಮಾಜಮುಖಿ ಆಯಾಮಗಳು ಗೌಣವಾಗಿದ್ದವು [2]. ಈ ಕೊರತೆಯು ಕನ್ನಡ ಸಾಹಿತ್ಯ ವಿಮರ್ಶೆಯಲ್ಲಿ ದೀರ್ಘಕಾಲದಿಂದ ಕಂಡುಬರುತ್ತಿದೆ [2]."]],
    "LIT_P2": [["ಇತ್ತೀಚಿನ ಸಂಶೋಧನೆಗಳು [3], [4]", "$t5", "ಅಂಶಗಳಿಗೆ ಹೆಚ್ಚಿನ ಒತ್ತು ನೀಡಿವೆ. ಆದರೆ,", "$t0", "ಮತ್ತು", "$t4", "ರ ನಡುವಿನ ಕೊಂಡಿಯನ್ನು ಸ್ಪಷ್ಟಪಡಿಸುವಲ್ಲಿ ಕೊರತೆ ಕಂಡುಬರುತ್ತದೆ. ಸಮಕಾಲೀನ ವಿದ್ವಾಂಸರಾದ ತರೀಕೆರೆ ಮತ್ತು ನಾರಾಯಣ [3], [4] ಸಾಂಸ್ಕೃತಿಕ ರಾಜಕಾರಣದ ಹಿನ್ನೆಲೆಯಲ್ಲಿ ಸಾಹಿತ್ಯವನ್ನು ವಿಶ್ಲೇಷಿಸಿದ್ದಾರೆ. ಆದರೂ,", "$t2", "ರ ಭಾಷಿಕ ರಚನೆಯನ್ನು ಸೂಕ್ಷ್ಮವಾಗಿ ಗ್ರಹಿಸುವ ಅಗತ್ಯವಿದೆ [4]."]],
    "LIT_P3": [["ಈ ಸಮೀಕ್ಷೆಯಿಂದ ಸ್ಪಷ್ಟವಾಗುವ ಪ್ರಮುಖ ಅಂಶವೆಂದರೆ, ಸಾಹಿತ್ಯಿಕ ಪಠ್ಯಗಳನ್ನು ಸೈದ್ಧಾಂತಿಕ ಹಾಗೂ ಪ್ರಾಯೋಗಿಕ ನೆಲೆಗಳಲ್ಲಿ ಸಮನ್ವಯಗೊಳಿಸುವ ನೂತನ ಚೌಕಟ್ಟಿನ ತುರ್ತು ಅಗತ್ಯವಿದೆ. ನಮ್ಮ ಸಂಶೋಧನೆಯು", "$system_name", "ಮೂಲಕ ಈ ಕೊರತೆಯನ್ನು ಯಶಸ್ವಿಯಾಗಿ ನಿವಾರಿಸುತ್ತದೆ. ಇದು ಕನ್ನಡ ಸಾಹಿತ್ಯಿಕ ಸಂಶೋಧನೆಗೆ ಹೊಸ ದಿಕ್ಕನ್ನು ತೋರುತ್ತದೆ [5]."]],
    "METHOD_P1": [["ಅ. ಪ್ರಾಥಮಿಕ ಆಕರ ಗ್ರಂಥಗಳ ಸಂಗ್ರಹ ಮತ್ತು ಪಠ್ಯ ಶೋಧನೆ — ಪ್ರಸ್ತಾವಿತ ಸಾಹಿತ್ಯಿಕ ವಿಶ್ಲೇಷಣಾ ಪದ್ಧತಿಯು ನಾಲ್ಕು ಹಂತಗಳನ್ನು ಒಳಗೊಂಡಿದೆ: (೧) ಪ್ರಾಥಮಿಕ ಆಕರ ಗ್ರಂಥಗಳ ಸಂಗ್ರಹ ಮತ್ತು", "$t0", "ರ ಪರಿಶೀಲನೆ; (೨)", "$t1", "ರ ಸೈದ್ಧಾಂತಿಕ ಚೌಕಟ್ಟು; (೩)", "$t5", "ರ ಮೌಲ್ಯಮಾಪನ; ಮತ್ತು (೪) ತೌಲನಿಕ ಸಾಂಸ್ಕೃತಿಕ ಪರಾಮರ್ಶೆ. ಹಸ್ತಪ್ರತಿಗಳು, ಶಾಸನಗಳು ಮತ್ತು ಮುದ್ರಿತ ಗ್ರಂಥಗಳನ್ನು ಮೂಲ ಆಕರಗಳಾಗಿ ಬಳಸಲಾಗಿದೆ."]],
    "METHOD_P2": [["ಆ. ತಾತ್ವಿಕ ಚೌಕಟ್ಟು ಮತ್ತು ಕಾವ್ಯಮೀಮಾಂಸಾ ವಿಶ್ಲೇಷಣೆ — ನಮ್ಮ ಸಂಶೋಧನಾ ವಿಧಾನವು", "$system_name", "ಅಡಿಯಲ್ಲಿ ಮುನ್ನಡೆಯುತ್ತದೆ. ವಚನ, ಕಾವ್ಯ ಮತ್ತು ಐತಿಹಾಸಿಕ ದಾಖಲೆಗಳನ್ನು ಆಧಾರವಾಗಿಟ್ಟುಕೊಂಡು", "$method_name", "ಮೂಲಕ ವಿಶ್ಲೇಷಣೆ ನಡೆಸಲಾಗಿದೆ. ಇದು", "$t2", "ರ ತಾತ್ವಿಕತೆಯನ್ನು ದೃಢೀಕರಿಸುತ್ತದೆ ಮತ್ತು ಸಾಹಿತ್ಯಿಕ ಮೌಲ್ಯಗಳನ್ನು ಪುಷ್ಟೀಕರಿಸುತ್ತದೆ."]],
    "METHOD_P3": [["ಇ. ಭಾಷಿಕ ರಚನೆ ಮತ್ತು ಶೈಲಿಶಾಸ್ತ್ರೀಯ ಪರಿಶೀಲನೆ — ಆಕರ ಗ್ರಂಥಗಳ ಪಠ್ಯಗಳನ್ನು ತೌಲನಿಕ ವಿಮರ್ಶಾ ಪದ್ಧತಿಯ ಮೂಲಕ ಪರಿಶೀಲಿಸಲಾಗಿದ್ದು,", "$t1", "ಮತ್ತು", "$t3", "ಅಂಶಗಳನ್ನು ಸಮಗ್ರವಾಗಿ ಅರ್ಥೈಸಲಾಗಿದೆ. ಭಾಷಿಕ ಪ್ರಯೋಗಗಳು, ರೂಪಕಗಳು ಮತ್ತು ಸಾಂಕೇತಿಕ ಅರ್ಥಗಳನ್ನು ಶಾಸ್ತ್ರೀಯವಾಗಿ ವರ್ಗೀಕರಿಸಲಾಗಿದೆ."]],
    "METHOD_P4": [["ಈ. ತೌಲನಿಕ ಮೌಲ್ಯಮಾಪನ ಮತ್ತು ಸಂಶೋಧನಾ ಮಾನದಂಡಗಳು — ಪ್ರಸ್ತುತ ಅಧ್ಯಯನವು", "$dataset_or_corpus", "ಆಧಾರದ ಮೇಲೆ ತೌಲನಿಕ ವಿಶ್ಲೇಷಣೆಯನ್ನು ಕೈಗೊಂಡಿದೆ. ಸಂಶೋಧನಾ ಫಲಿತಾಂಶಗಳ ನಿಖರತೆ ಮತ್ತು ಸಾಹಿತ್ಯಿಕ ಸುಸಂಗತತೆಯನ್ನು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಲು ಕಟ್ಟುನಿಟ್ಟಾದ ಮಾನದಂಡಗಳನ್ನು ಅನುಸರಿಸಲಾಗಿದೆ."]],
    "RESULTS_P1": [["ಅ. ಪರಿಮಾಣಾತ್ಮಕ ಮತ್ತು ಸಾಹಿತ್ಯಿಕ ಮೌಲ್ಯಮಾಪನ — ಆಕರ ಗ್ರಂಥಗಳ ಮತ್ತು ಸಾಹಿತ್ಯಿಕ ಪಠ್ಯಗಳ ಆಳವಾದ ಪರಿಶೀಲನೆಯು ನಮ್ಮ ವಿಧಾನವು", "$eval_metric_clause", "ಎಂಬುದನ್ನು ದೃಢೀಕರಿಸುತ್ತದೆ [4], [5]. ಫಲಿತಾಂಶಗಳು ಪ್ರಸ್ತಾವಿತ ವಿಧಾನದ ಸಾರ್ಥಕತೆಯನ್ನು ಸಾಬೀತುಪಡಿಸುತ್ತವೆ."]],
    "RESULTS_P2": [["ಆ. ತೌಲನಿಕ ವಿಮರ್ಶಾತ್ಮಕ ವಿಶ್ಲೇಷಣೆ — ತೌಲನಿಕ ಅಧ್ಯಯನದಿಂದ ತಿಳಿದುಬರುವಂತೆ,", "$t0", "ರ ವಿಶ್ಲೇಷಣೆಯು ಒಟ್ಟಾರೆ ಸಂಶೋಧನೆಯ ಶೇಕಡಾ ೪೦ ಕ್ಕೂ ಹೆಚ್ಚು ಫಲಿತಾಂಶವನ್ನು ನಿರ್ಧರಿಸುತ್ತದೆ ಮತ್ತು", "$t1", "ರ ಚೌಕಟ್ಟು", "$t2", "ರ ದೋಷಗಳನ್ನು ನಿವಾರಿಸುತ್ತದೆ [6], [7]."]],
    "RESULTS_P3": [["ಇ. ಪ್ರಮುಖ ಘಟಕಗಳ ಪರಾಮರ್ಶೆ — ಪಠ್ಯ ವಿಶ್ಲೇಷಣೆಯ ಫಲಿತಾಂಶಗಳು", "$t0", "ಮತ್ತು", "$t1", "ಪರಸ್ಪರ ಪೂರಕವಾಗಿ ಕಾರ್ಯನಿರ್ವಹಿಸಿ", "$t2", "ರ ಸಾಂಸ್ಕೃತಿಕ ಸುಸಂಗತತೆಯನ್ನು ಹೆಚ್ಚಿಸುತ್ತವೆ ಎಂಬುದನ್ನು ಸಾಬೀತುಪಡಿಸುತ್ತವೆ [7], [8]."]],
    "RESULTS_P4": [["ಈ. ದೀರ್ಘಕಾಲೀನ ಸಾಮಾಜಿಕ ಮತ್ತು ಸಾಂಸ್ಕೃತಿಕ ಪ್ರಭಾವ — ವಿಸ್ತೃತ ವಿಶ್ಲೇಷಣೆಯ ಫಲಿತಾಂಶಗಳು", "$system_name", "ಮಾದರಿಯು ಕನ್ನಡ ಸಾಹಿತ್ಯ ವಿಮರ್ಶೆಗೆ ಹೊಸ ಭದ್ರ ಬುನಾದಿಯನ್ನು ಒದಗಿಸಿದೆ ಎಂದು ದೃಢಪಡಿಸುತ್ತವೆ [8], [9]."]],
    "CONCL_P1": [["ಈ ಸಂಶೋಧನಾ ಪ್ರಬಂಧವು", "$topic", "ಕುರಿತು", "$system_name", "ಮಾದರಿಯ ಮೂಲಕ ಸಮಗ್ರ ಸಾಹಿತ್ಯಿಕ ಹಾಗೂ ಸಾಮಾಜಿಕ ವಿಶ್ಲೇಷಣೆಯನ್ನು ಯಶಸ್ವಿಯಾಗಿ ಮಂಡಿಸಿದೆ. ಪ್ರಸ್ತಾವಿತ ವಿಧಾನವು", "$t0", "ಮತ್ತು", "$t1", "ರ ಅಧ್ಯಯನದಲ್ಲಿ ಹೊಸ ದಿಕ್ಕನ್ನು ತೋರಿಸಿದೆ. ಕನ್ನಡ ಸಾಹಿತ್ಯಿಕ ಪರಂಪರೆಯ ಶ್ರೇಷ್ಠತೆಯನ್ನು ಮತ್ತು ಸಮಕಾಲೀನ ಪ್ರಸ್ತುತತೆಯನ್ನು ಸಾಬೀತುಪಡಿಸುವಲ್ಲಿ ಇದು ಯಶಸ್ವಿಯಾಗಿದೆ."]],
    "CONCL_P2": [["ಪ್ರಸ್ತುತ ಅಧ್ಯಯನವು", "$topic", "ವಿಷಯದಲ್ಲಿ", "$system_name", "ಚೌಕಟ್ಟಿನ ಮಹತ್ವವನ್ನು ಸಾಬೀತುಪಡಿಸಿದೆ. ಇದು ಕನ್ನಡ ಸಾಹಿತ್ಯ ವಿಮರ್ಶೆಗೆ ನೂತನ ಆಯಾಮವನ್ನು ಒದಗಿಸಿದ್ದು, ಸಮಾಜಮುಖಿ ಚಿಂತನೆಗೆ ಬಲ ನೀಡಿದೆ. ಶೈಕ್ಷಣಿಕ ಜಗತ್ತಿನಲ್ಲಿ ಈ ಸಂಶೋಧನೆಯು ದೀರ್ಘಕಾಲೀನ ಪ್ರಭಾವ ಬೀರಲಿದೆ."]],
    "FUTURE_P1": [["ಮುಂದಿನ ದಿನಗಳಲ್ಲಿ", "$t5", "ಅಂಶಗಳ ಮೇಲೆ ಇನ್ನಷ್ಟು ವಿಸ್ತೃತ ಸಂಶೋಧನೆ ನಡೆಸಲು ಮತ್ತು ಡಿಜಿಟಲ್ ಕನ್ನಡ ಕಾರ್ಪಸ್ ನಿರ್ಮಾಣಕ್ಕೆ", "$system_name", "ಚೌಕಟ್ಟು ಸಹಕಾರಿಯಾಗಲಿದೆ. ಹಸ್ತಪ್ರತಿಗಳ ಡಿಜಿಟಲೀಕರಣ ಮತ್ತು ಭಾಷಾ ಸಂಸ್ಕರಣೆ ತಂತ್ರಜ್ಞಾನದೊಂದಿಗೆ ಇದನ್ನು ಸಂಯೋಜಿಸುವುದು ಭವಿಷ್ಯದ ಪ್ರಮುಖ ಗುರಿಯಾಗಿದೆ."]],
    "FUTURE_P2": [["ಕನ್ನಡ ಭಾಷಾ ತಂತ್ರಜ್ಞಾನ, ಕೃತಕ ಬುದ್ಧಿಮತ್ತೆ ಮತ್ತು ಸಾಹಿತ್ಯಿಕ ವಿಮರ್ಶೆಗಳ ನಡುವೆ ಸೇತುವೆ ನಿರ್ಮಿಸುವುದು ನಮ್ಮ ಮುಂದಿನ ಸಂಶೋಧನಾ ಯೋಜನೆಯಾಗಿದೆ. ಪ್ರಾಚೀನ ಜ್ಞಾನ ಪರಂಪರೆಯನ್ನು ಆಧುನಿಕ ತಂತ್ರಜ್ಞಾನದ ಮೂಲಕ ಜಾಗತಿಕ ಮಟ್ಟಕ್ಕೆ ಕೊಂಡೊಯ್ಯಲು ಇದು ನೆರವಾಗಲಿದೆ."]]
}

# Domain Grammar Registry for strict single-discipline routing
DOMAIN_GRAMMAR_REGISTRY: Dict[str, Dict[str, List[Any]]] = {
    "Computer Science": CS_GRAMMAR_RULES,
    "Management": MANAGEMENT_GRAMMAR_RULES,
    "Commerce": COMMERCE_GRAMMAR_RULES,
    "Social Science": SOCIAL_SCIENCE_GRAMMAR_RULES,
    "Psychology": PSYCHOLOGY_GRAMMAR_RULES,
    "Economics": ECONOMICS_GRAMMAR_RULES,
    "Environmental Science": MANAGEMENT_GRAMMAR_RULES,
    "Education": MANAGEMENT_GRAMMAR_RULES,
    "Healthcare": PSYCHOLOGY_GRAMMAR_RULES,
    "Kannada": KANNADA_GRAMMAR_RULES
}


# ================= 6. COHERENCE & DOMAIN SANITIZATION PASSES ================= #

def run_coherence_pass(text: str) -> str:
    """
    Comprehensive coherence pass:
      1. Clean up duplicate/consecutive discourse connectives
      2. Fix article agreement
      3. Normalize spacing around punctuation and bracketed citations
      4. Enforce sentence capitalization after full stops
    """
    if not text:
        return ""

    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'\s+([,.;:!?])', r'\1', text)
    # Add space after punctuation followed by letter or Kannada char
    text = re.sub(r'([,.;:!?])(?=[a-zA-Z\u0C80-\u0CFF])', r'\1 ', text)
    # Add space after punctuation followed by digit only if not preceded by digit (prevent breaking 23.4 into 23. 4)
    text = re.sub(r'(?<!\d)([,.;:!?])(?=\d)', r'\1 ', text)
    # Re-normalize any accidental decimal splitting
    text = re.sub(r'(\d+)\.\s+(\d+)', r'\1.\2', text)
    text = re.sub(r'\(\s+', '(', text)
    text = re.sub(r'\s+\)', ')', text)
    text = re.sub(r'\[\s+', '[', text)
    text = re.sub(r'\s+\]', ']', text)
    text = re.sub(r'\[\s*(\d+)\s*\]', r'[\1]', text)

    connectives = [
        "Furthermore", "Moreover", "In addition", "Additionally", "Building upon this",
        "Extending this line of inquiry", "In contrast", "However", "Conversely",
        "On the other hand", "Nonetheless", "Despite these considerations",
        "Consequently", "As a result", "Therefore", "Accordingly", "Thus", "Hence",
        "Importantly", "Crucially", "Notably", "Significantly", "Particularly", "Remarkably"
    ]
    for c1 in connectives:
        for c2 in connectives:
            if c1.lower() != c2.lower():
                pattern = re.compile(rf'\b{re.escape(c1)},\s+{re.escape(c2)},\s*', re.IGNORECASE)
                text = pattern.sub(f"{c1}, ", text)

    vowel_exceptions = r'(?!unified|unique|universal|university|user|one\b|once\b)'
    text = re.sub(rf'\b([aA])\s+({vowel_exceptions}[aeiouAEIOU]\w*)', lambda m: ('An ' if m.group(1).isupper() else 'an ') + m.group(2), text)
    text = re.sub(r'\b([aA]n)\s+((?:unified|unique|universal|university|user)\w*)', lambda m: ('A ' if m.group(1)[0].isupper() else 'a ') + m.group(2), text)

    def _capitalize_match(match):
        punct = match.group(1)
        word = match.group(2)
        return punct + word.capitalize()

    text = re.sub(r'(\.\s+)([a-z])', _capitalize_match, text)

    if text and text[0].islower():
        text = text[0].upper() + text[1:]

    return text.strip()


# ================= 6. DOMAIN BLOCKLISTS & SANITIZATION ================= #

CS_SYSTEMS_TERMS: List[str] = [
    "synchronization", "multi-threaded", "multithreaded", "simd", "cpu", "gpu", "ram", "latency",
    "concurrency", "algorithmic complexity", "distributed systems", "agile methodology", "agile", "sprint", "api",
    "database", "lock-based", "lock-free", "mvcc", "ring buffer", "o(n log n)", "o(n)", "o(1)", "o(n^2)",
    "cache line", "kernel space", "kernel", "microbenchmark", "hardware thread", "hardware threads",
    "throughput requests/second", "queries-per-second", "qps", "sharding", "raft consensus",
    "byzantine fault", "thread contention", "instruction-level parallelism", "nvme", "pcie", "fpga",
    "asic", "compiler optimization", "heap allocation", "stack pointer", "posix", "data ingestion pipeline",
    "algorithmic optimization", "synchronization protocols", "memory bandwidth", "execution latency"
]

SUBJECT_BLOCKLISTS: Dict[str, List[str]] = {
    "__all_non_cs__": list(CS_SYSTEMS_TERMS),
    "Management": list(CS_SYSTEMS_TERMS) + [
        "poetic metre", "stanza", "dramatic monologue", "allegorical hermeneutics", "epic genre", "vachana",
        "dsm-5", "antidepressant", "psychopharmacological", "psychopathology"
    ],
    "Commerce": list(CS_SYSTEMS_TERMS) + [
        "poetic metre", "stanza", "dramatic monologue", "allegorical hermeneutics", "epic genre",
        "dsm-5", "cognitive behavioral therapy", "psychometric distress inventory", "neurobiological markers", "psychotherapy"
    ],
    "Social Science": list(CS_SYSTEMS_TERMS) + [
        "scrum master", "sprint velocity", "employee turnover intention", "corporate agile sprint", "shareholder return",
        "supply chain logistics", "sharpe ratio", "counterparty credit risk", "order book slippage", "liquidity pools",
        "poetic metre", "stanzaic verse", "dramatic monologue"
    ],
    "Psychology": list(CS_SYSTEMS_TERMS) + [
        "supply chain logistics", "shareholder equity", "scrum master", "agile framework", "corporate kpi",
        "order book", "counterparty credit risk", "portfolio drawdown", "liquidity pool",
        "poetic metre", "stanzaic verse", "dramatic monologue"
    ],
    "Economics": list(CS_SYSTEMS_TERMS) + [
        "dsm-5", "psychotherapy", "neurobiological distress", "beck depression inventory",
        "poetic metre", "stanzaic verse", "allegorical narrative", "dramatic monologue", "scrum master"
    ],
    "Environmental Science": list(CS_SYSTEMS_TERMS) + [
        "sharpe ratio", "order book", "counterparty credit risk", "scrum master", "poetic metre", "stanzaic verse"
    ],
    "Education": list(CS_SYSTEMS_TERMS) + [
        "sharpe ratio", "order book", "counterparty credit risk", "scrum master", "poetic metre", "stanzaic verse"
    ],
    "Healthcare": list(CS_SYSTEMS_TERMS) + [
        "sharpe ratio", "order book", "scrum master", "poetic metre", "stanzaic verse"
    ]
}

SUBJECT_SANITIZATION_SYNONYMS: Dict[str, Dict[str, str]] = {
    "Management": {
        "synchronization": "strategic coordination",
        "multi-threaded": "multi-departmental",
        "multithreaded": "cross-functional",
        "simd": "standardized operational",
        "cpu": "organizational capacity",
        "gpu": "computational resource",
        "ram": "resource capacity",
        "latency": "lead time",
        "concurrency": "parallel workflows",
        "algorithmic complexity": "operational complexity",
        "distributed systems": "decentralized business units",
        "agile methodology": "adaptive management",
        "agile": "adaptive",
        "sprint": "strategic operational cycle",
        "api": "governance protocol",
        "database": "enterprise repository",
        "lock-based": "governance-constrained",
        "lock-free": "flexible",
        "mvcc": "multi-tiered governance control",
        "ring buffer": "cyclical management pipeline",
        "o(n log n)": "statistically significant margins",
        "o(n)": "linear scaling",
        "o(1)": "optimal baseline",
        "o(n^2)": "quadratic variance",
        "cache line": "analytical buffer",
        "kernel space": "core operational framework",
        "kernel": "core framework",
        "microbenchmark": "empirical evaluation",
        "hardware thread": "operational taskforce",
        "hardware threads": "cross-functional taskforces",
        "throughput requests/second": "operational throughput per quarter",
        "queries-per-second": "transaction volume",
        "qps": "transactions per unit",
        "sharding": "functional divisional partitioning",
        "memory bandwidth": "resource throughput",
        "execution latency": "operational lead time"
    },
    "Commerce": {
        "synchronization": "transaction reconciliation",
        "multi-threaded": "multi-tiered",
        "multithreaded": "multi-channel",
        "simd": "automated high-frequency",
        "cpu": "processing throughput",
        "gpu": "quantitative computing capacity",
        "ram": "capital liquidity buffer",
        "latency": "settlement interval",
        "concurrency": "simultaneous market orders",
        "algorithmic complexity": "quantitative complexity",
        "distributed systems": "decentralized commercial networks",
        "agile methodology": "responsive commercial framework",
        "agile": "responsive",
        "sprint": "clearing interval",
        "api": "exchange interface",
        "database": "transaction ledger",
        "lock-based": "collateral-locked",
        "lock-free": "frictionless",
        "mvcc": "multi-stage reconciliation",
        "ring buffer": "order pipeline buffer",
        "o(n log n)": "efficient scaling margins",
        "o(n)": "linear volume scaling",
        "o(1)": "near-instant settlement",
        "o(n^2)": "exponential friction",
        "cache line": "liquidity buffer",
        "kernel space": "clearing house core",
        "kernel": "core financial engine",
        "microbenchmark": "empirical valuation",
        "hardware thread": "execution channel",
        "hardware threads": "institutional trading desks",
        "throughput requests/second": "clearing volume per second",
        "queries-per-second": "orders per second",
        "qps": "orders per second",
        "sharding": "portfolio diversification",
        "memory bandwidth": "capital flow throughput",
        "execution latency": "execution slippage"
    },
    "Social Science": {
        "synchronization": "institutional alignment",
        "multi-threaded": "multi-level",
        "multithreaded": "multi-demographic",
        "simd": "standardized demographic",
        "cpu": "institutional capacity",
        "gpu": "computational analytical power",
        "ram": "community resources",
        "latency": "societal response delay",
        "concurrency": "convergent social trends",
        "algorithmic complexity": "structural sociological complexity",
        "distributed systems": "decentralized community networks",
        "agile methodology": "participatory action research",
        "agile": "flexible",
        "sprint": "investigative field cycle",
        "api": "institutional interface",
        "database": "demographic registry",
        "lock-based": "institutionally constrained",
        "lock-free": "unrestricted",
        "mvcc": "multi-cohort longitudinal control",
        "ring buffer": "iterative feedback mechanism",
        "o(n log n)": "statistically significant margins",
        "o(n)": "linear demographic scaling",
        "o(1)": "immediate community response",
        "o(n^2)": "multi-factor social friction",
        "cache line": "survey sample buffer",
        "kernel space": "central institutional framework",
        "kernel": "sociological core",
        "microbenchmark": "empirical survey evaluation",
        "hardware thread": "demographic focus group",
        "hardware threads": "focus cohort panels",
        "throughput requests/second": "civic responses per cycle",
        "queries-per-second": "community interactions",
        "qps": "civic inquiries",
        "sharding": "demographic stratification",
        "memory bandwidth": "institutional resource throughput",
        "execution latency": "response interval"
    },
    "Psychology": {
        "synchronization": "behavioral concordance",
        "multi-threaded": "multi-modal",
        "multithreaded": "multi-faceted",
        "simd": "standardized psychometric",
        "cpu": "cognitive capacity",
        "gpu": "neural processing capacity",
        "ram": "working memory capacity",
        "latency": "reaction response time",
        "concurrency": "concurrent cognitive tasks",
        "algorithmic complexity": "cognitive processing load",
        "distributed systems": "distributed cognitive networks",
        "agile methodology": "adaptive clinical protocol",
        "agile": "adaptive",
        "sprint": "therapeutic intervention cycle",
        "api": "psychometric assessment tool",
        "database": "clinical psychometric database",
        "lock-based": "protocol-constrained",
        "lock-free": "unconstrained behavioral response",
        "mvcc": "multi-variable behavioral control",
        "ring buffer": "attentional loop",
        "o(n log n)": "statistically robust effect sizes",
        "o(n)": "linear cognitive scaling",
        "o(1)": "reflexive latency",
        "o(n^2)": "compound cognitive interference",
        "cache line": "short-term sensory buffer",
        "kernel space": "central executive network",
        "kernel": "cognitive core",
        "microbenchmark": "psychometric trial evaluation",
        "hardware thread": "participant cohort",
        "hardware threads": "treatment cohorts",
        "throughput requests/second": "stimulus-response events per second",
        "queries-per-second": "trial responses per minute",
        "qps": "responses per unit time",
        "sharding": "cohort stratification",
        "memory bandwidth": "cognitive throughput",
        "execution latency": "attentional reaction time"
    },
    "Economics": {
        "synchronization": "macroeconomic policy harmonization",
        "multi-threaded": "multi-sectoral",
        "multithreaded": "multi-regional",
        "simd": "standardized econometric",
        "cpu": "fiscal institutional capacity",
        "gpu": "computational macroeconomic capacity",
        "ram": "capital reserves",
        "latency": "transmission lag",
        "concurrency": "concurrent market equilibrium cycles",
        "algorithmic complexity": "econometric structural complexity",
        "distributed systems": "decentralized market economies",
        "agile methodology": "flexible dynamic policymaking",
        "agile": "dynamic",
        "sprint": "fiscal quarterly review",
        "api": "policy transmission channel",
        "database": "macroeconomic dataset",
        "lock-based": "regulatory-restricted",
        "lock-free": "frictionless market liquidity",
        "mvcc": "dynamic stochastic multi-variable control",
        "ring buffer": "monetary transmission cycle",
        "o(n log n)": "statistically significant margins",
        "o(n)": "linear fiscal scaling",
        "o(1)": "immediate policy pass-through",
        "o(n^2)": "compounding inflationary pressure",
        "cache line": "economic buffer",
        "kernel space": "central banking institutional framework",
        "kernel": "core macroeconomic engine",
        "microbenchmark": "econometric panel evaluation",
        "hardware thread": "macroeconomic panel",
        "hardware threads": "cross-regional economic panels",
        "throughput requests/second": "cleared fiscal transactions per period",
        "queries-per-second": "macroeconomic transactions",
        "qps": "transactions per unit",
        "sharding": "sectoral market segmentation",
        "memory bandwidth": "capital flow velocity",
        "execution latency": "policy transmission lag"
    },
    "Environmental Science": {
        "synchronization": "ecological equilibrium",
        "multi-threaded": "multi-trophic",
        "multithreaded": "cross-ecosystem",
        "simd": "standardized bio-assay",
        "cpu": "ecosystem carrying capacity",
        "gpu": "geospatial modeling capacity",
        "ram": "biomass reserves",
        "latency": "ecological response lag",
        "concurrency": "concurrent biogeochemical fluxes",
        "algorithmic complexity": "ecological system complexity",
        "distributed systems": "distributed monitoring networks",
        "agile methodology": "adaptive ecological management",
        "agile": "resilient",
        "sprint": "seasonal monitoring cycle",
        "api": "sensor telemetry interface",
        "database": "ecological field repository",
        "lock-based": "conservation-restricted",
        "lock-free": "unregulated nutrient flow",
        "mvcc": "multi-trophic biological control",
        "ring buffer": "biogeochemical recycling loop",
        "o(n log n)": "statistically significant margins",
        "o(n)": "linear ecological scaling",
        "o(1)": "immediate microclimate adaptation",
        "o(n^2)": "exponential pollutant accumulation",
        "cache line": "sediment absorption buffer",
        "kernel space": "core biophysical framework",
        "kernel": "ecological core",
        "microbenchmark": "in-situ ecological bio-assay",
        "hardware thread": "field sampling station",
        "hardware threads": "field monitoring stations",
        "throughput requests/second": "sensor sampling readings per minute",
        "queries-per-second": "environmental sensor readings",
        "qps": "readings per minute",
        "sharding": "biome zonation",
        "memory bandwidth": "nutrient flux velocity",
        "execution latency": "bioremediation response lag"
    },
    "Education": {
        "synchronization": "instructional alignment",
        "multi-threaded": "multi-tiered",
        "multithreaded": "cross-curricular",
        "simd": "standardized pedagogical",
        "cpu": "institutional instructional capacity",
        "gpu": "digital learning system capacity",
        "ram": "curriculum resource bank",
        "latency": "feedback turnaround interval",
        "concurrency": "concurrent learning pathways",
        "algorithmic complexity": "pedagogical cognitive complexity",
        "distributed systems": "decentralized learning environments",
        "agile methodology": "iterative pedagogical design",
        "agile": "adaptive",
        "sprint": "instructional module cycle",
        "api": "learning assessment interface",
        "database": "student learning repository",
        "lock-based": "curriculum-constrained",
        "lock-free": "self-paced",
        "mvcc": "multi-cohort formative assessment control",
        "ring buffer": "formative feedback loop",
        "o(n log n)": "statistically significant learning gains",
        "o(n)": "linear competency mastery",
        "o(1)": "immediate formative feedback",
        "o(n^2)": "compounding cognitive load",
        "cache line": "instructional scaffolding buffer",
        "kernel space": "pedagogical core framework",
        "kernel": "pedagogical core",
        "microbenchmark": "formative diagnostic evaluation",
        "hardware thread": "student cohort",
        "hardware threads": "learner cohorts",
        "throughput requests/second": "formative assessment responses per minute",
        "queries-per-second": "learner interactions",
        "qps": "interactions per unit time",
        "sharding": "differentiated instructional grouping",
        "memory bandwidth": "instructional content delivery velocity",
        "execution latency": "instructional feedback lag"
    }
}


def verify_and_enforce_domain_isolation(paper: Dict[str, Any], subject: str, topic: str) -> Dict[str, Any]:
    """
    Enforce strict domain isolation across all sections, abstract, title, and keywords.
    Ensures zero occurrences of CS / systems terms in non-CS subjects, and zero cross-subject
    jargon leakage. Replaces any stray terms with subject-appropriate authentic vocabulary.
    """
    if not paper or not isinstance(paper, dict):
        return paper

    resolved_sub = resolve_metric_subject(subject)
    if resolved_sub == "Computer Science" or resolved_sub == "Kannada":
        return paper

    blocklist = SUBJECT_BLOCKLISTS.get(resolved_sub, SUBJECT_BLOCKLISTS["Management"])
    synonyms = SUBJECT_SANITIZATION_SYNONYMS.get(resolved_sub, SUBJECT_SANITIZATION_SYNONYMS["Management"])

    topic_lower = topic.lower()
    active_blocklist = [t for t in blocklist if t not in topic_lower]

    def _clean_str(text: str) -> str:
        if not text:
            return ""
        cleaned = text
        for term in active_blocklist:
            pattern = re.compile(r'\b' + re.escape(term) + r'\b', re.IGNORECASE)
            if pattern.search(cleaned):
                replacement = synonyms.get(term.lower(), "methodological framework")
                cleaned = pattern.sub(replacement, cleaned)
        return cleaned

    # 1. Clean Abstract
    if "abstract" in paper and isinstance(paper["abstract"], str):
        paper["abstract"] = run_coherence_pass(_clean_str(paper["abstract"]))

    # 2. Clean Sections
    if "sections" in paper and isinstance(paper["sections"], list):
        for sec in paper["sections"]:
            if "heading" in sec:
                sec["heading"] = _clean_str(sec["heading"])
            if "paragraphs" in sec and isinstance(sec["paragraphs"], list):
                cleaned_paras = []
                for p in sec["paragraphs"]:
                    cleaned_p = run_coherence_pass(_clean_str(p))
                    cleaned_paras.append(cleaned_p)
                sec["paragraphs"] = cleaned_paras

    # 3. Clean Keywords
    if "keywords" in paper and isinstance(paper["keywords"], list):
        cleaned_kw = []
        for kw in paper["keywords"]:
            k_clean = _clean_str(kw)
            if k_clean and k_clean not in cleaned_kw:
                cleaned_kw.append(k_clean)
        paper["keywords"] = cleaned_kw

    # 4. Clean References
    if "references" in paper and isinstance(paper["references"], list):
        cleaned_refs = []
        for ref in paper["references"]:
            cleaned_refs.append(_clean_str(ref))
        paper["references"] = cleaned_refs

    return paper


# ================= 7. GENERATOR CLASS ================= #

class AcademicCFGGenerator:
    """
    Main SCIgen-style Generator orchestrating:
      1. ConceptPool creation per paper (holding invented model name, methodology, metric, baseline, dataset)
      2. Recursive CFG expansion of Title, Abstract, Sections I-VI (including Future Scope)
         using dedicated, completely isolated domain grammars.
      3. Non-duplicate IEEE reference generation (10 references) closely tied to title and Concept Pool
      4. Full IEEE structured JSON output with guaranteed entity persistence and strict domain isolation.
    """
    def __init__(self):
        self.kannada_cfg = CFG(KANNADA_GRAMMAR_RULES)
        self.domain_cfgs: Dict[str, CFG] = {
            subj: CFG(rules) for subj, rules in DOMAIN_GRAMMAR_REGISTRY.items()
        }

    def _get_cfg_for_subject(self, resolved_subject: str) -> CFG:
        """Retrieve the dedicated CFG engine for the resolved subject."""
        if resolved_subject in self.domain_cfgs:
            return self.domain_cfgs[resolved_subject]
        return self.domain_cfgs.get("Management", CFG(MANAGEMENT_GRAMMAR_RULES))

    def generate_clean_title(self, pool: ConceptPool) -> str:
        """
        Generate a clean, topic-anchored academic title without invented system names
        or mashed sub-concepts. Validates <= 20 words and <= 1 colon.
        """
        if pool["resolved_subject"] == "Kannada":
            for _ in range(5):
                raw = self.kannada_cfg.expand("TITLE", pool)
                clean = run_coherence_pass(raw)
                clean = re.sub(r'\s*:\s*', ': ', clean)
                clean = re.sub(r':+', ':', clean)
                if len(clean.split()) <= 20 and clean.count(':') <= 1 and len(clean) > 5:
                    return clean
            return f"{pool['topic']}: ಒಂದು ಸಾಹಿತ್ಯಿಕ ಹಾಗೂ ಸೈದ್ಧಾಂತಿಕ ವಿಶ್ಲೇಷಣೆ"

        cfg = self._get_cfg_for_subject(pool["resolved_subject"])
        for _ in range(10):
            raw = cfg.expand("TITLE", pool)
            clean = run_coherence_pass(raw)
            clean = re.sub(r'\s*:\s*', ': ', clean)
            clean = re.sub(r':+', ':', clean)
            words = clean.split()
            colon_count = clean.count(':')
            if len(words) <= 20 and colon_count <= 1 and len(clean) > 10:
                return clean

        topic_title = pool.get("topic_title", pool["topic"])
        return f"{topic_title}: A Systematic Empirical Investigation and Evaluation"

    def generate_references(self, pool: ConceptPool, count: int = 10) -> List[str]:
        """
        Generate non-duplicate, strictly formatted IEEE citations (default 10) using fake author grammar rules
        and concept-recombining titles where at least 3-4 references closely echo key terms from the paper's title.
        """
        if pool["resolved_subject"] == "Kannada":
            scholar_pool = list(KANNADA_SCHOLARS)
            random.shuffle(scholar_pool)
            t_list = [pool["topic"], pool["t0"], pool["t1"], pool["topic"], pool["t2"], pool["t4"], pool["topic"], pool["t5"], pool["t0"], pool["t1"]]
            refs = []
            used_kannada_titles = set()
            k_journals = DOMAIN_TERMINAL_BANKS["Kannada"]["journals"]
            
            for i in range(count):
                sc = scholar_pool[i % len(scholar_pool)]
                t_item = t_list[i % len(t_list)]
                title_suffix = random.choice([
                    "ಕುರಿತ ಸಾಹಿತ್ಯಿಕ ವಿಮರ್ಶೆ ಮತ್ತು ಸಂಶೋಧನೆ",
                    "ಅಧ್ಯಯನ ಮತ್ತು ಸಮಕಾಲೀನ ಪ್ರಸ್ತುತತೆ",
                    "ತೌಲನಿಕ ವಿಶ್ಲೇಷಣೆ ಮತ್ತು ಸೈದ್ಧಾಂತಿಕ ಪರಿಪ್ರೇಕ್ಷ್ಯ",
                    "ಸಾಮಾಜಿಕ ಹಾಗೂ ಸಾಂಸ್ಕೃತಿಕ ಆಯಾಮಗಳ ಅಧ್ಯಯನ",
                    "ಮೌಲ್ಯಮಾಪನ ಮತ್ತು ವಿಮರ್ಶಾತ್ಮಕ ನೆಲೆಗಳು",
                    "ಸೈದ್ಧಾಂತಿಕ ಚೌಕಟ್ಟು ಮತ್ತು ಸಮಗ್ರ ಅಧ್ಯಯನ",
                    "ಕಾವ್ಯಮೀಮಾಂಸೆ ಮತ್ತು ಭಾಷಿಕ ವಿನ್ಯಾಸ"
                ])
                ref_title = f"{t_item} {title_suffix}"
                if ref_title in used_kannada_titles:
                    ref_title = f"{t_item} ಕುರಿತ ವಿಶೇಷ ಸಂಶೋಧನಾ ಅಧ್ಯಯನ ({i+1})"
                used_kannada_titles.add(ref_title)
                
                j_name = k_journals[i % len(k_journals)]
                year = random.choice([2021, 2022, 2023, 2024])
                vol = random.randint(12, 45)
                no = random.randint(1, 6)
                pp_start = random.randint(100, 450)
                pp_end = pp_start + random.randint(12, 28)
                refs.append(f"[{i+1}] {sc}, \"{ref_title},\" {j_name}, ಸಂಪುಟ {vol}, ಸಂಚಿಕೆ {no}, ಪುಟಗಳು {pp_start}–{pp_end}, {year}.")
            return refs

        journals = pool["journal_list"]
        refs = []
        used_titles = set()
        used_authors = set()
        
        initials_pool = list(GLOBAL_FIRST_INITIALS)
        surnames_pool = list(GLOBAL_SURNAMES)
        random.shuffle(initials_pool)
        random.shuffle(surnames_pool)
        
        auth_idx = 0
        sur_idx = 0
        cfg = self._get_cfg_for_subject(pool["resolved_subject"])
        
        for i in range(1, count + 1):
            num_authors = random.choice([1, 2, 3])
            authors = []
            chosen_surnames = set()
            
            for _ in range(num_authors):
                attempts = 0
                while attempts < 15:
                    init = initials_pool[auth_idx % len(initials_pool)]
                    auth_idx += 1
                    sur = surnames_pool[sur_idx % len(surnames_pool)]
                    sur_idx += 1
                    if sur not in chosen_surnames:
                        chosen_surnames.add(sur)
                        authors.append(f"{init} {sur}")
                        break
                    attempts += 1
                if len(authors) < _ + 1:
                    authors.append(f"{initials_pool[auth_idx % len(initials_pool)]} {surnames_pool[sur_idx % len(surnames_pool)]}")
                    auth_idx += 1
                    sur_idx += 1
            
            if len(authors) == 1:
                auth_str = authors[0]
            elif len(authors) == 2:
                auth_str = f"{authors[0]} and {authors[1]}"
            else:
                auth_str = f"{authors[0]}, {authors[1]}, and {authors[2]}"
            
            if auth_str in used_authors:
                auth_str = f"{initials_pool[(auth_idx + 7) % len(initials_pool)]} {surnames_pool[(sur_idx + 13) % len(surnames_pool)]} and {authors[0]}"
            used_authors.add(auth_str)

            ref_title = ""
            if i in (1, 3, 6, 9):
                title_echo_options = [
                    f"Advances in {pool['topic_title']}: A Systematic Empirical Review",
                    f"Theoretical Foundations of {pool['topic_title']} in Modern {pool['subject']}",
                    f"Empirical Modeling and Performance Analysis for {pool['topic_title']}",
                    f"Current Paradigms and Emerging Challenges in {pool['topic_title']}",
                    f"Comparative Evaluation and Benchmark Protocols for {pool['title_echo_1']}",
                    f"Methodological Principles and Resilience in {pool['title_echo_2']}"
                ]
                for cand in title_echo_options:
                    if cand not in used_titles:
                        ref_title = cand
                        used_titles.add(ref_title)
                        break

            if not ref_title:
                for _ in range(15):
                    candidate_title = run_coherence_pass(cfg.expand("FAKE_PAPER_TITLE", pool))
                    candidate_title = re.sub(r'[\"\']', '', candidate_title).strip()
                    if candidate_title not in used_titles and len(candidate_title) > 10:
                        ref_title = candidate_title
                        used_titles.add(ref_title)
                        break
                    
            if not ref_title:
                t_term = pool[f"t{i % 6}_cap"]
                ref_title = f"Empirical Perspectives and Methodological Foundations in {t_term}"
                used_titles.add(ref_title)

            journal = journals[i % len(journals)]
            vol = random.randint(15, 68)
            no = random.randint(1, 12)
            pp_start = random.randint(100, 5800)
            pp_end = pp_start + random.randint(10, 25)
            year = random.choice([2021, 2022, 2023, 2024])

            formatted_ref = f"[{i}] {auth_str}, \"{ref_title},\" {journal}, vol. {vol}, no. {no}, pp. {pp_start}–{pp_end}, {year}."
            refs.append(formatted_ref)

        return refs

    def generate_english_paper_cfg(self, author1: str, author2: str, subject: str, topic: str, topic_terms: List[str], stage_names: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Generate complete IEEE research paper (~5 pages, 6 sections) using dedicated domain CFG engine.
        Guarantees strict domain isolation with zero cross-subject leakage.
        """
        pool = ConceptPool.create(subject, topic, topic_terms)
        resolved_subject = pool["resolved_subject"]
        cfg = self._get_cfg_for_subject(resolved_subject)

        # 1. Title
        title = self.generate_clean_title(pool)

        # 2. Abstract (6-8 sentences)
        abstract_raw = cfg.expand("ABSTRACT", pool)
        abstract = run_coherence_pass(abstract_raw)

        # 3. Section I: Introduction (4 paragraphs)
        intro_p1 = run_coherence_pass(cfg.expand("INTRO_P1", pool))
        intro_p2 = run_coherence_pass(cfg.expand("INTRO_P2", pool))
        intro_p3 = run_coherence_pass(cfg.expand("INTRO_P3", pool))
        intro_p4 = run_coherence_pass(cfg.expand("INTRO_P4", pool))

        # 4. Section II: Related Work (3 paragraphs)
        lit_p1 = run_coherence_pass(cfg.expand("LIT_P1", pool))
        lit_p2 = run_coherence_pass(cfg.expand("LIT_P2", pool))
        lit_p3 = run_coherence_pass(cfg.expand("LIT_P3", pool))

        # 5. Section III: Methodology (4 labeled subsections)
        method_p1 = run_coherence_pass(cfg.expand("METHOD_P1", pool))
        method_p2 = run_coherence_pass(cfg.expand("METHOD_P2", pool))
        method_p3 = run_coherence_pass(cfg.expand("METHOD_P3", pool))
        method_p4 = run_coherence_pass(cfg.expand("METHOD_P4", pool))

        # 6. Section IV: Results and Discussion (4 labeled subsections)
        results_p1 = run_coherence_pass(cfg.expand("RESULTS_P1", pool))
        results_p2 = run_coherence_pass(cfg.expand("RESULTS_P2", pool))
        results_p3 = run_coherence_pass(cfg.expand("RESULTS_P3", pool))
        results_p4 = run_coherence_pass(cfg.expand("RESULTS_P4", pool))

        # 7. Section V: Conclusion (2 paragraphs)
        concl_p1 = run_coherence_pass(cfg.expand("CONCL_P1", pool))
        concl_p2 = run_coherence_pass(cfg.expand("CONCL_P2", pool))

        # 8. Section VI: Future Scope (2 paragraphs)
        future_p1 = run_coherence_pass(cfg.expand("FUTURE_P1", pool))
        future_p2 = run_coherence_pass(cfg.expand("FUTURE_P2", pool))

        # 9. 10 IEEE References
        references = self.generate_references(pool, count=10)

        author_list = [
            {
                "name": author1,
                "affiliation": f"Department of {subject}, Advanced Institute of Academic Research",
                "city_country": "Bangalore, India",
                "email": f"{re.sub(r'[^a-zA-Z0-9]', '', author1).lower() or 'author1'}@research.edu"
            }
        ]
        if author2 and author2.strip():
            author_list.append({
                "name": author2,
                "affiliation": f"Department of {subject}, National Center for Scientific Studies",
                "city_country": "New Delhi, India",
                "email": f"{re.sub(r'[^a-zA-Z0-9]', '', author2).lower() or 'author2'}@institute.ac.in"
            })

        keywords = [
            subject,
            pool["t0_cap"],
            pool["t1_cap"],
            pool["system_name"],
            pool["t2_cap"],
            pool["t4_cap"],
            "IEEE Standards"
        ]

        sections = [
            {
                "number": "I",
                "heading": "INTRODUCTION",
                "paragraphs": [intro_p1, intro_p2, intro_p3, intro_p4]
            },
            {
                "number": "II",
                "heading": "RELATED WORK / LITERATURE SURVEY",
                "paragraphs": [lit_p1, lit_p2, lit_p3]
            },
            {
                "number": "III",
                "heading": "PROPOSED METHODOLOGY" if resolved_subject == "Computer Science" else "RESEARCH METHODOLOGY AND DESIGN",
                "paragraphs": [method_p1, method_p2, method_p3, method_p4]
            },
            {
                "number": "IV",
                "heading": "RESULTS AND DISCUSSION",
                "paragraphs": [results_p1, results_p2, results_p3, results_p4]
            },
            {
                "number": "V",
                "heading": "CONCLUSION",
                "paragraphs": [concl_p1, concl_p2]
            },
            {
                "number": "VI",
                "heading": "FUTURE SCOPE",
                "paragraphs": [future_p1, future_p2]
            }
        ]

        paper = {
            "title": title,
            "abstract": abstract,
            "authors": author_list,
            "keywords": keywords,
            "sections": sections,
            "references": references,
            "concept_pool": pool.to_dict()
        }

        # Enforce strict domain isolation & blocklist sanitization
        sanitized_paper = verify_and_enforce_domain_isolation(paper, resolved_subject, topic)

        # Attach conditional visual if applicable
        try:
            from visual_service import attach_visual_to_paper
            sanitized_paper = attach_visual_to_paper(sanitized_paper, subject=resolved_subject, topic=topic)
        except Exception as e:
            pass

        return sanitized_paper

    def generate_kannada_paper_cfg(self, author1: str, author2: str, subject: str, topic: str, topic_terms: List[str]) -> Dict[str, Any]:
        """
        Generate complete Kannada IEEE research paper (~5 pages, 6 sections) using Kannada CFG.
        """
        pool = ConceptPool.create(subject, topic, topic_terms)

        title = self.generate_clean_title(pool)
        abstract = run_coherence_pass(self.kannada_cfg.expand("ABSTRACT", pool))

        intro_p1 = run_coherence_pass(self.kannada_cfg.expand("INTRO_P1", pool))
        intro_p2 = run_coherence_pass(self.kannada_cfg.expand("INTRO_P2", pool))
        intro_p3 = run_coherence_pass(self.kannada_cfg.expand("INTRO_P3", pool))
        intro_p4 = run_coherence_pass(self.kannada_cfg.expand("INTRO_P4", pool))

        lit_p1 = run_coherence_pass(self.kannada_cfg.expand("LIT_P1", pool))
        lit_p2 = run_coherence_pass(self.kannada_cfg.expand("LIT_P2", pool))
        lit_p3 = run_coherence_pass(self.kannada_cfg.expand("LIT_P3", pool))

        method_p1 = run_coherence_pass(self.kannada_cfg.expand("METHOD_P1", pool))
        method_p2 = run_coherence_pass(self.kannada_cfg.expand("METHOD_P2", pool))
        method_p3 = run_coherence_pass(self.kannada_cfg.expand("METHOD_P3", pool))
        method_p4 = run_coherence_pass(self.kannada_cfg.expand("METHOD_P4", pool))

        results_p1 = run_coherence_pass(self.kannada_cfg.expand("RESULTS_P1", pool))
        results_p2 = run_coherence_pass(self.kannada_cfg.expand("RESULTS_P2", pool))
        results_p3 = run_coherence_pass(self.kannada_cfg.expand("RESULTS_P3", pool))
        results_p4 = run_coherence_pass(self.kannada_cfg.expand("RESULTS_P4", pool))

        concl_p1 = run_coherence_pass(self.kannada_cfg.expand("CONCL_P1", pool))
        concl_p2 = run_coherence_pass(self.kannada_cfg.expand("CONCL_P2", pool))

        future_p1 = run_coherence_pass(self.kannada_cfg.expand("FUTURE_P1", pool))
        future_p2 = run_coherence_pass(self.kannada_cfg.expand("FUTURE_P2", pool))

        references = self.generate_references(pool, count=10)

        author_list = [
            {
                "name": author1,
                "affiliation": "ಕನ್ನಡ ಅಧ್ಯಯನ ಪೀಠ, ಸಂಶೋಧನಾ ವಿಭಾಗ",
                "city_country": "ಬೆಂಗಳೂರು, ಭಾರತ",
                "email": f"{re.sub(r'[^a-zA-Z0-9]', '', author1).lower() or 'author1'}@kannada.edu"
            }
        ]
        if author2 and author2.strip():
            author_list.append({
                "name": author2,
                "affiliation": "ಮಾನವಿಕ ಮತ್ತು ಸಮಾಜ ವಿಜ್ಞಾನ ಅಧ್ಯಯನ ಸಂಸ್ಥೆ",
                "city_country": "ಮೈಸೂರು, ಭಾರತ",
                "email": f"{re.sub(r'[^a-zA-Z0-9]', '', author2).lower() or 'author2'}@mysore.edu"
            })

        keywords = [topic[:30], pool["t0"], pool["t1"], pool["system_name"], pool["t2"], "ಕನ್ನಡ ಲಿಪಿ", "IEEE ಸಂಶೋಧನೆ"]

        sections = [
            {
                "number": "I",
                "heading": "ಪೀಠಿಕೆ (Introduction)",
                "paragraphs": [intro_p1, intro_p2, intro_p3, intro_p4]
            },
            {
                "number": "II",
                "heading": "ಸಾಹಿತ್ಯ ಸಮೀಕ್ಷೆ ಮತ್ತು ಸಂಬಂಧಿತ ಕಾರ್ಯಗಳು (Literature Survey)",
                "paragraphs": [lit_p1, lit_p2, lit_p3]
            },
            {
                "number": "III",
                "heading": "ಪ್ರಸ್ತಾವಿತ ವಿಧಾನ ಮತ್ತು ವಿಶ್ಲೇಷಣಾ ಚೌಕಟ್ಟು (Proposed Methodology)",
                "paragraphs": [method_p1, method_p2, method_p3, method_p4]
            },
            {
                "number": "IV",
                "heading": "ಫಲಿತಾಂಶಗಳು ಮತ್ತು ಚರ್ಚೆ (Results and Discussion)",
                "paragraphs": [results_p1, results_p2, results_p3, results_p4]
            },
            {
                "number": "V",
                "heading": "ಉಪಸಂಹಾರ (Conclusion)",
                "paragraphs": [concl_p1, concl_p2]
            },
            {
                "number": "VI",
                "heading": "ಭವಿಷ್ಯದ ಕಾರ್ಯವ್ಯಾಪ್ತಿ ಮತ್ತು ಸಂಶೋಧನಾ ಸಾಧ್ಯತೆಗಳು (Future Scope)",
                "paragraphs": [future_p1, future_p2]
            }
        ]

        return {
            "title": title,
            "abstract": abstract,
            "authors": author_list,
            "keywords": keywords,
            "sections": sections,
            "references": references,
            "concept_pool": pool.to_dict()
        }

# Global singleton generator instance
cfg_generator = AcademicCFGGenerator()
