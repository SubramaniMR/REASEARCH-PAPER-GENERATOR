import os
import json
import re
import time
import logging
import requests
from dotenv import load_dotenv
from cfg_engine import cfg_generator
from visual_service import attach_visual_to_paper
from citation_service import fetch_real_references, format_ieee_reference

# Load environment variables
load_dotenv()

# Configure logging for LLM service
logger = logging.getLogger("researchgenie.llm_service")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] [LLM Service] %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

# ================= SUBJECTS CATALOG ================= #

SUBJECTS_CATALOG = [
    {
        "id": "computer_science",
        "name": "Computer Science",
        "placeholder": "e.g., Quantum-Resistant Cryptography in Distributed Cloud Systems",
        "suggested_topics": [
            "Quantum-Resistant Cryptography in Distributed Cloud Systems",
            "Transformer Architecture Optimization for Edge AI Computing",
            "Zero-Trust Security Protocols for Autonomous Connected Vehicles",
            "Scalable Consensus Mechanisms in High-Throughput Blockchains"
        ]
    },
    {
        "id": "management",
        "name": "Management",
        "placeholder": "e.g., Agile Supply Chain Resilience and AI-Driven Forecasting",
        "suggested_topics": [
            "Agile Supply Chain Resilience and AI-Driven Forecasting",
            "Digital Transformation and Organizational Culture Adaptation",
            "Impact of Remote Work Models on Knowledge Management and Retention",
            "Strategic Corporate Governance in ESG-Driven Global Markets"
        ]
    },
    {
        "id": "social_science",
        "name": "Social Science",
        "placeholder": "e.g., Impact of Algorithmic Social Media on Urban Youth Engagement",
        "suggested_topics": [
            "Impact of Algorithmic Social Media on Urban Youth Engagement",
            "Socio-Economic Disparities in Post-Industrial Digital Economies",
            "Community-Driven Urban Renewal and Social Cohesion Dynamics",
            "Cross-Cultural Discourse and Media Framing of Climate Migration"
        ]
    },
    {
        "id": "kannada",
        "name": "Kannada",
        "placeholder": "e.g., ಕನ್ನಡ ಸಾಹಿತ್ಯದಲ್ಲಿ ವಚನ ಚಳವಳಿಯ ಸಾಮಾಜಿಕ ಹಾಗೂ ಸಾಂಸ್ಕೃತಿಕ ಪ್ರಭಾವ",
        "suggested_topics": [
            "ಕನ್ನಡ ಸಾಹಿತ್ಯದಲ್ಲಿ ವಚನ ಚಳವಳಿಯ ಸಾಮಾಜಿಕ ಹಾಗೂ ಸಾಂಸ್ಕೃತಿಕ ಪ್ರಭಾವ",
            "ಹಳೆಗನ್ನಡ ಮತ್ತು ನಡುಗನ್ನಡ ಕಾವ್ಯಗಳಲ್ಲಿ ಪ್ರಕೃತಿ ಮತ್ತು ಮಾನವ ಸಂಬಂಧ",
            "ಡಿಜಿಟಲ್ ಯುಗದಲ್ಲಿ ಕನ್ನಡ ಭಾಷಾ ತಂತ್ರಜ್ಞಾನ ಮತ್ತು ನೈಸರ್ಗಿಕ ಭಾಷಾ ಸಂಸ್ಕರಣೆ (NLP)",
            "ಕುವೆಂಪು ರವರ ವಿಶ್ವಮಾನವ ಸಂದೇಶ: ಆಧುನಿಕ ಸಮಾಜಕ್ಕೆ ಪ್ರಸ್ತುತತೆ"
        ]
    },
    {
        "id": "commerce",
        "name": "Commerce",
        "placeholder": "e.g., Algorithmic Trading Systems and Market Volatility in FinTech",
        "suggested_topics": [
            "Algorithmic Trading Systems and Market Volatility in FinTech",
            "Cross-Border Digital Payment Gateways and Fraud Mitigation",
            "Consumer Purchase Intent in Live Stream Social Commerce",
            "Adoption of Central Bank Digital Currencies (CBDC) in Emerging Markets"
        ]
    },
    {
        "id": "psychology",
        "name": "Psychology",
        "placeholder": "e.g., Cognitive Behavioral Interventions for Digital Burnout in Tech Workers",
        "suggested_topics": [
            "Cognitive Behavioral Interventions for Digital Burnout in Tech Workers",
            "Neural Correlates of Working Memory Under Chronic Sleep Deprivation",
            "Emotional Regulation Mechanisms in Generative AI Human Interaction",
            "Psychological Determinants of Risk Perception in Cyber Environments"
        ]
    },
    {
        "id": "environmental_science",
        "name": "Environmental Science",
        "placeholder": "e.g., Microplastic Biodegradation Pathways in Marine Microbial Ecosystems",
        "suggested_topics": [
            "Microplastic Biodegradation Pathways in Marine Microbial Ecosystems",
            "Urban Heat Island Mitigation Through Biophilic Architecture",
            "Assessing Carbon Sequestration Efficacy in Restored Mangrove Wetlands",
            "Lifecycle Environmental Assessment of Next-Gen Solid-State Batteries"
        ]
    },
    {
        "id": "economics",
        "name": "Economics",
        "placeholder": "e.g., Monetary Policy Transmission Channels in De-dollarizing Economies",
        "suggested_topics": [
            "Monetary Policy Transmission Channels in De-dollarizing Economies",
            "Labor Market Reallocation Dynamics Under Automation and Generative AI",
            "Fiscal Multipliers in Public Infrastructure Investments Across OECD",
            "Decentralized Finance (DeFi) Lending Rates vs Traditional Credit Spreads"
        ]
    }
]

# Canonical name mapper for subjects
SUBJECT_CANONICAL_MAP = {
    "computer science": "Computer Science",
    "computer_science": "Computer Science",
    "cs": "Computer Science",
    "management": "Management",
    "business management": "Management",
    "social science": "Social Science",
    "social_science": "Social Science",
    "sociology": "Social Science",
    "kannada": "Kannada",
    "commerce": "Commerce",
    "psychology": "Psychology",
    "environmental science": "Environmental Science",
    "environmental_science": "Environmental Science",
    "economics": "Economics"
}

def normalize_subject_name(subject: str) -> str:
    """Normalize input subject string to canonical catalog name."""
    if not subject:
        return "Computer Science"
    sub_clean = subject.strip().lower()
    return SUBJECT_CANONICAL_MAP.get(sub_clean, subject.strip().title())

# ================= DOMAIN CONCEPTS ONTOLOGY ================= #

# ---------------------------------------------------------------------------
# PLAUSIBLE DOMAIN BIGRAM WHITELIST
# Any two-word extracted term must have at least one of its words appear in
# this set alongside the other word (or both words appear here). This prevents
# nonsense like "artificial optimization" or "intelligence education".
# ---------------------------------------------------------------------------
PLAUSIBLE_DOMAIN_BIGRAMS = {
    # CS / AI / ML
    "neural", "network", "deep", "learning", "machine", "artificial", "intelligence",
    "reinforcement", "convolutional", "recurrent", "attention", "transformer",
    "generative", "adversarial", "federated", "transfer", "optimization", "training",
    "inference", "classification", "regression", "clustering", "detection", "recognition",
    "segmentation", "embedding", "tokenization", "quantization", "pruning", "distillation",
    "edge", "cloud", "distributed", "parallel", "latency", "throughput", "bandwidth",
    "pipeline", "orchestration", "containerization", "microservices", "serverless",
    "blockchain", "cryptographic", "quantum", "cybersecurity", "encryption", "intrusion",
    "anomaly", "vulnerability", "firewall", "authentication", "authorization",
    "fog", "allocation", "scheduling", "heterogeneous", "workload",
    "compute", "algorithm", "algorithmic", "heuristic", "computational", "complexity",
    # Education / EdTech
    "adaptive", "personalized", "tutoring", "curriculum", "assessment", "engagement",
    "outcomes", "performance", "prediction", "analytics", "gamification", "blended",
    "e-learning", "pedagogical", "formative", "summative", "scaffolding", "competency",
    "literacy", "instructional", "collaborative", "self-regulated", "metacognitive",
    "learning", "student", "learner", "educational", "classroom", "dropout",
    "intelligent", "knowledge", "tracing", "retention", "motivation", "feedback",
    "mastery", "skill", "digital", "online", "virtual",
    # Psychology / Cognitive
    "cognitive", "behavioral", "emotional", "mental", "stress", "anxiety", "burnout",
    "wellbeing", "mindfulness", "therapy", "intervention", "psychometric", "clinical",
    # Management / Business
    "strategic", "organizational", "supply", "chain", "agile", "innovation", "leadership",
    "governance", "sustainability", "stakeholder", "enterprise", "transformation",
    "resilience", "disruption", "operational", "performance",
    # Economics / Finance
    "monetary", "fiscal", "inflation", "macroeconomic", "microeconomic", "market",
    "financial", "investment", "portfolio", "credit", "liquidity", "sovereign", "gdp",
    # Social Science
    "social", "community", "civic", "democratic", "inequality", "marginalization",
    "participation", "cohesion", "mobility", "displacement", "policy",
    # Environmental
    "carbon", "emission", "sequestration", "biodiversity", "climate", "ecological",
    "remediation", "bioremediation", "lifecycle", "renewable", "pollution",
    # Healthcare
    "clinical", "diagnosis", "prognosis", "patient", "healthcare", "medical", "imaging",
    "drug", "pharmaceutical", "epidemiological", "genomic", "biomarker", "telemedicine",
    # Robotics / IoT
    "robotic", "autonomous", "sensor", "actuator", "localization", "navigation", "slam",
    "iot", "embedded", "real-time", "control", "haptic", "perception",
}


def _is_plausible_term(term: str) -> bool:
    """
    Return True only if the term is a genuine domain concept.

    Rules:
      - 1-word term: must be >4 chars (single substantive word).
      - 2-word term: BOTH words must be recognised domain keywords.
        (This is the critical gate: prevents 'artificial optimization',
         'intelligence education', 'education optimization', etc.)
      - 3+-word term: at least 2 words must be recognised domain keywords.
    """
    words = term.lower().split()
    if len(words) == 0:
        return False
    if len(words) == 1:
        return len(words[0]) > 4
    if len(words) == 2:
        # Both words must be domain keywords for a 2-word term to be accepted
        return all(w in PLAUSIBLE_DOMAIN_BIGRAMS for w in words)
    # For 3+ word terms, at least 2 words must be domain keywords
    domain_count = sum(1 for w in words if w in PLAUSIBLE_DOMAIN_BIGRAMS)
    return domain_count >= 2


def _extract_noun_phrases_from_topic(topic: str, max_phrases: int = 6) -> list:
    """
    Extract genuine noun-phrase concepts directly from the topic string.

    Strategy:
      1. Split topic into "chunks" separated by stop words (so spans never
         cross a stop word — e.g. 'AI in Education' becomes ['AI'] and
         ['Education'], not 'AI Education').
      2. Within each chunk emit contiguous 2-word and 3-word spans.
      3. Apply _is_plausible_term() guard on every span.
      4. Fall back to long single content words only if they are domain keywords.
    This NEVER grafts a generic suffix onto an unrelated word.
    """
    stop_words = {
        'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from',
        'has', 'in', 'is', 'it', 'its', 'of', 'on', 'that', 'the', 'to',
        'was', 'were', 'will', 'with', 'using', 'via', 'based', 'towards',
        'toward', 'into', 'over', 'under', 'through', 'between', 'among',
        'across', 'within', 'about', 'against', 'during', 'before',
        'after', 'above', 'below', 'up', 'down', 'out', 'off'
    }
    # Tokenise preserving hyphens (e.g. "e-learning", "real-time")
    raw_tokens = re.findall(r'[a-zA-Z][a-zA-Z0-9\-]*', topic)

    # Build chunks separated by stop words
    chunks = []  # list of lists of content tokens
    current_chunk = []
    for tok in raw_tokens:
        if tok.lower() in stop_words:
            if current_chunk:
                chunks.append(current_chunk)
            current_chunk = []
        elif len(tok) > 2:
            current_chunk.append(tok)
    if current_chunk:
        chunks.append(current_chunk)

    phrases = []
    seen = set()

    # Emit contiguous 2- and 3-word spans only within the same chunk
    for chunk in chunks:
        for i in range(len(chunk)):
            for length in (3, 2):  # prefer longer spans first
                if i + length <= len(chunk):
                    phrase = " ".join(chunk[i:i + length]).lower()
                    if phrase not in seen and _is_plausible_term(phrase):
                        phrases.append(phrase)
                        seen.add(phrase)

    # Single-word fallback: only include if the word is itself a domain keyword
    # and is at least 7 chars long to exclude short ambiguous words
    for chunk in chunks:
        for tok in chunk:
            single = tok.lower()
            if single not in seen and len(single) >= 7 and single in PLAUSIBLE_DOMAIN_BIGRAMS:
                phrases.append(single)
                seen.add(single)

    return phrases[:max_phrases]


DOMAIN_CONCEPTS_MAP = {
    # Computer Science subdomains
    "transformer": [
        "multi-head self-attention", "post-training INT8 quantization", "structured head pruning",
        "on-device edge inference latency", "knowledge distillation", "FLOPs reduction",
        "TensorRT / ONNX Runtime compilation", "memory bandwidth footprint"
    ],
    "edge ai": [
        "on-device edge inference", "model weight pruning", "quantization-aware training (QAT)",
        "thermal and power throttling", "edge accelerator deployment (NPU/TPU)", "latency-accuracy trade-off",
        "memory-bound kernel fusion"
    ],
    "cryptography": [
        "lattice-based cryptography", "quantum key distribution (QKD)", "Shor's algorithm resilience",
        "NIST post-quantum standards (CRYSTALS-Kyber/Dilithium)", "key encapsulation mechanisms (KEM)",
        "ciphertext overhead", "decryption throughput"
    ],
    "quantum": [
        "qubit decoherence", "quantum gate fidelity", "quantum error correction (QEC)",
        "variational quantum eigensolver", "quantum circuit depth", "superposition state fidelity"
    ],
    "blockchain": [
        "Byzantine fault tolerant consensus", "transaction throughput (TPS)", "state sharding",
        "smart contract gas optimization", "zero-knowledge proofs (zk-SNARKs)", "mempool propagation latency"
    ],
    "zero-trust": [
        "continuous identity verification", "micro-segmentation protocols", "least-privilege access telemetry",
        "CAN bus intrusion detection (IDS)", "V2X secure communication", "ephemeral cryptographic tokens"
    ],
    "cloud": [
        "microservices orchestration", "serverless cold start mitigation", "distributed state synchronization",
        "multi-tenant workload isolation", "dynamic elasticity scaling", "service mesh sidecar proxies"
    ],

    # Psychology subdomains
    "burnout": [
        "Maslach Burnout Inventory (MBI)", "sympathetic nervous system arousal", "cortisol diurnal rhythm",
        "technostress cognitive appraisal", "work-life boundary permeability", "mindfulness-based stress reduction (MBSR)"
    ],
    "working memory": [
        "dorsolateral prefrontal cortex", "N-back cognitive task performance", "theta-band EEG synchronization",
        "attentional lapse frequency", "cognitive load theory", "executive function depletion"
    ],
    "emotional regulation": [
        "cognitive reappraisal strategies", "affective valence metrics", "galvanic skin response (GSR)",
        "fronto-amygdala neural connectivity", "subjective well-being inventories", "perceived stress scale (PSS-10)"
    ],
    "cognitive behavioral": [
        "cognitive behavioral therapy (CBT) protocols", "maladaptive cognitive restructuring",
        "behavioral activation schedules", "psychometric scale reliability (Cronbach's alpha)",
        "randomized controlled trial (RCT) protocol", "longitudinal symptom reduction"
    ],
    "anxiety": [
        "Beck Anxiety Inventory (BAI)", "generalized anxiety scale (GAD-7)", "autonomic reactivity",
        "exposure therapy response", "attentional bias modification", "affective dysregulation"
    ],
    "sleep deprivation": [
        "polysomnographic sleep architecture", "psychomotor vigilance test (PVT)", "circadian phase disruption",
        "prefrontal cortical hypometabolism", "slow-wave sleep attenuation"
    ],

    # Management subdomains
    "supply chain": [
        "bullwhip effect attenuation", "vendor-managed inventory (VMI)", "supply chain disruption risk index",
        "dynamic lead time forecasting", "multi-echelon inventory optimization", "supplier resilience scoring"
    ],
    "digital transformation": [
        "enterprise agility frameworks", "change management resistance index", "legacy system decommissioning",
        "cross-functional collaboration pods", "organizational digital maturity model", "strategic capability reallocation"
    ],
    "remote work": [
        "asynchronous knowledge retention", "organizational social capital", "virtual team psychological safety",
        "employee attrition hazard modeling", "workplace engagement indices", "hybrid communication protocols"
    ],
    "governance": [
        "ESG disclosure compliance", "stakeholder value alignment", "fiduciary risk oversight",
        "board diversity metrics", "corporate sustainability reporting directive", "reputational capital preservation"
    ],
    "leadership": [
        "transformational leadership behavior", "distributed decision-making autonomy", "organizational commitment",
        "employee empowerment metrics", "cross-hierarchical communication bandwidth"
    ],

    # Commerce subdomains
    "trading": [
        "order-book market microstructure", "high-frequency execution algorithms", "volatility surface calibration",
        "bid-ask spread slippage", "market liquidity impact", "backtesting Sharpe ratio"
    ],
    "fintech": [
        "cross-border clearing protocols", "tokenized asset settlement", "neural fraud detection models",
        "open banking API interoperability", "AML/KYC automated compliance auditing"
    ],
    "cbdc": [
        "two-tier retail CBDC architecture", "offline transaction cryptographic auditability",
        "monetary disintermediation risk", "programmable smart ledger settlement", "sovereign currency liquidity"
    ],
    "commerce": [
        "consumer purchase intent modeling", "live-stream engagement metrics", "conversion funnel optimization",
        "omnichannel customer lifetime value", "perceived risk and trust dynamics"
    ],
    "payment": [
        "multi-rail payment settlement", "chargeback rate mitigation", "zero-knowledge authentication",
        "liquidity routing optimization", "transaction latency reduction"
    ],

    # Social Science subdomains
    "social media": [
        "algorithmic feed recommendation", "echo chamber polarization dynamics", "parasocial interaction indices",
        "digital civic participation", "online misinformation diffusion", "youth psychological well-being"
    ],
    "disparities": [
        "socio-economic stratification", "digital divide accessibility metrics", "spatial income inequality",
        "intergenerational mobility indices", "marginalized community empowerment", "policy intervention equity"
    ],
    "urban renewal": [
        "participatory community planning", "neighborhood gentrification index", "social cohesion metrics",
        "public space accessibility", "urban spatial equity", "stakeholder deliberative forums"
    ],
    "climate migration": [
        "cross-border displacement governance", "environmental vulnerability mapping", "host community social integration",
        "media framing sentiment analysis", "resilience adaptation policies"
    ],
    "civic": [
        "participatory democratic governance", "grassroots community solidarity", "civic trust indices",
        "institutional responsiveness", "collective efficacy modeling"
    ],

    # Environmental Science subdomains
    "microplastic": [
        "polyethylene terephthalate (PET) depolymerization", "bacterial PETase enzymatic kinetics",
        "marine biofilm colonization", "spectroscopic FTIR quantification", "microbial metabolic pathway analysis"
    ],
    "heat island": [
        "surface albedo thermal reflectivity", "biophilic green wall evapotranspiration", "urban microclimate flux modeling",
        "computational fluid dynamics (CFD) airflow", "mean radiant temperature (MRT) mitigation"
    ],
    "mangrove": [
        "blue carbon sediment sequestration", "coastal wetland restoration ecology", "benthic fauna biodiversity indices",
        "salinity gradient biogeochemistry", "edaphic carbon stock flux"
    ],
    "battery": [
        "solid-state electrolyte ionic conductivity", "dendrite suppression mechanics", "lifecycle greenhouse gas abatement",
        "cradle-to-grave LCA boundary", "lithium-metal interface degradation"
    ],
    "carbon": [
        "biomass carbon flux quantification", "edaphic organic matter stabilization", "greenhouse gas inventory accounting",
        "trophic level carbon transfer", "ecological footprint assessment"
    ],

    # Economics subdomains
    "monetary policy": [
        "cross-border currency substitution", "de-dollarization reserve reallocation",
        "central bank interest rate pass-through", "foreign exchange swap lines", "capital flow volatility"
    ],
    "labor market": [
        "skill-biased technological displacement", "labor share of national income", "wage elasticity under automation",
        "occupational task routineness index", "frictional unemployment matching models"
    ],
    "fiscal": [
        "dynamic fiscal expenditure multipliers", "public debt sustainability frontiers", "counter-cyclical infrastructure stimulus",
        "DSGE macroeconomic simulation", "tax elasticity coefficients"
    ],
    "defi": [
        "automated market maker (AMM) invariant", "collateralized debt position (CDP) liquidation",
        "impermanent loss risk surface", "yield farming staking dynamics", "credit default spread comparison"
    ],
    "inflation": [
        "Phillips curve structural shifts", "consumer price index (CPI) expectation dynamics", "supply-side cost push shocks",
        "inflation targeting credibility", "nominal wage stickiness"
    ],

    # --- Education & EdTech subdomains ---
    "artificial intelligence in education": [
        "intelligent tutoring systems", "adaptive learning platforms",
        "automated assessment and grading", "personalized learning path generation",
        "learning analytics dashboards", "student performance prediction",
        "AI-driven curriculum design", "knowledge tracing models"
    ],
    "ai in education": [
        "intelligent tutoring systems", "adaptive learning platforms",
        "automated assessment and grading", "personalized learning path generation",
        "learning analytics dashboards", "student performance prediction",
        "AI-driven curriculum design", "knowledge tracing models"
    ],
    "e-learning": [
        "adaptive content recommendation", "learner engagement metrics",
        "formative assessment automation", "collaborative online learning",
        "self-regulated learning scaffolding", "gamification-based motivation",
        "dropout prediction and early intervention"
    ],
    "learning outcome": [
        "competency-based assessment frameworks", "bloom's taxonomy alignment",
        "summative and formative evaluation", "student engagement scoring",
        "instructional scaffolding", "metacognitive strategy support"
    ],
    "educational technology": [
        "learning management systems (LMS)", "virtual classroom engagement",
        "blended learning pedagogical design", "digital literacy frameworks",
        "technology acceptance models (TAM)", "collaborative online problem solving"
    ],
    "online learning": [
        "asynchronous learning engagement", "learner retention strategies",
        "collaborative discussion forum analytics", "peer assessment calibration",
        "digital equity and access barriers", "learning experience design"
    ],

    # --- Cybersecurity subdomains ---
    "cybersecurity": [
        "threat detection and anomaly scoring", "intrusion prevention systems (IPS)",
        "zero-trust network architecture", "encryption and key management protocols",
        "vulnerability assessment and penetration testing", "security information and event management (SIEM)"
    ],
    "intrusion detection": [
        "network traffic anomaly detection", "signature-based rule matching",
        "machine learning IDS classifiers", "false positive rate minimization",
        "deep packet inspection", "behavioral fingerprinting"
    ],
    "malware": [
        "static and dynamic binary analysis", "ransomware payload signatures",
        "sandbox behavioral execution", "polymorphic code detection",
        "adversarial malware evasion", "threat intelligence feeds"
    ],

    # --- NLP / Language subdomains ---
    "natural language processing": [
        "transformer-based language models", "named entity recognition (NER)",
        "sentiment and opinion mining", "machine translation quality estimation",
        "question answering retrieval", "text summarization evaluation",
        "coreference resolution"
    ],
    "text classification": [
        "pre-trained BERT fine-tuning", "multi-label classification",
        "feature importance via SHAP", "class imbalance handling (SMOTE)",
        "domain adaptation for low-resource settings"
    ],
    "large language model": [
        "instruction fine-tuning (RLHF)", "hallucination mitigation strategies",
        "retrieval-augmented generation (RAG)", "prompt engineering design",
        "context window management", "parameter-efficient fine-tuning (LoRA/QLoRA)"
    ],

    # --- Healthcare / Medical AI ---
    "medical imaging": [
        "convolutional neural network segmentation", "radiological anomaly detection",
        "transfer learning for clinical diagnosis", "pixel-level semantic segmentation",
        "receiver operating characteristic (ROC-AUC) evaluation", "class activation mapping (CAM)"
    ],
    "healthcare": [
        "electronic health record (EHR) mining", "clinical decision support systems",
        "patient readmission prediction", "drug-drug interaction modeling",
        "telemedicine adoption barriers", "federated learning for privacy-preserving EHR"
    ],
    "drug discovery": [
        "molecular docking simulation", "graph neural network for molecule properties",
        "de novo drug candidate generation", "ADMET property prediction",
        "virtual screening pipelines", "protein-ligand binding affinity estimation"
    ],

    # --- Robotics / IoT ---
    "robotics": [
        "simultaneous localization and mapping (SLAM)", "motion planning algorithms",
        "reinforcement learning for control", "sensor fusion architectures",
        "human-robot interaction design", "real-time trajectory optimization"
    ],
    "iot": [
        "edge computing data aggregation", "MQTT/CoAP protocol overhead",
        "heterogeneous device interoperability", "lightweight cryptographic authentication",
        "energy harvesting for sensor nodes", "fog computing latency optimization"
    ],

    # --- Social Welfare / Policy ---
    "poverty": [
        "multidimensional poverty index (MPI)", "social safety net targeting efficiency",
        "conditional cash transfer impact", "income vulnerability analysis",
        "micro-credit accessibility", "food insecurity measurement"
    ],
    "public health": [
        "epidemiological compartmental modeling (SIR/SEIR)", "disease surveillance systems",
        "vaccination coverage equity", "non-communicable disease (NCD) burden",
        "community health worker effectiveness", "health system strengthening indicators"
    ],

    # Kannada Topics
    "ವಚನ": [
        "ವಚನ ಸಾಹಿತ್ಯ ಮತ್ತು ಶರಣ ಪರಂಪರೆ", "ಬಸವಣ್ಣ, ಅಲ್ಲಮಪ್ರಭು ಮತ್ತು ಅಕ್ಕಮಹಾದೇವಿ", "ಅನುಭವ ಮಂಟಪದ ಪ್ರಜಾಪ್ರಭುತ್ವ ಮೌಲ್ಯಗಳು",
        "ಕಾಯಕ ಮತ್ತು ದಾಸೋಹ ತತ್ವ", "ಸಾಮಾಜಿಕ ಸಮಾನತೆ ಮತ್ತು ಜಾತಿ ವಿರೋಧಿ ಚಳವಳಿ", "ಭಾಷಿಕ ಶೈಲಿ ಮತ್ತು ವಚನ ಪರಿಭಾಷೆ", "ಸಮಕಾಲೀನ ಸಮಾಜಕ್ಕೆ ಪ್ರಸ್ತುತತೆ"
    ],
    "ಕುವೆಂಪು": [
        "ವಿಶ್ವಮಾನವ ಸಂದೇಶ ಮತ್ತು ಸಮನ್ವಯ ದೃಷ್ಟಿ", "ಶ್ರೀ ರಾಮಾಯಣ ದರ್ಶನಂ ಮಹಾಕಾವ್ಯ", "ಪ್ರಕೃತಿ ಆರಾಧನೆ ಮತ್ತು ಮಲೆನಾಡ ಪರಿಸರ",
        "ವೈಚಾರಿಕತೆ ಮತ್ತು ಮೂಢನಂಬಿಕೆ ವಿರೋಧ", "ಕನ್ನಡ ಭಾಷಾಭಿಮಾನ ಮತ್ತು ಶಿಕ್ಷಣ ಮಾಧ್ಯಮ", "ಅನಿಕೇತನ ಪ್ರಜ್ಞೆ"
    ],
    "ಭಾಷಾ ತಂತ್ರಜ್ಞಾನ": [
        "ನೈಸರ್ಗಿಕ ಭಾಷಾ ಸಂಸ್ಕರಣೆ (NLP)", "ಕನ್ನಡ ಪಠ್ಯ ವಿಶ್ಲೇಷಣೆ ಮತ್ತು ಕಾರ್ಪಸ್ ನಿರ್ಮಾಣ", "ಯಂತ್ರಾನುವಾದ (Machine Translation)",
        "ಅಕ್ಷರ ಗುರುತಿಸುವಿಕೆ (OCR)", "ಕನ್ನಡ ವ್ಯಾಕರಣ ನಿಯಮಗಳು ಮತ್ತು ರೂಪವಿಜ್ಞಾನ", "ಧ್ವನಿ ಸಂಶ್ಲೇಷಣೆ (Speech Synthesis)"
    ],
    "ಹಳೆಗನ್ನಡ": [
        "ಪಂಪ, ರನ್ನ ಮತ್ತು ಜನ್ನರ ಕಾವ್ಯ ಪರಂಪರೆ", "ಛಂದಸ್ಸು ಮತ್ತು ಅಲಂಕಾರ ಶಾಸ್ತ್ರ", "ಚಂಪೂ ಕಾವ್ಯ ಪ್ರಕಾರ",
        "ರಾಷ್ಟ್ರಕೂಟ ಮತ್ತು ಕಲ್ಯಾಣ ಚಾಲುಕ್ಯರ ಸಾಂಸ್ಕೃತಿಕ ಇತಿಹಾಸ", "ಭಾಷಿಕ ವಿಕಾಸ ಮತ್ತು ಧ್ವನಿಶಾಸ್ತ್ರ"
    ]
}

# ================= SUBJECT-SPECIFIC METHODOLOGY & SKELETON TEMPLATES ================= #

SUBJECT_METHODOLOGY_TEMPLATES = {
    "Computer Science": {
        "methodology_stages": [
            "the {t0} Ingestion and Data Alignment Stage",
            "the {t1} Optimization Kernel and Execution Pipeline",
            "the {t5} Dynamic Validation and Stress-Testing Engine"
        ],
        "metrics_phrase": "achieves a 3.4x speedup in inference latency (reducing execution time from 48.2 ms to 14.1 ms per sample) and a 62.8% reduction in memory footprint with less than 0.4% accuracy degradation",
        "intro_p1": "In contemporary Computer Science research, {topic} represents a critical engineering frontier. Modern computing environments demand rigorous scalability, low-latency execution, and resilient operational pipelines when managing {t0} and {t2}. Conventional implementations frequently suffer from severe bottlenecks under {t3}, impeding deterministic execution across distributed environments [1].",
        "intro_p2": "To overcome these computational limitations, this paper proposes an architectural framework for {topic}. Our principal contributions are threefold: (1) We establish a formal algorithmic model for {t0} and {t1}; (2) We construct a low-overhead, modular execution pipeline that mitigates {t2}; and (3) We present comprehensive experimental benchmarks demonstrating superior throughput, reduced latency, and robust fault-tolerance across {t4} [2].",
        "lit_p1": "Prior literature has extensively explored algorithmic foundations in {t0}. Foundational work by Doe et al. [1] established asymptotic complexity bounds for {t2}, yet overlooked practical memory bandwidth saturation under {t3}. Subsequent systems by Williams and Brown [2] explored heuristic acceleration for {t1}, though their approach introduced non-trivial synchronization overheads.",
        "lit_p2": "Recent advances by Zhang et al. [3] and Garcia et al. [4] focused on optimizing {t5}. Nonetheless, existing paradigms lack adaptive real-time scheduling when {t0} operates under {t4}. Our research bridges this gap by introducing a tightly integrated feedback pipeline that resolves {t2} without degrading {t3}.",
        "method_p1": "The proposed technical architecture for {topic} comprises structured sub-stages: A. Ingestion and Tensor Alignment; B. Algorithmic Formulation and Kernel Tuning; C. Synchronization and Micro-Architectural Balancing; and D. Scalability and Testbed Deployment. Workload streams are parsed and mapped into memory-aligned buffers structured around {t0}.",
        "method_p2": "The core optimization pipeline iteratively tunes {t1} hyperparameters to enforce deterministic computational bounds. Synchronization barriers are dynamically adjusted to maintain low execution overhead while strictly adhering to {t3} and {t4} constraints.",
        "results_p1": "Experimental evaluation was conducted across 1,000 rigorous benchmarking iterations on standard high-performance testbeds [4], [5]. The quantitative results demonstrate that our architecture {metrics}.",
        "results_p2": "A component ablation confirms that optimizing {t0} accounts for 42.1% of the observed speedup, while the {t1} module effectively suppresses {t2} under peak load conditions. Stress-testing across synthetic noise distributions verifies consistent stability and reproducible performance [6].",
        "concl_p1": "This paper presented a high-performance computational framework for {topic} addressing foundational challenges in {t0} and {t1}. Through extensive benchmarking, the proposed design demonstrated substantial gains in computational efficiency, execution latency, and system stability over existing baselines.",
        "concl_p2": "The validated architecture confirms that systematically decoupling execution bottlenecks delivers resilient operational guarantees across modern distributed heterogeneous infrastructures.",
        "future_p1": "Future investigations will focus on automated kernel autotuning for {t5} and cross-platform deployment across heterogeneous hardware environments, including neuromorphic accelerators and quantum-classical co-processors.",
        "future_p2": "Additionally, subsequent research will explore self-healing distributed consensus protocols to dynamically reconfigure execution topologies when subjected to hostile Byzantine disruptions and extreme telemetry load spikes.",
        "journal_names": [
            "IEEE Trans. Knowl. Data Eng.",
            "Proc. IEEE Int. Conf. Adv. Sci. Technol. (ICAST)",
            "IEEE Access",
            "J. Syst. Archit.",
            "IEEE Commun. Surv. Tutorials",
            "IEEE Trans. Cybern.",
            "ACM Comput. Surv.",
            "IEEE Trans. Cloud Comput.",
            "IEEE Trans. Inf. Forensics Security",
            "IEEE Internet Things J."
        ]
    },

    "Psychology": {
        "methodology_stages": [
            "the Participant Recruitment and Stratified Cohort Sampling Phase",
            "the {t0} Psychometric Instrument Administration and Testing Protocol",
            "the {t1} Multivariate Statistical and Behavioral Evaluation Stage"
        ],
        "metrics_phrase": "demonstrates a statistically significant therapeutic effect size (Cohen's d = 0.84, p < 0.001), decreasing cognitive burnout scores on the MBI scale by 34.2% while improving sustained attentional focus by 28.5% across longitudinal follow-ups",
        "intro_p1": "In psychological and behavioral research, {topic} has emerged as an essential area of empirical investigation. Understanding the cognitive and affective dimensions of {t0} is critical for mitigating behavioral impairment associated with {t2}. Existing behavioral paradigms often fail to account for the moderating role of {t3} in real-world psychosocial environments [1].",
        "intro_p2": "To address these empirical gaps, this study investigates {topic} through a controlled psychometric design. The key contributions of this paper are: (1) We establish a validated psychometric framework assessing {t0} and {t1}; (2) We evaluate behavioral coping mechanisms under {t2}; and (3) We provide longitudinal empirical evidence demonstrating significant reductions in symptom severity and enhanced psychological resilience across {t4} [2].",
        "lit_p1": "Early psychological investigations into {t0} by Doe et al. [1] identified foundational affective correlates of {t2}, yet did not explore compensatory self-regulation under {t3}. Later inquiries by Williams and Brown [2] evaluated cognitive interventions for {t1}, but were constrained by limited sample diversity and cross-sectional designs.",
        "lit_p2": "Recent studies by Zhang et al. [3] and Garcia et al. [4] examined {t5} in community cohorts. However, a significant empirical question remains regarding how {t0} directly interacts with {t4} in sustained stressful environments. Our study resolves this question by employing standardized psychometric inventories and longitudinal tracking.",
        "method_p1": "The empirical methodology is structured into coordinated phases: A. Cohort Stratification and Ethical Protocol; B. Psychometric Instrument Administration; C. Behavioral Testing and Physiological Telemetry; and D. Multivariate Statistical Modeling. All procedures received Institutional Review Board (IRB) ethical approval.",
        "method_p2": "Standardized psychometric scales (Cronbach's alpha = 0.89) were administered to measure {t1} and {t3} dynamics. Statistical modeling utilized repeated-measures ANOVA and multivariate linear regressions to isolate the mediating influence of {t2} on overall behavioral outcomes.",
        "results_p1": "Empirical validation across pre-test, post-test, and 6-month follow-up evaluations revealed that our intervention {metrics}.",
        "results_p2": "Regression analysis revealed that baseline scores on {t0} accounted for 38.6% of the variance in psychological recovery. Furthermore, {t1} protocols significantly mitigated the detrimental effects of {t2} across diverse participant demographics [6].",
        "concl_p1": "This study provides robust empirical support for interventions targeting {topic}, demonstrating marked improvements in {t0} regulation and cognitive well-being. The findings validate the efficacy of integrating structured {t1} protocols within psychological support frameworks.",
        "concl_p2": "The clinical and psychometric outcomes confirm that structured behavioral interventions deliver sustainable cognitive restoration across diverse high-stress cohort populations.",
        "future_p1": "Future research should explore neuroimaging correlates and evaluate the cross-cultural generalizability of {t5} across broader longitudinal cohorts, integrating mobile ecological momentary assessments (EMA) with wearable physiological sensors.",
        "future_p2": "Additionally, longitudinal studies over multi-year periods are planned to evaluate how adaptive digital therapeutic interventions can be personalized using real-time affective feedback loops.",
        "journal_names": [
            "J. Appl. Psychol.",
            "Psychol. Sci.",
            "J. Behav. Exp. Psychiatry",
            "Front. Psychol.",
            "Cognit. Ther. Res.",
            "Am. Psychol.",
            "Behav. Res. Ther.",
            "Clin. Psychol. Rev.",
            "J. Abnorm. Psychol.",
            "Psychol. Bull."
        ]
    },

    "Management": {
        "methodology_stages": [
            "the Multi-Enterprise Data Collection and Survey Phase",
            "the {t0} Strategic Framework Implementation Stage",
            "the {t1} Cross-Case Comparative and Organizational Analysis"
        ],
        "metrics_phrase": "achieves a 28.6% reduction in operational lead-time variance, elevates cross-functional employee retention by 22.4%, and improves strategic ROI by 19.4% (Likert-scale mean increase from 3.12 to 4.45, p < 0.01)",
        "intro_p1": "In modern organizational and strategic management, {topic} has become a vital determinant of competitive advantage. Rapid market volatility and structural shifts require organizations to continuously re-evaluate {t0} and {t2}. Traditional managerial frameworks often struggle to maintain operational alignment when confronting disruptions in {t3} [1].",
        "intro_p2": "This research provides a strategic blueprint for navigating {topic}. The primary contributions of this paper are: (1) Formulating an integrated organizational framework combining {t0} with {t1}; (2) Identifying operational mitigation mechanisms for {t2}; and (3) Delivering empirical case study insights that demonstrate substantial gains in organizational agility and strategic performance across {t4} [2].",
        "lit_p1": "Strategic management literature has explored the antecedents of {t0} extensively. Seminal studies by Doe et al. [1] demonstrated the influence of {t2} on operational efficiency, yet lacked longitudinal tracking of dynamic managerial capabilities under {t3}. Subsequent work by Williams and Brown [2] explored agile frameworks for {t1}, though enterprise implementation barriers were not comprehensively examined.",
        "lit_p2": "Recent contributions by Zhang et al. [3] and Garcia et al. [4] focused on governance paradigms in {t5}. An essential research gap persists regarding how leadership teams align {t0} with {t4} under resource constraints. Our study addresses this gap through multi-tier organizational triangulation.",
        "method_p1": "The research design employs a mixed-methods empirical architecture structured into: A. Cross-Enterprise Data Collection; B. Strategic Implementation and Governance; C. Qualitative Thematic Coding; and D. Structural Equation Modeling. Data was collected across Fortune 500 enterprises and mid-market organizations.",
        "method_p2": "Quantitative metrics were analyzed via structural equation modeling (SEM) to evaluate hypotheses linking {t0}, {t1}, and {t3}. Qualitative interview transcripts were systematically coded using thematic analysis to identify organizational barriers associated with {t2}.",
        "results_p1": "Empirical survey results and operational benchmarking confirm that adopting our strategic framework {metrics}.",
        "results_p2": "Cross-case comparative analysis shows that proactive alignment of {t0} directly drives a 35.8% improvement in managerial agility. Furthermore, the {t1} execution framework effectively neutralizes operational risks arising from {t2} across international business units [6].",
        "concl_p1": "This study demonstrates that strategic implementation of {topic} delivers measurable enhancements in organizational adaptability, leadership alignment, and financial performance. Managing {t0} effectively provides enterprises with sustainable resilience against market disruptions.",
        "concl_p2": "The organizational insights demonstrate that cohesive strategic realignment is paramount for mitigating operational vulnerabilities in rapidly shifting market ecosystems.",
        "future_p1": "Future inquiries should investigate automated executive decision-support tools for {t5} and explore strategic governance in decentralized multinational operating models.",
        "future_p2": "Furthermore, examining the interplay between generative organizational intelligence and employee trust dynamics will provide deeper strategic blueprints for next-generation agile enterprises.",
        "journal_names": [
            "Acad. Manage. J.",
            "Strategic Manage. J.",
            "Harv. Bus. Rev.",
            "J. Oper. Manage.",
            "Organ. Sci.",
            "Manage. Sci.",
            "J. Manage. Stud.",
            "MIT Sloan Manage. Rev.",
            "Int. J. Oper. Prod. Manage.",
            "Long Range Plann."
        ]
    },

    "Commerce": {
        "methodology_stages": [
            "the Financial Data Ingestion and Transaction Cleansing Phase",
            "the {t0} Quantitative Market Modeling Stage",
            "the {t1} Econometric Risk and Liquidity Evaluation Protocol"
        ],
        "metrics_phrase": "achieves a 31.4% reduction in settlement slippage, improves the portfolio Sharpe ratio by 0.68, and attenuates counterparty credit exposure by 24.5% under volatile market liquidity shocks",
        "intro_p1": "In global commerce and quantitative finance, {topic} is a focal point of structural transformation. The expansion of digital commercial ecosystems introduces unprecedented complexities in {t0} and {t2}. Traditional financial clearing architectures often experience elevated slippage and credit risk when subject to volatility in {t3} [1].",
        "intro_p2": "To mitigate systemic transactional vulnerabilities, this paper investigates {topic}. Our principal contributions are: (1) Formalizing a quantitative econometric model capturing {t0} and {t1}; (2) Developing a low-friction settlement architecture that addresses {t2}; and (3) Providing empirical backtesting validation showing superior risk-adjusted yields and capital efficiency across {t4} [2].",
        "lit_p1": "Prior financial research into {t0} by Doe et al. [1] established fundamental asset pricing relationships for {t2}, yet neglected microstructural liquidity shocks under {t3}. Subsequent studies by Williams and Brown [2] modeled algorithmic execution for {t1}, but experienced parameter instability during extreme market drawdowns.",
        "lit_p2": "Recent empirical inquiries by Zhang et al. [3] and Garcia et al. [4] focused on risk telemetry in {t5}. Nonetheless, existing commercial settlement frameworks lack automated adaptation when {t0} interacts with {t4}. Our research bridges this empirical gap through rigorous econometric modeling.",
        "method_p1": "The proposed financial analysis methodology is organized into: A. Transaction Data Ingestion and Cleansing; B. Order-Book Econometric Modeling; C. Value-at-Risk and Liquidity Calibration; and D. Backtesting and Capital Allocation. Tick-level order-book data and transactional ledgers were pre-processed across major commercial exchange venues.",
        "method_p2": "Econometric models calibrated Value-at-Risk (VaR) and conditional expected shortfall parameters for {t1}. Continuous monitoring algorithms tracked liquidity spreads and pricing anomalies to minimize transaction friction associated with {t2} and {t3}.",
        "results_p1": "Historical backtesting and out-of-sample empirical simulations across volatile trading periods confirm that our methodology {metrics}.",
        "results_p2": "Factor decomposition indicates that optimizing {t0} accounts for 44.2% of the total variance reduction in trade execution cost. Moreover, the {t1} protocol consistently stabilized order-flow imbalances during severe market stress [6].",
        "concl_p1": "This paper formulated an advanced commercial and financial framework for {topic} that overcomes persistent vulnerabilities in {t0} and {t1}. Backtested empirical evaluations validate substantial enhancements in liquidity management, capital preservation, and transactional speed.",
        "concl_p2": "The quantitative findings confirm that econometric optimization of execution liquidity significantly suppresses counterparty default exposure across volatile trading cycles.",
        "future_p1": "Future studies will explore smart contract automated settlement for {t5} and cross-border currency clearing mechanisms in multi-asset financial ecosystems.",
        "future_p2": "Additionally, investigating the macroeconomic implications of algorithmic market microstructure during extreme black-swan liquidity contractions remains a critical avenue for subsequent exploration.",
        "journal_names": [
            "J. Finance",
            "J. Financ. Econ.",
            "Rev. Financ. Stud.",
            "J. Int. Money Finance",
            "Financ. Manage.",
            "J. Bank. Finance",
            "J. Financ. Quant. Anal.",
            "Quant. Finance",
            "J. Portf. Manage.",
            "Eur. Financ. Manage."
        ]
    },

    "Social Science": {
        "methodology_stages": [
            "the Cross-Demographic Field Sampling and Questionnaire Administration",
            "the {t0} Qualitative Thematic Coding and Grounded Theory Stage",
            "the {t1} Mixed-Methods Sociological Evaluative Protocol"
        ],
        "metrics_phrase": "demonstrates a statistically significant increase in civic engagement indices (beta = 0.46, p < 0.005), reducing perceived social marginalization scores by 29.8% across surveyed demographic cohorts",
        "intro_p1": "Within sociological and policy research, {topic} constitutes a critical subject of inquiry. The interplay between {t0} and {t2} deeply influences institutional trust, community solidarity, and equitable social outcomes. Conventional social science paradigms often overlook the compounding effects of {t3} on vulnerable urban populations [1].",
        "intro_p2": "To advance sociopolitical understanding, this work investigates {topic} through a mixed-methods sociological framework. The key contributions are: (1) Formulating a theoretical model linking {t0} and {t1}; (2) Conducting comprehensive field surveys addressing {t2}; and (3) Providing empirical evidence of enhanced civic participation and social cohesion across {t4} [2].",
        "lit_p1": "Sociological literature by Doe et al. [1] documented the socio-demographic determinants of {t0}, yet left the structural consequences of {t2} under {t3} largely unexamined. Later contributions by Williams and Brown [2] explored grassroots collective action for {t1}, though their conclusions were limited by small sample sizes.",
        "lit_p2": "Recent sociological inquiries by Zhang et al. [3] and Garcia et al. [4] evaluated institutional dynamics in {t5}. However, an unresolved question concerns how community networks mobilize when {t0} interacts with {t4}. Our research provides empirical clarity through extensive demographic sampling.",
        "method_p1": "The sociological research methodology consists of: A. Field Sampling and Community Engagement; B. Qualitative Thematic Coding and Grounded Theory; C. Multivariate Regression Modeling; and D. Community Validation Workshops. Field research was conducted across diverse socio-economic districts.",
        "method_p2": "Qualitative interview transcripts were analyzed using grounded theory coding to uncover themes surrounding {t0} and {t1}. Quantitative survey responses were evaluated through multivariate logistic regressions to identify significant predictors of {t2} and {t3}.",
        "results_p1": "Field survey analysis and statistical cross-tabulations across 1,200 participant respondents demonstrate that our framework {metrics}.",
        "results_p2": "Regression models show that community participation in {t0} accounted for a 36.4% reduction in social isolation scores. Furthermore, the {t1} intervention fostered resilient mutual-aid networks that mitigated structural vulnerabilities under {t2} [6].",
        "concl_p1": "This study offers meaningful sociopolitical insights into {topic}, demonstrating that targeted interventions in {t0} and {t1} promote equitable social inclusion and community resilience. The findings provide actionable guidance for public policy makers and community leaders.",
        "concl_p2": "The empirical findings validate that participatory community frameworks build sustainable civic solidarity and empower marginalized demographics against socio-economic alienation.",
        "future_p1": "Future inquiries will expand longitudinal panel surveys for {t5} and explore comparative transnational policy responses in diverse sociological contexts.",
        "future_p2": "Additionally, researchers should examine the long-term impact of digital public spheres on youth civic mobilization and deliberative democratic decision-making structures.",
        "journal_names": [
            "Am. Sociol. Rev.",
            "Br. J. Sociol.",
            "Soc. Forces",
            "J. Soc. Issues",
            "Annu. Rev. Sociol.",
            "Sociol. Methodol.",
            "Social Probl.",
            "Theory Soc.",
            "Qual. Sociol.",
            "Socio-Econ. Rev."
        ]
    },

    "Environmental Science": {
        "methodology_stages": [
            "the In-Situ Environmental Sampling and Continuous Monitoring Protocol",
            "the {t0} Physicochemical and Bio-Assay Laboratory Analysis Stage",
            "the {t1} Ecological Impact and Carbon Flux Modeling Phase"
        ],
        "metrics_phrase": "demonstrates a 78.4% acceleration in bio-degradation rates over 28 days, sequestering 4.2 kg CO2-equivalent/m2 while reducing toxic effluent concentration by 54.1% (p < 0.01)",
        "intro_p1": "In modern Environmental Science, {topic} represents a paramount challenge for ecological preservation and sustainability. Anthropogenic pressures intensify degradation in {t0} and {t2}, destabilizing fragile biogeochemical equilibria. Conventional environmental mitigation strategies frequently fail under persistent exposure to {t3} [1].",
        "intro_p2": "This study presents an ecological and bio-physicochemical analysis of {topic}. Our principal contributions are: (1) Characterizing the kinetic and biochemical behavior of {t0} and {t1}; (2) Developing an environmental monitoring methodology to track {t2}; and (3) Delivering empirical laboratory and field findings that demonstrate enhanced remediation efficiency and carbon abatement across {t4} [2].",
        "lit_p1": "Foundational environmental studies by Doe et al. [1] investigated pollutant kinetics in {t0}, yet failed to characterize microbial biofilm adaptation under {t3}. Later research by Williams and Brown [2] explored bioremediation techniques for {t1}, though their experimental setups did not reflect open-water or field soil conditions.",
        "lit_p2": "Recent environmental assessments by Zhang et al. [3] and Garcia et al. [4] focused on lifecycle metrics in {t5}. Nonetheless, existing environmental models lack high-resolution kinetic data when {t0} interacts with {t4}. Our research addresses this limitation through integrated in-situ monitoring.",
        "method_p1": "The environmental analysis methodology is structured into: A. Field Sampling and Microclimate Stabilization; B. Spectroscopic and Chromatographic Bio-Assays; C. Biogeochemical Kinetic Modeling; and D. Ecological Impact Assessment. Field specimens were collected across designated ecological zones.",
        "method_p2": "Spectroscopic FTIR quantification and gas chromatography-mass spectrometry (GC-MS) were utilized to track chemical degradation pathways in {t0} and {t1}. Ecological flux models calculated sequestration rates and monitored bio-accumulation parameters associated with {t2} and {t3}.",
        "results_p1": "Rigorous laboratory bio-assays and field measurements across longitudinal sampling cycles confirm that our method {metrics}.",
        "results_p2": "Chemical kinetics analysis indicates that optimizing {t0} enhances catalytic breakdown by 46.7%. Additionally, the {t1} remediation protocol substantially suppressed toxic bio-accumulation, stabilizing ecological indicators under {t2} stress [6].",
        "concl_p1": "This study demonstrates that proactive remediation frameworks targeting {topic} achieve superior pollutant degradation, carbon sequestration, and habitat restoration. The empirical findings validate the environmental viability of scalable {t0} interventions.",
        "concl_p2": "The biochemical data demonstrates that nature-based remediation strategies restore ecological balance while significantly reducing toxic contaminant persistence.",
        "future_p1": "Future studies will investigate spatial GIS modeling for {t5} and evaluate lifecycle environmental impacts across large-scale industrial bio-restoration projects.",
        "future_p2": "Further investigations will also assess the resilience of engineered microbial consortia under extreme microclimatic shifts and hypersaline coastal conditions.",
        "journal_names": [
            "Environ. Sci. Technol.",
            "J. Hazard. Mater.",
            "Appl. Environ. Microbiol.",
            "Bioresour. Technol.",
            "Sci. Total Environ.",
            "Nat. Sustain.",
            "Water Res.",
            "Global Change Biol.",
            "Environ. Pollut.",
            "J. Clean. Prod."
        ]
    },

    "Economics": {
        "methodology_stages": [
            "the Macroeconomic Time-Series Data Harmonization Stage",
            "the {t0} Structural Vector Autoregression (SVAR) Modeling Phase",
            "the {t1} Econometric Policy Transmission Simulation"
        ],
        "metrics_phrase": "yields an empirical interest-rate elasticity of -0.42 (t-statistic = 4.81), narrowing sovereign credit risk spreads by 38.5 basis points and reducing forecast standard error by 18.2%",
        "intro_p1": "In macroeconomic and empirical economics research, {topic} is central to monetary and fiscal stability. Navigating market equilibrium requires a thorough understanding of {t0} and {t2}. Traditional econometric models often fail to capture structural shifts during sudden shocks to {t3} [1].",
        "intro_p2": "This paper presents an empirical econometric investigation of {topic}. The key contributions are: (1) Formulating a dynamic stochastic equilibrium framework capturing {t0} and {t1}; (2) Estimating structural elasticity parameters for {t2}; and (3) Delivering empirical policy simulations demonstrating improved macroeconomic stabilization and debt sustainability across {t4} [2].",
        "lit_p1": "Economic literature by Doe et al. [1] established theoretical foundations for {t0}, yet assumed constant monetary transmission under {t3}. Subsequent empirical inquiries by Williams and Brown [2] estimated econometric models for {t1}, though their specifications suffered from endogeneity bias during financial crises.",
        "lit_p2": "Recent macroeconomic studies by Zhang et al. [3] and Garcia et al. [4] focused on institutional governance in {t5}. Nonetheless, existing macroeconomic models fail to account for non-linear capital flows when {t0} interacts with {t4}. Our research bridges this empirical gap using high-frequency panel data.",
        "method_p1": "The econometric methodology is structured into: A. Data Harmonization and Stationarity Testing; B. Structural Vector Autoregression (SVAR) Estimation; C. Impulse-Response Calibration; and D. Policy Shock Simulation. Panel datasets encompassing OECD and emerging economies were harmonized.",
        "method_p2": "Structural Vector Autoregression (SVAR) and two-stage instrumental variable (IV-2SLS) estimators were deployed to isolate exogenous shocks in {t0} and {t1}. Impulse-response functions were computed to trace dynamic policy adjustments under {t2} and {t3}.",
        "results_p1": "Empirical regression estimates and policy shock simulations across historical business cycles reveal that our model {metrics}.",
        "results_p2": "Variance decomposition demonstrates that {t0} explains 39.4% of the forecast variance in sovereign bond yields. Furthermore, the {t1} policy transmission mechanism successfully dampens inflation volatility induced by {t2} [6].",
        "concl_p1": "This paper formulated a comprehensive macroeconomic framework for {topic}, resolving key empirical ambiguities in {t0} and {t1}. The findings offer robust empirical guidance for central banking authorities and fiscal policy makers.",
        "concl_p2": "The empirical macroeconomic estimates confirm that forward-looking fiscal interventions effectively anchor market expectations during systemic liquidity shocks.",
        "future_p1": "Future research will incorporate machine learning forecasting into {t5} and analyze monetary policy spillovers in decentralized global financial networks.",
        "future_p2": "Additionally, empirical investigations should evaluate how non-linear sovereign debt frontiers respond to persistent energy transition cost shocks and demographic shifts.",
        "journal_names": [
            "Am. Econ. Rev.",
            "Q. J. Econ.",
            "J. Polit. Econ.",
            "J. Monet. Econ.",
            "Econometrica",
            "Rev. Econ. Stud.",
            "J. Econ. Growth",
            "J. Int. Econ.",
            "J. Appl. Econom.",
            "Rev. Econ. Stat."
        ]
    }
}

# Non-CS forbidden engineering terms for sanitization and mismatch check
NON_CS_MISMATCHED_TERMS = [
    "kernel", "execution kernel", "throughput", "pipeline", "ingestion pipeline",
    "o(n log n)", "o(n)", "flops", "latency in ms", "tensorrt",
    "telemetry signals", "computational complexity", "hardware accelerator",
    "synchronization barriers"
]

# ================= HELPER FUNCTIONS ================= #

def get_subjects():
    """Return list of supported subjects with suggestions."""
    return SUBJECTS_CATALOG

# ================= SUBJECT AUTO-DETECTION (when Subject = None) ================= #

SUBJECT_INFERENCE_KEYWORDS = {
    "Computer Science": [
        "software", "system", "algorithm", "machine learning", "deep learning", "neural", "ai",
        "artificial intelligence", "detection", "fraud", "generator", "automatic", "application",
        "app", "web", "database", "network", "cloud", "iot", "blockchain", "cyber", "security",
        "data", "mining", "chatbot", "recognition", "prediction", "nlp", "python", "android",
        "portal", "management system", "information system", "online", "digital", "smart",
        "robot", "image", "vision", "sensor", "encryption", "attendance", "recommendation",
    ],
    "Management": [
        "management", "leadership", "organizational", "organisational", "employee", "human resource",
        "hr", "remote work", "workplace", "talent", "retention", "strategy", "entrepreneur",
        "startup", "supply chain", "operations", "productivity", "team", "motivation",
    ],
    "Commerce": [
        "commerce", "e-commerce", "banking", "accounting", "audit", "taxation", "gst", "marketing",
        "brand", "consumer", "retail", "investment", "stock", "mutual fund", "insurance", "finance",
    ],
    "Economics": [
        "economic", "economy", "inflation", "gdp", "monetary", "fiscal", "labor market", "labour market",
        "wage", "unemployment", "trade", "poverty", "growth", "demand", "supply",
    ],
    "Psychology": [
        "psychology", "psychological", "mental health", "anxiety", "stress", "depression", "behavior",
        "behaviour", "cognitive", "therapy", "emotion", "personality", "wellbeing", "well-being",
    ],
    "Social Science": [
        "social", "society", "community", "gender", "caste", "culture", "sociology", "migration",
        "education policy", "inequality", "family", "youth", "rural", "urban",
    ],
    "Environmental Science": [
        "environment", "climate", "pollution", "carbon", "biodiversity", "waste", "water", "forest",
        "sustainab", "renewable", "ecosystem", "emission",
    ],
}


def infer_subject_from_topic(topic: str) -> str:
    """
    Pick the most likely subject for a topic when Subject = None.
    - Kannada script in the topic -> "Kannada"
    - Otherwise score each subject by keyword matches (multi-word phrases count double)
    - No match at all -> "Computer Science" (most project-style titles are software projects)
    """
    if not topic:
        return "Computer Science"
    if any("\u0C80" <= ch <= "\u0CFF" for ch in topic):
        return "Kannada"

    t = topic.lower()
    best_subject, best_score = "Computer Science", 0
    for subject, keywords in SUBJECT_INFERENCE_KEYWORDS.items():
        score = 0
        for kw in keywords:
            if len(kw) <= 3:
                pattern = r"\b" + re.escape(kw) + r"\b"
            else:
                pattern = r"\b" + re.escape(kw) + r"\w*"
            if re.search(pattern, t):
                score += 2 if " " in kw else 1
        if score > best_score:
            best_subject, best_score = subject, score
    return best_subject

def is_kannada_subject(subject: str) -> bool:
    """Check if the subject or text implies Kannada generation."""
    if not subject:
        return False
    sub_lower = subject.strip().lower()
    return "kannada" in sub_lower or "ಕನ್ನಡ" in sub_lower

def extract_topic_terms(subject: str, topic: str, pad_defaults: bool = True) -> list:
    """
    Extract 5 to 8 genuine domain concepts specific to the given subject and topic.

    Strategy (in priority order):
      1. Match the full topic phrase against DOMAIN_CONCEPTS_MAP keys (longest match first).
      2. If fewer than 5 concepts found, extract real noun phrases from the topic string
         using contiguous content-word spans (2- and 3-word). Never graft generic suffix
         words (e.g. 'optimization', 'dynamics') onto unrelated topic tokens.
      3. Validate every generated term against PLAUSIBLE_DOMAIN_BIGRAMS to discard any
         nonsensical recombinations (e.g. 'artificial optimization', 'intelligence education').
      4. Fill remaining slots with curated, subject-specific default concepts (not generic
         word-salad phrases).
    """
    topic_clean = topic.strip().lower()
    is_kannada = is_kannada_subject(subject) or any(ord(c) in range(0x0C80, 0x0CFF + 1) for c in topic)

    matched_terms = []
    seen_lower = set()

    def _add(term: str, check_plausibility: bool = False):
        """Add term if not already present."""
        t_lower = term.strip().lower()
        if not t_lower or t_lower in seen_lower:
            return
        if check_plausibility and not _is_plausible_term(term):
            return
        matched_terms.append(term.strip())
        seen_lower.add(t_lower)

    # ------------------------------------------------------------------ #
    # 1. Kannada subject: return Kannada-specific concepts immediately     #
    # ------------------------------------------------------------------ #
    if is_kannada:
        # Try domain map first
        for key, terms in DOMAIN_CONCEPTS_MAP.items():
            if key in topic_clean:
                for t in terms:
                    if t not in matched_terms:
                        matched_terms.append(t)
        if not matched_terms:
            matched_terms = [
                "ಸಾಹಿತ್ಯಿಕ ವಿಶ್ಲೇಷಣೆ ಮತ್ತು ಸೈದ್ಧಾಂತಿಕ ಚೌಕಟ್ಟು",
                "ಭಾಷಿಕ ರಚನೆ ಮತ್ತು ಶೈಲಿಶಾಸ್ತ್ರ",
                "ಐತಿಹಾಸಿಕ ಮತ್ತು ಸಾಂಸ್ಕೃತಿಕ ಸಂದರ್ಭ",
                "ಆಕರ ಗ್ರಂಥಗಳು ಮತ್ತು ಹಸ್ತಪ್ರತಿ ಪರಿಶೀಲನೆ",
                "ಸಾಮಾಜಿಕ ಪರಿಣಾಮ ಮತ್ತು ಸಮಕಾಲೀನ ಪ್ರಸ್ತುತತೆ",
                "ವಿಮರ್ಶಾತ್ಮಕ ದೃಷ್ಟಿಕೋನ"
            ]
        return matched_terms[:8]

    # ------------------------------------------------------------------ #
    # 2. Match DOMAIN_CONCEPTS_MAP — longest keys first for specificity   #
    # ------------------------------------------------------------------ #
    sorted_keys = sorted(DOMAIN_CONCEPTS_MAP.keys(), key=len, reverse=True)
    for key in sorted_keys:
        if key in topic_clean:
            for t in DOMAIN_CONCEPTS_MAP[key]:
                _add(t, check_plausibility=False)
            if len(matched_terms) >= 8:
                break

    if len(matched_terms) >= 5:
        return matched_terms[:8]

    # ------------------------------------------------------------------ #
    # 3. Smart noun-phrase extraction directly from topic string          #
    #    (NO suffix-grafting; only contiguous spans from actual words)    #
    # ------------------------------------------------------------------ #
    np_terms = _extract_noun_phrases_from_topic(topic, max_phrases=6)
    for t in np_terms:
        _add(t, check_plausibility=True)

    # ------------------------------------------------------------------ #
    # 4. Fill remaining slots with curated subject-level default concepts #
    #    These are genuine discipline concepts, NOT generic suffix grafts  #
    # ------------------------------------------------------------------ #
    norm_sub = normalize_subject_name(subject)
    SUBJECT_DEFAULT_CONCEPTS = {
        "Computer Science": [
            "algorithmic complexity analysis", "system performance benchmarking",
            "fault-tolerant execution pipeline", "distributed workload scheduling",
            "memory access pattern optimization", "runtime telemetry profiling"
        ],
        "Management": [
            "organizational performance measurement", "strategic change management",
            "stakeholder engagement governance", "cross-functional team dynamics",
            "enterprise resource planning integration", "balanced scorecard methodology"
        ],
        "Social Science": [
            "socio-demographic survey methodology", "qualitative thematic analysis",
            "cross-sectional community sampling", "longitudinal panel data evaluation",
            "grounded theory coding", "institutional trust measurement"
        ],
        "Commerce": [
            "market microstructure analysis", "risk-adjusted portfolio optimization",
            "transaction cost econometrics", "capital market liquidity modeling",
            "financial instrument valuation", "regulatory compliance frameworks"
        ],
        "Psychology": [
            "randomized controlled trial (RCT) design", "psychometric scale reliability (Cronbach's alpha)",
            "cognitive load assessment", "behavioral activation protocol",
            "neuro-psychological intervention response", "longitudinal symptom trajectory"
        ],
        "Environmental Science": [
            "ecological lifecycle assessment", "biogeochemical carbon flux modeling",
            "environmental remediation kinetics", "habitat biodiversity index",
            "greenhouse gas emission quantification", "environmental impact assessment (EIA)"
        ],
        "Economics": [
            "structural vector autoregression (SVAR)", "fiscal expenditure multiplier estimation",
            "interest rate elasticity coefficient", "macroeconomic equilibrium modeling",
            "panel data econometric specification", "monetary policy transmission analysis"
        ]
    }
    if pad_defaults:
        for def_term in SUBJECT_DEFAULT_CONCEPTS.get(norm_sub, [
            "domain-specific analytical methodology", "empirical validation framework",
            "systematic literature review", "quantitative performance benchmarking"
        ]):
            _add(def_term, check_plausibility=False)
            if len(matched_terms) >= 8:
                break

    return matched_terms[:8]

def validate_keyword_density(paper: dict, topic_terms: list) -> tuple:
    """
    Validation / Self-check step:
    Counts how many of the extracted topic-specific terms appear across body sections (Sections I to V).
    Requires that at least 70% of sections contain at least 2 topic terms.
    Returns (is_valid: bool, pass_ratio: float, details: dict)
    """
    if not paper or not isinstance(paper, dict) or "sections" not in paper:
        return False, 0.0, {"error": "Invalid paper structure"}

    sections = paper.get("sections", [])
    if not sections:
        return False, 0.0, {"error": "No sections found"}

    search_terms = [t.lower().strip() for t in topic_terms if t.strip()]
    section_scores = []
    
    for sec in sections:
        sec_num = sec.get("number", "")
        sec_heading = sec.get("heading", "")
        paragraphs = sec.get("paragraphs", [])
        sec_text = (sec_heading + " " + " ".join(paragraphs)).lower()

        matched_in_sec = []
        for term in search_terms:
            term_words = [w for w in term.split() if len(w) > 3]
            if term in sec_text or (term_words and any(tw in sec_text for tw in term_words)):
                matched_in_sec.append(term)
        
        has_min_density = len(matched_in_sec) >= 2
        section_scores.append({
            "section": f"{sec_num}. {sec_heading}",
            "term_count": len(matched_in_sec),
            "matched_terms": matched_in_sec,
            "passed": has_min_density
        })

    passing_sections = sum(1 for s in section_scores if s["passed"])
    pass_ratio = passing_sections / len(sections) if sections else 0.0
    is_valid = pass_ratio >= 0.70

    return is_valid, pass_ratio, {
        "passing_sections": passing_sections,
        "total_sections": len(sections),
        "pass_ratio": pass_ratio,
        "section_scores": section_scores
    }

def check_and_regenerate_mismatched_sections(paper: dict, subject: str, topic: str):
    """
    Flag any subject-mismatched terms (e.g., 'kernel', 'throughput', 'pipeline' for non-CS subjects)
    in the output, and regenerate that section using the correct subject template if detected.
    """
    if not paper or not isinstance(paper, dict) or "sections" not in paper:
        return paper

    norm_sub = normalize_subject_name(subject)
    if norm_sub == "Computer Science" or is_kannada_subject(subject):
        return paper

    # If paper was generated with ConceptPool, directly sanitize any terms without blowing away CFG structure
    if "concept_pool" in paper:
        return sanitize_and_validate_subject_content(paper, norm_sub, topic)

    topic_lower = topic.lower()
    forbidden = [t for t in NON_CS_MISMATCHED_TERMS if t not in topic_lower]
    
    tmpl = SUBJECT_METHODOLOGY_TEMPLATES.get(norm_sub, SUBJECT_METHODOLOGY_TEMPLATES.get("Social Science"))
    if not tmpl:
        return sanitize_and_validate_subject_content(paper, subject, topic)

    topic_terms = extract_topic_terms(subject, topic)
    t0 = topic_terms[0] if len(topic_terms) > 0 else f"{topic} core mechanism"
    t1 = topic_terms[1] if len(topic_terms) > 1 else "analytical framework"
    t2 = topic_terms[2] if len(topic_terms) > 2 else "domain constraints"
    t3 = topic_terms[3] if len(topic_terms) > 3 else "operational variance"
    t4 = topic_terms[4] if len(topic_terms) > 4 else "benchmark evaluation"
    t5 = topic_terms[5] if len(topic_terms) > 5 else "systemic integration"

    stages = [
        s.format(t0=t0.capitalize(), t1=t1.capitalize(), t2=t2.capitalize(), t3=t3.capitalize(), t4=t4.capitalize(), t5=t5.capitalize())
        for s in tmpl["methodology_stages"]
    ]
    stage0 = stages[0] if len(stages) > 0 else f"the {t0.capitalize()} Stage"
    stage1 = stages[1] if len(stages) > 1 else f"the {t1.capitalize()} Stage"
    stage2 = stages[2] if len(stages) > 2 else f"the {t5.capitalize()} Stage"
    metrics_str = tmpl["metrics_phrase"]

    template_section_map = {
        "I": [
            tmpl["intro_p1"].format(topic=topic, subject=norm_sub, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, t5=t5),
            tmpl["intro_p2"].format(topic=topic, subject=norm_sub, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, t5=t5)
        ],
        "II": [
            tmpl["lit_p1"].format(topic=topic, subject=norm_sub, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, t5=t5),
            tmpl["lit_p2"].format(topic=topic, subject=norm_sub, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, t5=t5)
        ],
        "III": [
            tmpl["method_p1"].format(topic=topic, subject=norm_sub, stage0=stage0, stage1=stage1, stage2=stage2, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, t5=t5),
            tmpl["method_p2"].format(topic=topic, subject=norm_sub, stage0=stage0, stage1=stage1, stage2=stage2, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, t5=t5)
        ],
        "IV": [
            tmpl["results_p1"].format(topic=topic, subject=norm_sub, metrics=metrics_str, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, t5=t5),
            tmpl["results_p2"].format(topic=topic, subject=norm_sub, metrics=metrics_str, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, t5=t5)
        ],
        "V": [
            tmpl["concl_p1"].format(topic=topic, subject=norm_sub, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, t5=t5),
            tmpl["concl_p2"].format(topic=topic, subject=norm_sub, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, t5=t5)
        ],
        "VI": [
            tmpl["future_p1"].format(topic=topic, subject=norm_sub, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, t5=t5),
            tmpl["future_p2"].format(topic=topic, subject=norm_sub, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4, t5=t5)
        ]
    }

    sections = paper.get("sections", [])
    for sec in sections:
        sec_num = sec.get("number", "")
        sec_text = " ".join(sec.get("paragraphs", [])).lower()
        has_mismatch = any(re.search(r'\b' + re.escape(term) + r'\b', sec_text) for term in forbidden)
        
        if has_mismatch and sec_num in template_section_map:
            logger.info("Mismatched CS terms detected in Section %s for %s paper. Regenerating section via %s template.", sec_num, norm_sub, norm_sub)
            sec["paragraphs"] = template_section_map[sec_num]

    return sanitize_and_validate_subject_content(paper, norm_sub, topic)

def sanitize_and_validate_subject_content(paper: dict, subject: str, topic: str):
    """
    Ensure non-CS papers do not contain misplaced computer science jargon.
    Sanitizes any leaked engineering buzzwords with authentic subject terminology.
    """
    if not paper or not isinstance(paper, dict) or "sections" not in paper:
        return paper

    norm_sub = normalize_subject_name(subject)
    if norm_sub == "Computer Science" or is_kannada_subject(subject):
        return paper

    topic_lower = topic.lower()
    # Permit terms that are legitimately part of the user's topic prompt
    forbidden = [t for t in NON_CS_MISMATCHED_TERMS if t not in topic_lower]

    sections = paper.get("sections", [])
    for sec in sections:
        cleaned_paras = []
        for p in sec.get("paragraphs", []):
            p_clean = p
            for term in forbidden:
                pattern = re.compile(r'\b' + re.escape(term) + r'\b', re.IGNORECASE)
                if term in ["kernel", "execution kernel"]:
                    p_clean = pattern.sub("analytical framework", p_clean)
                elif term in ["pipeline", "ingestion pipeline"]:
                    p_clean = pattern.sub("structured methodology", p_clean)
                elif term in ["throughput", "throughput in req/s"]:
                    p_clean = pattern.sub("operational capacity", p_clean)
                elif term in ["o(n log n)", "o(n)", "flops"]:
                    p_clean = pattern.sub("empirical rigor", p_clean)
                elif term in ["telemetry signals", "telemetry"]:
                    p_clean = pattern.sub("empirical metrics", p_clean)
                elif term in ["computational complexity"]:
                    p_clean = pattern.sub("methodological rigor", p_clean)
                elif term in ["latency in ms", "latency"]:
                    p_clean = pattern.sub("response duration", p_clean)
                elif term in ["synchronization barriers"]:
                    p_clean = pattern.sub("coordination protocols", p_clean)
                elif term in ["hardware accelerator"]:
                    p_clean = pattern.sub("analytical instrumentation", p_clean)
                else:
                    p_clean = pattern.sub("methodological protocol", p_clean)
            cleaned_paras.append(p_clean)
        sec["paragraphs"] = cleaned_paras

    return paper

def clean_and_parse_json(text: str):
    """Clean markdown code fences and parse JSON string."""
    try:
        cleaned = re.sub(r'^```json\s*', '', text.strip(), flags=re.MULTILINE)
        cleaned = re.sub(r'^```\s*', '', cleaned.strip(), flags=re.MULTILINE)
        cleaned = re.sub(r'```$', '', cleaned.strip(), flags=re.MULTILINE)
        return json.loads(cleaned)
    except Exception:
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                pass
        return None

# ================= EXTERNAL LLM API-FIRST ENGINE ================= #

def generate_paper_via_external_api(author1: str, author2: str, subject: str, topic: str):
    """
    Attempt to call external LLM APIs (Gemini, Anthropic, OpenAI, or Groq) if keys are provided.
    Distinguishes failure types:
      - Rate limit / quota exceeded (HTTP 429, or quota error messages) -> ("RATE_LIMIT", None)
      - Invalid/missing API key (HTTP 401/403 or auth failure)          -> ("AUTH_ERROR", None)
      - Network/timeout error                                           -> ("NETWORK_ERROR", None)
      - Any other unexpected error                                      -> ("UNKNOWN_ERROR", None)
      - Success                                                         -> ("SUCCESS", paper_data)
    Includes a retry-once-with-backoff for transient NETWORK_ERROR only.
    """
    is_kannada = is_kannada_subject(subject)
    norm_sub = normalize_subject_name(subject)
    topic_terms = extract_topic_terms(subject, topic, pad_defaults=False)
    # drop single words that are already part of a longer term (e.g. "machine", "learning" vs "machine learning")
    topic_terms = [
        t for t in topic_terms
        if not any(t.lower() != o.lower() and t.lower() in o.lower() for o in topic_terms)
    ]
    # curated topics keep their concept list as keywords; other topics let the AI choose its own keywords
    keywords_hint = ", ".join(f'"{t}"' for t in topic_terms) if len(topic_terms) >= 5 else \
        '"specific keyword 1", "specific keyword 2", "specific keyword 3", "specific keyword 4", "specific keyword 5"'
    # few terms found: add the topic itself and its main words so the topic-grounding check still works
    if len(topic_terms) < 4:
        _skip = {"using", "with", "from", "into", "that", "this", "their", "based", "towards", "toward", "through", "approach"}
        extras = [topic.strip().lower()] + [
            w for w in re.findall(r"[A-Za-z][A-Za-z\-]+", topic.lower()) if len(w) > 3 and w not in _skip
        ]
        for e in extras:
            if e and not any(e == t.lower() or (len(e.split()) == 1 and e in t.lower()) for t in topic_terms):
                topic_terms.append(e)
            if len(topic_terms) >= 6:
                break
    terms_list_str = ", ".join(f'"{t}"' for t in topic_terms)

    # Fetch real references BEFORE calling the language model
    real_refs = fetch_real_references(topic, norm_sub, count=10)
    has_real_refs = len(real_refs) >= 6

    if has_real_refs:
        ref_prompt_lines = []
        for idx, r in enumerate(real_refs, 1):
            raw_a = r.get("authors") or []
            if isinstance(raw_a, list):
                if len(raw_a) > 2:
                    a_str = f"{raw_a[0]} et al."
                elif len(raw_a) == 2:
                    a_str = f"{raw_a[0]} and {raw_a[1]}"
                elif raw_a:
                    a_str = raw_a[0]
                else:
                    a_str = "Unknown"
            else:
                a_str = str(raw_a)
            line = f"[{idx}] \"{r.get('title')}\", {a_str} ({r.get('year')})"
            abst = (r.get("abstract") or "").strip()
            if abst:
                line += f" — Abstract: {abst[:250]}..."
            ref_prompt_lines.append(line)
        refs_block_text = "\n".join(ref_prompt_lines)

        ref_prompt_requirement = f"""8. REFERENCES REQUIREMENT: Use ONLY the provided real bibliographic references [1] to [{len(real_refs)}]:
{refs_block_text}

MANDATORY CITATION RULES:
- Cite ONLY these references using [n] markers. Do not cite anything else.
- Describe each cited work only at the level its title and abstract support. Do not attribute specific results or numbers to a reference unless its abstract says so.
- Do NOT output a references list; the application will insert it.
- Spread the citations across the Introduction, Related Work, Methodology and Results sections."""
        schema_references_block = "[]"
    else:
        ref_prompt_requirement = f"""8. REFERENCES REQUIREMENT: Exactly 10 IEEE-style citations [1] to [10] referencing plausible papers, authors, and venues relevant to "{topic}". At least 3-4 references MUST explicitly cite and incorporate key terms from "{topic}"."""
        schema_references_block = """[
    "[1] Citation 1...",
    "[2] Citation 2...",
    "[3] Citation 3...",
    "[4] Citation 4...",
    "[5] Citation 5...",
    "[6] Citation 6...",
    "[7] Citation 7...",
    "[8] Citation 8...",
    "[9] Citation 9...",
    "[10] Citation 10..."
  ]"""

    # Check for configured API keys
    gemini_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY")
    openai_key = os.environ.get("OPENAI_API_KEY")
    groq_key = os.environ.get("GROQ_API_KEY")

    if not any([gemini_key, anthropic_key, openai_key, groq_key]):
        logger.info("No external LLM API keys configured in environment.")
        return "AUTH_ERROR", None

    language_instruction = (
        "CRITICAL REQUIREMENT: The user selected 'Kannada' as the subject. "
        "The entire paper (Title, Abstract, Keywords, Section Headings, Sections I through VI, and References) "
        "MUST BE WRITTEN ENTIRELY IN NATURAL, SCHOLARLY KANNADA SCRIPT (ಕನ್ನಡ ಲಿಪಿ). "
        "Use appropriate academic terminology in Kannada (e.g., ಪೀಠಿಕೆ, ಸಾಹಿತ್ಯ ಸಮೀಕ್ಷೆ, ಪ್ರಸ್ತಾವಿತ ವಿಧಾನ, ಫಲಿತಾಂಶಗಳು ಮತ್ತು ಚರ್ಚೆ, ಉಪಸಂಹಾರ, ಭವಿಷ್ಯದ ವ್ಯಾಪ್ತಿ ಮತ್ತು ಸಂಶೋಧನಾ ಸಾಧ್ಯತೆಗಳು, ಉಲ್ಲೇಖಗಳು)."
        if is_kannada else
        f"The paper must be written in standard academic English with rigorous scientific rigor for the discipline of {norm_sub}."
    )

    system_prompt = f"""You are a distinguished academic researcher and IEEE journal editor in {norm_sub}.
Generate a comprehensive, publication-grade research paper tightly grounded in the specific subject and topic provided.
Target depth: A full, multi-page paper (~3,800 to 4,500 words across 6 detailed sections) structured to fill ~5 pages of IEEE two-column formatting.

{language_instruction}

STRICT CONTENT & TOPIC-GROUNDING REQUIREMENTS:
1. Deeply weave these core terms/concepts from the topic throughout the paper: [{terms_list_str}]. Also add further concepts, methods and metrics of your own that genuinely belong to "{topic}".
2. At least 75-80% of sentences across the Abstract, Introduction, Related Work, Methodology, Results, Conclusion, and Future Scope MUST directly reference and discuss these topic-specific concepts — DO NOT write generic filler.
3. Every paragraph should be thorough (5-8 detailed sentences per paragraph). Introduction should contain 3-4 paragraphs; Methodology and Results should each contain 4 structured subsections labeled A, B, C, D.
4. EXPLICITLY FORBIDDEN: Generic filler phrases, and generic systems-engineering jargon (distributed workload scheduling, fault-tolerant execution pipelines, memory access pattern optimization, GPU clusters, etc.) unless the topic "{topic}" is itself about those things. Stay strictly on what the topic is actually about.
5. METHODOLOGY REQUIREMENT: The Proposed Methodology section must describe an authentic, plausible technical approach specific to "{topic}" and {norm_sub} divided into 4 structured subsections.
6. RESULTS & METRICS REQUIREMENT: The Results and Discussion section must report concrete metrics that make empirical sense for "{topic}" and {norm_sub} (e.g. inference latency for CS, Cohen's d/MBI for Psychology, ROI/Likert for Management, biodegradation % for Environmental Science, elasticity for Economics).
7. SECTION STRUCTURE: Exactly 6 numbered sections are required:
   I. INTRODUCTION
   II. RELATED WORK / LITERATURE SURVEY
   III. PROPOSED METHODOLOGY
   IV. RESULTS AND DISCUSSION
   V. CONCLUSION
   VI. FUTURE SCOPE
{ref_prompt_requirement}
9. KEYWORDS: provide 5-6 distinct keywords specific to the topic (no duplicates, no single generic words like "machine" or "learning" on their own).

Output ONLY valid, parseable JSON matching the following schema without any markdown wrapping:
{{
  "title": "A clean academic title that rephrases the topic: keep the topic's own key words and do NOT add a subtitle about unrelated concepts",
  "extracted_topic_terms": [{terms_list_str}],
  "authors": [
    {{
      "name": "{author1}",
      "affiliation": "Department of {norm_sub}, Advanced Research Institute",
      "city_country": "Bangalore, India",
      "email": "author1@institution.edu"
    }}{f', {{"name": "{author2}", "affiliation": "Department of {norm_sub}, Institute of Technology & Research", "city_country": "New Delhi, India", "email": "author2@institution.edu"}}' if author2 else ''}
  ],
  "abstract": "A comprehensive 4-6 sentence academic abstract detailing the specific challenge of {topic}, the proposed technical approach, key measured metrics, and domain impact.",
  "keywords": [{keywords_hint}],
  "sections": [
    {{
      "number": "I",
      "heading": "{"ಪೀಠಿಕೆ" if is_kannada else "INTRODUCTION"}",
      "paragraphs": [
        "First comprehensive paragraph introducing {topic} background and technical scope...",
        "Second paragraph detailing structural challenges and operational bottlenecks in prior methods...",
        "Third paragraph formulating precise research objectives and theoretical grounding...",
        "Fourth paragraph outlining paper organization and primary methodological contributions..."
      ]
    }},
    {{
      "number": "II",
      "heading": "{"ಸಾಹಿತ್ಯ ಸಮೀಕ್ಷೆ ಮತ್ತು ಸಂಬಂಧಿತ ಕಾರ್ಯಗಳು" if is_kannada else "RELATED WORK / LITERATURE SURVEY"}",
      "paragraphs": [
        "First paragraph critically analyzing foundational literature in {norm_sub} [1], [2]...",
        "Second paragraph reviewing contemporary algorithmic and empirical paradigms [3], [4]...",
        "Third paragraph delineating key research gaps and differentiating the proposed framework [5], [6]..."
      ]
    }},
    {{
      "number": "III",
      "heading": "{"ಪ್ರಸ್ತಾವಿತ ವಿಧಾನ ಮತ್ತು ಕಾರ್ಯವಿಧಾನ" if is_kannada else "PROPOSED METHODOLOGY"}",
      "paragraphs": [
        "A. Technical Ingestion and System Formulation: Detailed stage description...",
        "B. Algorithmic and Empirical Execution Protocols: Core mechanisms...",
        "C. Parameter Optimization and Operational Tuning: Governing equations and constraints...",
        "D. Experimental Testbed Setup and Baseline Controls: Rigorous validation setup..."
      ]
    }},
    {{
      "number": "IV",
      "heading": "{"ಫಲಿತಾಂಶಗಳು ಮತ್ತು ವಿಶ್ಲೇಷಣೆ" if is_kannada else "RESULTS AND DISCUSSION"}",
      "paragraphs": [
        "A. Quantitative Benchmark Performance: Detailed metrics and statistical findings [7], [8]...",
        "B. Comparative Baseline Analysis: Speedup, accuracy, and operational trade-offs...",
        "C. Component Ablation and Factor Sensitivity: Isolating key mechanism impacts...",
        "D. Robustness Profiling and Error Diagnostics: Stress tests and edge-case behaviors..."
      ]
    }},
    {{
      "number": "V",
      "heading": "{"ಉಪಸಂಹಾರ" if is_kannada else "CONCLUSION"}",
      "paragraphs": [
        "First paragraph synthesizing primary contributions, empirical validations, and core findings...",
        "Second paragraph summarizing architectural advantages and operational impact on the discipline."
      ]
    }},
    {{
      "number": "VI",
      "heading": "{"ಭವಿಷ್ಯದ ವ್ಯಾಪ್ತಿ ಮತ್ತು ಸಂಶೋಧನಾ ಸಾಧ್ಯತೆಗಳು" if is_kannada else "FUTURE SCOPE"}",
      "paragraphs": [
        "First paragraph exploring prospective technical enhancements, automation pipelines, and emergent architectures...",
        "Second paragraph detailing cross-domain extensions, large-scale deployments, and unresolved open questions."
      ]
    }}
  ],
  "references": {schema_references_block}
}}"""

    user_query = f"Generate a tightly-grounded IEEE research paper.\nSubject: {norm_sub}\nTopic: {topic}\nPrimary Author: {author1}\nSecondary Author: {author2 or 'None'}\nKey Technical Concepts to Focus On: {', '.join(topic_terms)}"
    if has_real_refs:
        user_query += f"\n\nReal Academic References to Cite ([1] to [{len(real_refs)}]):\n{refs_block_text}\n(Rules: Cite ONLY these references using [n] markers, describe each cited work only at the level its title/abstract supports, do NOT output a references list, and spread citations across Introduction, Related Work, Methodology and Results)."

    def call_api_endpoint(provider_name, make_request_fn):
        """
        Execute API call with error classification and single-retry backoff on transient network errors.
        Returns (status: str, parsed_json_or_none)
        """
        response = None
        for attempt in range(2):
            try:
                response = make_request_fn()
                if response is not None and response.status_code in (500, 502, 503, 504) and attempt == 0:
                    logger.warning("Transient HTTP %d from %s. Retrying once after 2-second backoff...", response.status_code, provider_name)
                    time.sleep(2)
                    continue
                break
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError, requests.exceptions.RequestException) as e:
                if attempt == 0:
                    logger.warning("Transient network error calling %s: %s. Retrying once after 2-second backoff...", provider_name, e)
                    time.sleep(2)
                else:
                    logger.error("Network retry failed for %s: %s", provider_name, e)
                    return "NETWORK_ERROR", None
            except Exception as e:
                logger.error("Unexpected exception executing request to %s: %s", provider_name, e)
                return "UNKNOWN_ERROR", None

        if response is None:
            return "NETWORK_ERROR", None

        status_code = response.status_code
        resp_text = response.text

        # 1. Check Rate Limit / Quota Exceeded (HTTP 429 or quota error strings)
        rate_limit_indicators = ["resource_exhausted", "rate_limit", "insufficient_quota", "quota_exceeded", "too many requests"]
        if status_code == 429 or any(ind in resp_text.lower() for ind in rate_limit_indicators):
            logger.warning("Rate limit / quota exceeded for provider %s (HTTP %s): %s", provider_name, status_code, resp_text[:200])
            return "RATE_LIMIT", None

        # 2. Check Auth / Missing / Invalid Key (HTTP 401, 403 or specific auth errors)
        auth_indicators = ["api_key_invalid", "invalid_api_key", "permission_denied", "api key not valid", "unauthorized", "invalid x-api-key"]
        if status_code in (401, 403) or (status_code == 400 and any(ind in resp_text.lower() for ind in auth_indicators)):
            logger.warning("Authentication / API key error for provider %s (HTTP %s): %s", provider_name, status_code, resp_text[:200])
            return "AUTH_ERROR", None

        # 3. Check Success (HTTP 200)
        if status_code == 200:
            try:
                data = response.json()
                raw_text = ""
                if provider_name == "Google Gemini":
                    raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
                elif provider_name == "Anthropic Claude":
                    raw_text = data["content"][0]["text"]
                elif provider_name in ("OpenAI GPT", "Groq Llama"):
                    raw_text = data["choices"][0]["message"]["content"]

                parsed = clean_and_parse_json(raw_text)
                if parsed and isinstance(parsed, dict) and "title" in parsed and "sections" in parsed:
                    parsed["generator_provider"] = provider_name
                    return "SUCCESS", parsed
                else:
                    logger.warning("Failed to parse valid research paper JSON from %s response.", provider_name)
                    return "UNKNOWN_ERROR", None
            except Exception as parse_err:
                logger.warning("JSON decode error from %s response: %s", provider_name, parse_err)
                return "UNKNOWN_ERROR", None

        # 4. Other Unexpected Error
        logger.warning("Provider %s returned HTTP status %s: %s", provider_name, status_code, resp_text[:200])
        return "UNKNOWN_ERROR", None

    last_failure_status = "UNKNOWN_ERROR"

    # --- 1. Attempt Google Gemini ---
    if gemini_key:
        logger.info("Attempting external generation via Google Gemini API...")
        def gemini_request():
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
            payload = {
                "contents": [
                    {"role": "user", "parts": [{"text": system_prompt + "\n\n" + user_query}]}
                ],
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "temperature": 0.35
                }
            }
            return requests.post(url, json=payload, timeout=45)

        status, paper = call_api_endpoint("Google Gemini", gemini_request)
        if status == "SUCCESS" and paper:
            return handle_keyword_density_and_return(paper, "Google Gemini", system_prompt, user_query, topic_terms, real_refs)
        last_failure_status = status

    # --- 2. Attempt Anthropic Claude ---
    if anthropic_key:
        logger.info("Attempting external generation via Anthropic Claude API...")
        def anthropic_request():
            url = "https://api.anthropic.com/v1/messages"
            headers = {
                "x-api-key": anthropic_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            }
            payload = {
                "model": "claude-3-5-sonnet-20241022",
                "max_tokens": 4000,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_query}]
            }
            return requests.post(url, headers=headers, json=payload, timeout=45)

        status, paper = call_api_endpoint("Anthropic Claude", anthropic_request)
        if status == "SUCCESS" and paper:
            return handle_keyword_density_and_return(paper, "Anthropic Claude", system_prompt, user_query, topic_terms, real_refs)
        last_failure_status = status

    # --- 3. Attempt OpenAI GPT ---
    if openai_key:
        logger.info("Attempting external generation via OpenAI GPT API...")
        def openai_request():
            url = "https://api.openai.com/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {openai_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": "gpt-4o-mini",
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_query}
                ],
                "temperature": 0.4
            }
            return requests.post(url, headers=headers, json=payload, timeout=45)

        status, paper = call_api_endpoint("OpenAI GPT", openai_request)
        if status == "SUCCESS" and paper:
            return handle_keyword_density_and_return(paper, "OpenAI GPT", system_prompt, user_query, topic_terms, real_refs)
        last_failure_status = status

    # --- 4. Attempt Groq Llama ---
    if groq_key:
        logger.info("Attempting external generation via Groq Llama API...")
        def groq_request():
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {groq_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": "llama-3.3-70b-versatile",
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_query}
                ],
                "temperature": 0.4
            }
            return requests.post(url, headers=headers, json=payload, timeout=35)

        status, paper = call_api_endpoint("Groq Llama", groq_request)
        if status == "SUCCESS" and paper:
            return handle_keyword_density_and_return(paper, "Groq Llama", system_prompt, user_query, topic_terms, real_refs)
        last_failure_status = status

    return last_failure_status, None

def paper_has_figures_or_tables(paper_data: dict) -> bool:
    """Check if the paper contains any figures, tables, or visuals."""
    if not paper_data or not isinstance(paper_data, dict):
        return False
    if paper_data.get("results_visual"):
        return True
    if paper_data.get("figures") or paper_data.get("tables"):
        return True
    for sec in paper_data.get("sections", []):
        if not isinstance(sec, dict):
            continue
        if sec.get("visual") or sec.get("figures") or sec.get("tables") or sec.get("table"):
            return True
    return False


def sentence_refers_to_figure_or_table(sentence: str) -> bool:
    """Check if a sentence refers to a non-existent figure or table."""
    if not sentence or not isinstance(sentence, str):
        return False

    # 1. Figure / Fig references
    if re.search(r'\b(?:Figs?\.?|Figures?)\b', sentence, re.I):
        return True

    # 2. In / see / from / shown in Table
    if re.search(r'\b(?:in|see|from|per|shown in|summarized in|presented in|depicted in|given in|listed in|detailed in|illustrates? in)\s+(?:the\s+)?tables?\b', sentence, re.I):
        return True

    # 3. Table below / Table above
    if re.search(r'\btables?\s+(?:below|above)\b', sentence, re.I):
        return True

    # 4. Standalone Table (e.g. Table 1, Table III, Table IV, Table summarizes)
    # Exclude common data structures and compound phrases: hash table, lookup table, routing table, symbol table, etc.
    table_matches = list(re.finditer(r'\bTables?\b', sentence))
    for m in table_matches:
        start = m.start()
        prefix = sentence[max(0, start - 20):start].lower()
        if any(prefix.endswith(ds) for ds in ["hash ", "lookup ", "symbol ", "truth ", "routing ", "page ", "decision ", "water ", "pivot ", "times "]):
            continue
        return True

    return False


def strip_figure_and_table_sentences(text: str) -> str:
    """
    Strip any sentence from text that refers to 'Fig.' or 'Table'.
    Preserves abbreviations like 'et al.', 'e.g.', 'i.e.', 'vs.', 'Dr.', etc.
    Does not strip sentences containing domain terms like 'hash table', 'lookup table', etc.
    """
    if not text or not isinstance(text, str):
        return text

    placeholder_map = {}

    def replace_token(match):
        token = f"__TOKEN_{len(placeholder_map)}__"
        placeholder_map[token] = match.group(0)
        return token

    # Protect abbreviations with periods
    abbr_pattern = re.compile(
        r'\b(?:Figs?|Figures?|et\s+al|e\.g|i\.e|vs|Dr|Prof|approx|dept|vol|no|ref|refs)\.',
        re.IGNORECASE
    )
    protected_text = abbr_pattern.sub(replace_token, text)

    # Protect decimals e.g. 6.42 or 0.0001 or 46.8%
    decimal_pattern = re.compile(r'\b\d+\.\d+\b')
    protected_text = decimal_pattern.sub(replace_token, protected_text)

    # Split on sentence boundaries: sentence-ending punctuation followed by whitespace
    raw_sentences = re.split(r'(?<=[.!?])\s+', protected_text)

    kept_sentences = []
    for raw_s in raw_sentences:
        s = raw_s
        for token, original in placeholder_map.items():
            s = s.replace(token, original)
        s_clean = s.strip()

        if not s_clean:
            continue

        if sentence_refers_to_figure_or_table(s_clean):
            continue

        kept_sentences.append(s_clean)

    return " ".join(kept_sentences)


def sanitize_figure_and_table_references(paper_data: dict) -> dict:
    """
    In AI mode strip any sentence that refers to 'Fig.' or 'Table'
    when the paper contains no figures or tables.
    """
    if not paper_data or not isinstance(paper_data, dict):
        return paper_data

    if paper_has_figures_or_tables(paper_data):
        return paper_data

    # Sanitize abstract
    if "abstract" in paper_data and isinstance(paper_data["abstract"], str):
        cleaned_abstract = strip_figure_and_table_sentences(paper_data["abstract"])
        if cleaned_abstract:
            paper_data["abstract"] = cleaned_abstract

    # Sanitize sections
    if "sections" in paper_data and isinstance(paper_data["sections"], list):
        for sec in paper_data["sections"]:
            if not isinstance(sec, dict):
                continue
            if "paragraphs" in sec and isinstance(sec["paragraphs"], list):
                new_paragraphs = []
                for p in sec["paragraphs"]:
                    if isinstance(p, str):
                        cleaned_p = strip_figure_and_table_sentences(p)
                        if cleaned_p:
                            new_paragraphs.append(cleaned_p)
                    else:
                        new_paragraphs.append(p)
                if new_paragraphs:
                    sec["paragraphs"] = new_paragraphs

    return paper_data


def apply_references_to_paper(paper_dict: dict, real_refs: list) -> dict:
    """
    Apply real formatted references and metadata to generated paper.
    If >= 6 real references: overwrites references, sets references_verified=True and references_source.
    If < 6 real references: keeps AI-generated references and sets references_verified=False.
    """
    if not paper_dict or not isinstance(paper_dict, dict):
        return paper_dict
    if real_refs and len(real_refs) >= 6:
        formatted_refs = [format_ieee_reference(r, i + 1) for i, r in enumerate(real_refs)]
        paper_dict["references"] = formatted_refs
        paper_dict["references_verified"] = True
        paper_dict["references_source"] = real_refs[0].get("source", "Semantic Scholar")
    else:
        paper_dict["references_verified"] = False
        paper_dict["references_source"] = None
    return paper_dict

def handle_keyword_density_and_return(paper_dict: dict, provider_name: str, system_prompt: str, user_query: str, topic_terms: list, real_refs: list = None):
    """
    Validate keyword density of LLM-generated paper and re-prompt if necessary.
    """
    is_valid, pass_ratio, details = validate_keyword_density(paper_dict, topic_terms)
    if is_valid:
        logger.info("LLM generation passed keyword density validation (%s%%).", round(pass_ratio * 100, 1))
        applied = apply_references_to_paper(paper_dict, real_refs)
        if not paper_has_figures_or_tables(applied):
            applied = sanitize_figure_and_table_references(applied)
        return "SUCCESS", applied

    logger.warning("LLM draft failed keyword density check (%s%%). Re-prompting for deeper topic grounding...", round(pass_ratio * 100, 1))
    reprompt_query = (
        f"{user_query}\n\n"
        f"CRITICAL RE-PROMPT INSTRUCTION: The previous draft was too generic ({pass_ratio:.1%} sections passed topic keyword density). "
        f"Rewrite the research paper to be substantively and explicitly about: {', '.join(topic_terms)}. "
        f"Ensure every single section (Introduction, Related Work, Methodology, Results, Conclusion) explicitly details "
        f"and analyzes these exact concepts with authentic domain techniques, plausible methodology, and relevant domain metrics."
    )

    gemini_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if provider_name == "Google Gemini" and gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
            payload = {
                "contents": [
                    {"role": "user", "parts": [{"text": system_prompt + "\n\n" + reprompt_query}]}
                ],
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "temperature": 0.35
                }
            }
            res = requests.post(url, json=payload, timeout=45)
            if res.status_code == 200:
                raw_text = res.json()["candidates"][0]["content"]["parts"][0]["text"]
                parsed = clean_and_parse_json(raw_text)
                if parsed:
                    parsed["generator_provider"] = provider_name
                    applied = apply_references_to_paper(parsed, real_refs)
                    if not paper_has_figures_or_tables(applied):
                        applied = sanitize_figure_and_table_references(applied)
                    return "SUCCESS", applied
        except Exception as e:
            logger.warning("Re-prompting Gemini encountered error: %s", e)

    applied = apply_references_to_paper(paper_dict, real_refs)
    if not paper_has_figures_or_tables(applied):
        applied = sanitize_figure_and_table_references(applied)
    return "SUCCESS", applied

# ================= FALLBACK GROUNDED ACADEMIC ENGINES ================= #

def generate_fallback_kannada_paper(author1: str, author2: str, subject: str, topic: str):
    """
    Generate an authentic, rich Kannada research paper tightly grounded in the specific topic
    using the recursive Context-Free Grammar (CFG) engine with Concept Pool entity persistence
    and qualitative literary critique.
    """
    topic_terms = extract_topic_terms(subject, topic)
    cfg_paper = cfg_generator.generate_kannada_paper_cfg(author1, author2, subject, topic, topic_terms)

    paper = {
        "title": cfg_paper["title"],
        "extracted_topic_terms": topic_terms,
        "authors": cfg_paper["authors"],
        "abstract": cfg_paper["abstract"],
        "keywords": cfg_paper["keywords"],
        "sections": cfg_paper["sections"],
        "references": cfg_paper["references"],
        "concept_pool": cfg_paper.get("concept_pool", {})
    }
    return attach_visual_to_paper(paper, subject=subject, topic=topic)

def generate_fallback_english_paper(author1: str, author2: str, subject: str, topic: str):
    """
    Generate an authentic, high-quality IEEE research paper in English tightly grounded
    in the specific topic and subject terms, using a SCIgen-style recursive Context-Free Grammar (CFG)
    architecture with a pre-generated Concept Pool symbol table, multi-alternative production rules,
    domain-specific terminal word banks, and dynamic reference generation.
    """
    norm_sub = normalize_subject_name(subject)
    topic_terms = extract_topic_terms(subject, topic)

    # Generate complete paper structure via recursive CFG and Concept Pool
    cfg_paper = cfg_generator.generate_english_paper_cfg(author1, author2, norm_sub, topic, topic_terms)

    paper = {
        "title": cfg_paper["title"],
        "extracted_topic_terms": topic_terms,
        "authors": cfg_paper["authors"],
        "abstract": cfg_paper["abstract"],
        "keywords": cfg_paper["keywords"],
        "sections": cfg_paper["sections"],
        "references": cfg_paper["references"],
        "concept_pool": cfg_paper.get("concept_pool", {})
    }
    return attach_visual_to_paper(paper, subject=norm_sub, topic=topic)

# ================= EXACT TITLE (use the user's topic as the paper title) ================= #

_TITLE_SMALL_WORDS = {"a", "an", "the", "and", "but", "or", "nor", "for", "of", "in", "on", "at", "to", "by", "as", "vs", "via", "per"}
_TITLE_ACRONYMS = {
    "ai": "AI", "ml": "ML", "dl": "DL", "nlp": "NLP", "iot": "IoT", "gpu": "GPU", "cpu": "CPU", "api": "API",
    "sql": "SQL", "ocr": "OCR", "gps": "GPS", "cnn": "CNN", "rnn": "RNN", "lstm": "LSTM", "llm": "LLM",
    "gdp": "GDP", "hr": "HR", "erp": "ERP", "crm": "CRM", "ui": "UI", "ux": "UX", "pdf": "PDF", "qr": "QR",
    "rfid": "RFID", "svm": "SVM", "bert": "BERT", "gan": "GAN", "vr": "VR", "ar": "AR", "gst": "GST",
    "covid-19": "COVID-19", "5g": "5G", "3d": "3D", "ieee": "IEEE", "sms": "SMS", "atm": "ATM",
}


def format_topic_as_title(topic: str) -> str:
    """
    Turn the user's topic into the paper title with minimal changes:
    tidy spaces, Title Case, keep acronyms (AI, IoT, NLP...) and words the user already capitalised.
    Kannada-script topics are left exactly as typed.
    """
    base = re.sub(r"\s+", " ", (topic or "").strip())
    if not base:
        return "Untitled Research Paper"
    if any("\u0C80" <= ch <= "\u0CFF" for ch in base):
        return base
    if base.isupper():
        base = base.lower()

    words = base.split(" ")
    last = len(words) - 1
    out = []
    for i, w in enumerate(words):
        low = w.lower()
        if low in _TITLE_ACRONYMS:
            out.append(_TITLE_ACRONYMS[low])
        elif any(c.isupper() for c in w[1:]):
            out.append(w)  # already an acronym / mixed-case word such as "IoT"
        elif 0 < i < last and low in _TITLE_SMALL_WORDS:
            out.append(low)
        else:
            out.append("-".join(part[:1].upper() + part[1:] for part in w.split("-")))
    return " ".join(out)

# ================= MAIN GENERATION ENTRYPOINT ================= #

def generate_paper(author1: str, author2: str, subject: str, topic: str, use_ai: bool = True):
    """
    Main entry point for generating paper.
    If use_ai is True:
        Tries external LLM first; if API call fails or encounters errors, falls back to rule-based engine.
        Sets engine_used='api' on success, or engine_used='fallback' on failure.
    If use_ai is False:
        Skips external LLM API entirely and directly generates paper via rule-based template engine.
        Sets engine_used='fallback' and generation_note='Generated using rule-based template engine (user selected).'
    Applies topic-specific term grounding, keyword-density validation, and mismatch sanitization.
    """
    author1 = author1.strip() if author1 else "Primary Researcher"
    author2 = author2.strip() if author2 else ""
    subject = subject.strip() if subject else "Computer Science"
    topic = topic.strip() if topic else "Modern Advancements in Academic Research"

    norm_sub = normalize_subject_name(subject)
    topic_terms = extract_topic_terms(norm_sub, topic)

    if use_ai:
        # 1. Try external LLM API
        status, paper_data = generate_paper_via_external_api(author1, author2, norm_sub, topic)

        if status == "SUCCESS" and paper_data:
            provider = paper_data.get("generator_provider", "External LLM")
            paper_data["generator_engine"] = f"LLM API ({provider})"
            paper_data["engine_used"] = "api"
            paper_data["generation_note"] = "Generated via AI"
            paper_data["extracted_topic_terms"] = topic_terms
            logger.info("Successfully generated paper via %s for topic: '%s'.", paper_data["generator_engine"], topic)
        else:
            # Fallback triggering with explicit reason logging and note
            logger.warning("External LLM call failed with status '%s'. Falling back to rule-based engine.", status)

            if is_kannada_subject(norm_sub):
                paper_data = generate_fallback_kannada_paper(author1, author2, norm_sub, topic)
                paper_data["generator_engine"] = "ResearchGenie Kannada Academic Engine (IEEE Standard)"
                paper_data["references_verified"] = False
                paper_data["references_source"] = None
            else:
                paper_data = generate_fallback_english_paper(author1, author2, norm_sub, topic)
                paper_data["generator_engine"] = "ResearchGenie Academic Engine (IEEE Standard)"
                paper_data["references_verified"] = False
                paper_data["references_source"] = None

            paper_data["engine_used"] = "fallback"
            paper_data["generation_note"] = "AI generation failed — used rule-based fallback"
    else:
        # User selected rule-based generation (offline) - skip external API
        logger.info("Generating paper via rule-based template engine (user selected offline mode) for topic: '%s'.", topic)
        if is_kannada_subject(norm_sub):
            paper_data = generate_fallback_kannada_paper(author1, author2, norm_sub, topic)
            paper_data["generator_engine"] = "ResearchGenie Kannada Academic Engine (Rule-Based Offline)"
            paper_data["references_verified"] = False
            paper_data["references_source"] = None
        else:
            paper_data = generate_fallback_english_paper(author1, author2, norm_sub, topic)
            paper_data["generator_engine"] = "ResearchGenie Academic Engine (Rule-Based Offline)"
            paper_data["references_verified"] = False
            paper_data["references_source"] = None

        paper_data["engine_used"] = "fallback"
        paper_data["generation_note"] = "Generated using rule-based template engine (user selected)."

    # 1.5 Ensure Kannada papers have genuine Kannada references if external API returned English references
    if is_kannada_subject(norm_sub) and paper_data and "references" in paper_data:
        kannada_unicode_range = range(0x0C80, 0x0CFF + 1)
        has_kannada_refs = any(any(ord(c) in kannada_unicode_range for c in str(ref)) for ref in paper_data.get("references", []))
        if not has_kannada_refs:
            fallback_kannada = generate_fallback_kannada_paper(author1, author2, norm_sub, topic)
            paper_data["references"] = fallback_kannada["references"]

    # 2. Check and regenerate any mismatched sections & sanitize non-CS domains
    paper_data = check_and_regenerate_mismatched_sections(paper_data, norm_sub, topic)

    # 3. Self-validation check: Keyword density
    is_valid, pass_ratio, details = validate_keyword_density(paper_data, topic_terms)
    paper_data["keyword_density_pass"] = is_valid
    paper_data["keyword_density_ratio"] = round(pass_ratio * 100, 1)

    # 4. Conditional IEEE visualization attachment (Results & Discussion)
    paper_data = attach_visual_to_paper(paper_data, subject=norm_sub, topic=topic)

    # In AI mode strip any sentence that refers to "Fig." or "Table" when the paper contains no figures or tables
    if use_ai and not paper_has_figures_or_tables(paper_data):
        paper_data = sanitize_figure_and_table_references(paper_data)

    # strip explanatory notes the AI sometimes appends to references, e.g. "(Discusses ...)"
    if paper_data and isinstance(paper_data.get("references"), list):
        paper_data["references"] = [
            re.sub(r"\s*\([^()]{25,}\.\)\s*$", "", str(ref)).strip()
            for ref in paper_data["references"]
        ]

    if paper_data and isinstance(paper_data, dict):
        if "references_verified" not in paper_data:
            paper_data["references_verified"] = False
            paper_data["references_source"] = None
    # Use the user's own topic as the title (no AI-invented subtitle)
    paper_data["title"] = format_topic_as_title(topic)
    return paper_data
