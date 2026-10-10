import unittest
import json
import os
import requests
from unittest.mock import patch, MagicMock
from app import app
from database import init_db, get_db_connection
from llm_service import (
    extract_topic_terms,
    validate_keyword_density,
    generate_paper,
    generate_paper_via_external_api,
    generate_fallback_english_paper,
    generate_fallback_kannada_paper,
    sanitize_and_validate_subject_content,
    check_and_regenerate_mismatched_sections
)
from cfg_engine import cfg_generator, run_coherence_pass, generate_metric_clause
from plagiarism_service import (
    check_plagiarism,
    get_academic_status,
    ORIGINALITY_THRESHOLDS
)

class ResearchGenieTestCase(unittest.TestCase):
    def setUp(self):
        # Configure app for testing
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test_secret_key'
        self.client = app.test_client()
        
        # Clean users table for deterministic test runs
        conn = get_db_connection()
        conn.execute("DELETE FROM users WHERE username LIKE 'test_%' OR username = 'dr_rajesh'")
        conn.commit()
        conn.close()

    def test_01_signup_and_login_flow(self):
        """Test signup, session creation, and duplicate handling."""
        # 1. Signup with mismatching passwords
        res = self.client.post('/api/auth/signup', json={
            'username': 'dr_rajesh',
            'email': 'rajesh@iisc.ac.in',
            'password': 'password123',
            'confirmPassword': 'different_password'
        })
        self.assertEqual(res.status_code, 400)
        data = res.get_json()
        self.assertFalse(data['success'])
        self.assertIn('match', data['message'].lower())

        # 2. Valid Signup
        res = self.client.post('/api/auth/signup', json={
            'username': 'dr_rajesh',
            'email': 'rajesh@iisc.ac.in',
            'password': 'password123',
            'confirmPassword': 'password123'
        })
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['user']['username'], 'dr_rajesh')

        # 3. Check Session /me endpoint
        res = self.client.get('/api/auth/me')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['authenticated'])
        self.assertEqual(data['user']['username'], 'dr_rajesh')

        # 4. Logout
        res = self.client.post('/api/auth/logout')
        self.assertEqual(res.status_code, 200)

        # 5. Check Session /me after logout
        res = self.client.get('/api/auth/me')
        data = res.get_json()
        self.assertFalse(data['authenticated'])

        # 6. Login with valid credentials
        res = self.client.post('/api/auth/login', json={
            'identifier': 'rajesh@iisc.ac.in',
            'password': 'password123'
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['user']['username'], 'dr_rajesh')

    def test_02_subjects_endpoint(self):
        """Test that subjects list contains all required fields and Kannada."""
        res = self.client.get('/api/subjects')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        subjects = data['subjects']
        subject_names = [s['name'] for s in subjects]
        
        # Verify required subjects are present
        for expected in ['Computer Science', 'Management', 'Social Science', 'Kannada', 'Commerce', 'Psychology', 'Environmental Science', 'Economics']:
            self.assertIn(expected, subject_names)

    def test_03_generate_paper_english_ieee(self):
        """Test IEEE paper generation in English with all standard sections."""
        res = self.client.post('/api/generate-paper', json={
            'author1': 'Dr. Rajesh Sharma',
            'author2': 'Prof. Emily Vance',
            'subject': 'Computer Science',
            'topic': 'Quantum-Resistant Cryptography in Distributed Cloud Systems',
            'use_ai': False
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        paper = data['paper']

        # Verify IEEE components:
        # 1. Title
        self.assertIn('title', paper)
        self.assertTrue(len(paper['title']) > 5)

        # 2. Authors
        self.assertEqual(len(paper['authors']), 2)
        self.assertEqual(paper['authors'][0]['name'], 'Dr. Rajesh Sharma')
        self.assertEqual(paper['authors'][1]['name'], 'Prof. Emily Vance')

        # 3. Abstract
        self.assertIn('abstract', paper)
        self.assertTrue(len(paper['abstract']) > 50)

        # 4. Keywords
        self.assertTrue(len(paper['keywords']) >= 4)

        # 5-10. Sections I to VI (including VI. FUTURE SCOPE)
        self.assertEqual(len(paper['sections']), 6)
        section_headings = [s['heading'].upper() for s in paper['sections']]
        self.assertTrue(any('INTRODUCTION' in h for h in section_headings))
        self.assertTrue(any('RELATED' in h or 'LITERATURE' in h for h in section_headings))
        self.assertTrue(any('METHODOLOGY' in h or 'PROPOSED' in h for h in section_headings))
        self.assertTrue(any('RESULTS' in h or 'DISCUSSION' in h for h in section_headings))
        self.assertTrue(any('CONCLUSION' in h for h in section_headings))
        self.assertTrue(any('FUTURE' in h for h in section_headings))

        # 11. References (Exactly 10)
        self.assertEqual(len(paper['references']), 10)
        self.assertTrue(paper['references'][0].startswith('[1]'))

    def test_04_generate_paper_kannada_script(self):
        """Test IEEE paper generation in Kannada script when subject is Kannada."""
        res = self.client.post('/api/generate-paper', json={
            'author1': 'ಪ್ರೊ. ರಮೇಶ್ ಕುಮಾರ್',
            'author2': 'ಡಾ. ಶ್ರುತಿ ಗೌಡ',
            'subject': 'Kannada',
            'topic': 'ಕನ್ನಡ ಸಾಹಿತ್ಯದಲ್ಲಿ ವಚನ ಚಳವಳಿಯ ಸಾಮಾಜಿಕ ಹಾಗೂ ಸಾಂಸ್ಕೃತಿಕ ಪ್ರಭಾವ',
            'use_ai': False
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        paper = data['paper']

        # Verify Kannada script presence in Title, Abstract, Headings, and References
        kannada_unicode_range = range(0x0C80, 0x0CFF + 1)
        def contains_kannada(text):
            return any(ord(char) in kannada_unicode_range for char in str(text))

        self.assertTrue(contains_kannada(paper['title']), "Title must contain Kannada script")
        self.assertTrue(contains_kannada(paper['abstract']), "Abstract must contain Kannada script")
        self.assertTrue(contains_kannada(paper['keywords'][0]), "Keywords must contain Kannada script")
        self.assertEqual(len(paper['sections']), 6, "Must contain 6 sections")
        self.assertTrue(contains_kannada(paper['sections'][0]['heading']), "Section headings must contain Kannada script")
        self.assertEqual(len(paper['references']), 10, "Must contain 10 references")
        self.assertTrue(contains_kannada(paper['references'][0]), "References must contain Kannada script")

    def test_05_topic_grounding_and_term_extraction(self):
        """Test that topic terms are extracted and woven into body sections without generic filler."""
        subject = "Computer Science"
        topic = "Transformer Architecture Optimization for Edge AI Computing"
        
        # 1. Test term extraction
        terms = extract_topic_terms(subject, topic)
        self.assertTrue(len(terms) >= 5, f"Expected >= 5 terms, got {len(terms)}: {terms}")
        self.assertTrue(any("attention" in t.lower() or "quantization" in t.lower() or "pruning" in t.lower() or "edge" in t.lower() for t in terms))

        # 2. Test generation through API
        res = self.client.post('/api/generate-paper', json={
            'author1': 'Dr. Alan Turing',
            'author2': 'Dr. Ada Lovelace',
            'subject': subject,
            'topic': topic,
            'use_ai': False
        })
        self.assertEqual(res.status_code, 200)
        paper = res.get_json()['paper']

        # 3. Check keyword density validation
        is_valid, pass_ratio, details = validate_keyword_density(paper, terms)
        self.assertTrue(is_valid, f"Paper failed keyword density validation. Ratio: {pass_ratio}, details: {details}")
        self.assertGreaterEqual(pass_ratio, 0.70)

        # 4. Check specific technical concepts in body sections
        full_body_text = " ".join([
            s['heading'] + " " + " ".join(s.get('paragraphs', []))
            for s in paper.get('sections', [])
        ]).lower()

        # Verify key domain concepts appear across the text
        self.assertTrue("attention" in full_body_text or "quantization" in full_body_text or "pruning" in full_body_text)
        self.assertTrue("edge" in full_body_text or "inference" in full_body_text)

    def test_06_subject_specific_fallback_methodologies(self):
        """Test that non-CS subjects use their own methodology language and metrics without CS jargon."""
        # 1. Test Psychology
        psych_paper = generate_fallback_english_paper("Dr. Sigmund Freud", "Dr. Carl Jung", "Psychology", "Cognitive Behavioral Interventions for Digital Burnout")
        psych_paper = check_and_regenerate_mismatched_sections(psych_paper, "Psychology", "Cognitive Behavioral Interventions for Digital Burnout")
        psych_text = " ".join([s['heading'] + " " + " ".join(s['paragraphs']) for s in psych_paper['sections']]).lower()
        self.assertTrue("psychometric" in psych_text or "burnout" in psych_text or "mbi" in psych_text or "cohen" in psych_text)
        self.assertNotIn("o(n log n)", psych_text)
        self.assertNotIn("execution kernel", psych_text)
        self.assertNotIn("ingestion pipeline", psych_text)

        # 2. Test Management
        mgmt_paper = generate_fallback_english_paper("Prof. Peter Drucker", "", "Management", "Digital Transformation and Organizational Culture Adaptation")
        mgmt_paper = check_and_regenerate_mismatched_sections(mgmt_paper, "Management", "Digital Transformation and Organizational Culture Adaptation")
        mgmt_text = " ".join([s['heading'] + " " + " ".join(s['paragraphs']) for s in mgmt_paper['sections']]).lower()
        self.assertTrue("survey" in mgmt_text or "organizational" in mgmt_text or "likert" in mgmt_text or "roi" in mgmt_text)
        self.assertNotIn("o(n log n)", mgmt_text)
        self.assertNotIn("execution kernel", mgmt_text)

        # 3. Test Environmental Science
        env_paper = generate_fallback_english_paper("Dr. Jane Goodall", "", "Environmental Science", "Microplastic Biodegradation Pathways in Marine Microbial Ecosystems")
        env_paper = check_and_regenerate_mismatched_sections(env_paper, "Environmental Science", "Microplastic Biodegradation Pathways in Marine Microbial Ecosystems")
        env_text = " ".join([s['heading'] + " " + " ".join(s['paragraphs']) for s in env_paper['sections']]).lower()
        self.assertTrue("biodegradation" in env_text or "bio-assay" in env_text or "carbon" in env_text or "co2" in env_text)
        self.assertNotIn("o(n log n)", env_text)
        self.assertNotIn("execution kernel", env_text)

        # 4. Test Economics
        econ_paper = generate_fallback_english_paper("Dr. Adam Smith", "", "Economics", "Monetary Policy Transmission Channels in De-dollarizing Economies")
        econ_paper = check_and_regenerate_mismatched_sections(econ_paper, "Economics", "Monetary Policy Transmission Channels in De-dollarizing Economies")
        econ_text = " ".join([s['heading'] + " " + " ".join(s['paragraphs']) for s in econ_paper['sections']]).lower()
        self.assertTrue("econometric" in econ_text or "elasticity" in econ_text or "svar" in econ_text or "monetary" in econ_text)
        self.assertNotIn("o(n log n)", econ_text)
        self.assertNotIn("execution kernel", econ_text)

        # 5. Test Commerce
        comm_paper = generate_fallback_english_paper("Dr. Raghuram Rajan", "", "Commerce", "Algorithmic Trading Systems and Market Volatility in FinTech")
        comm_paper = check_and_regenerate_mismatched_sections(comm_paper, "Commerce", "Algorithmic Trading Systems and Market Volatility in FinTech")
        comm_text = " ".join([s['heading'] + " " + " ".join(s['paragraphs']) for s in comm_paper['sections']]).lower()
        self.assertTrue("liquidity" in comm_text or "sharpe" in comm_text or "settlement" in comm_text or "order-book" in comm_text)
        self.assertNotIn("execution kernel", comm_text)

        # 6. Test Social Science
        soc_paper = generate_fallback_english_paper("Dr. Max Weber", "", "Social Science", "Impact of Algorithmic Social Media on Urban Youth Engagement")
        soc_paper = check_and_regenerate_mismatched_sections(soc_paper, "Social Science", "Impact of Algorithmic Social Media on Urban Youth Engagement")
        soc_text = " ".join([s['heading'] + " " + " ".join(s['paragraphs']) for s in soc_paper['sections']]).lower()
        self.assertTrue("civic" in soc_text or "sociological" in soc_text or "survey" in soc_text or "demographic" in soc_text)
        self.assertNotIn("execution kernel", soc_text)

    def test_07_api_error_classification_and_fallback_notes(self):
        """Test API-first error handling classifications, engine_used, and generation notes."""
        # 1. Test Fallback with Rate Limit
        with patch('llm_service.generate_paper_via_external_api', return_value=("RATE_LIMIT", None)):
            paper = generate_paper("Dr. Test", "", "Psychology", "Cognitive Behavioral Therapy for Anxiety", use_ai=True)
            self.assertEqual(paper["engine_used"], "fallback")
            self.assertEqual(paper["generation_note"], "AI generation failed — used rule-based fallback")
            self.assertEqual(paper["generator_engine"], "ResearchGenie Academic Engine (IEEE Standard)")

        # 2. Test Fallback with Network Error
        with patch('llm_service.generate_paper_via_external_api', return_value=("NETWORK_ERROR", None)):
            paper = generate_paper("Dr. Test", "", "Management", "Strategic Supply Chain Resilience", use_ai=True)
            self.assertEqual(paper["engine_used"], "fallback")
            self.assertEqual(paper["generation_note"], "AI generation failed — used rule-based fallback")

        # 3. Test Fallback with Auth Error
        with patch('llm_service.generate_paper_via_external_api', return_value=("AUTH_ERROR", None)):
            paper = generate_paper("Dr. Test", "", "Economics", "Fiscal Multipliers", use_ai=True)
            self.assertEqual(paper["engine_used"], "fallback")
            self.assertEqual(paper["generation_note"], "AI generation failed — used rule-based fallback")

        # 4. Test Fallback with Unknown Error
        with patch('llm_service.generate_paper_via_external_api', return_value=("UNKNOWN_ERROR", None)):
            paper = generate_paper("Dr. Test", "", "Social Science", "Urban Renewal", use_ai=True)
            self.assertEqual(paper["engine_used"], "fallback")
            self.assertEqual(paper["generation_note"], "AI generation failed — used rule-based fallback")

        # 5. Test Success with External AI
        mock_ai_paper = {
            "title": "AI Generated Paper",
            "generator_provider": "Google Gemini",
            "authors": [{"name": "Dr. Test"}],
            "abstract": "This is a comprehensive abstract.",
            "keywords": ["AI", "IEEE"],
            "sections": [
                {"number": "I", "heading": "INTRODUCTION", "paragraphs": ["Introduction paragraph."]},
                {"number": "II", "heading": "RELATED WORK", "paragraphs": ["Related work."]},
                {"number": "III", "heading": "PROPOSED METHODOLOGY", "paragraphs": ["Methodology."]},
                {"number": "IV", "heading": "RESULTS AND DISCUSSION", "paragraphs": ["Results."]},
                {"number": "V", "heading": "CONCLUSION", "paragraphs": ["Conclusion."]}
            ],
            "references": ["[1] Ref 1"]
        }
        with patch('llm_service.generate_paper_via_external_api', return_value=("SUCCESS", mock_ai_paper)):
            paper = generate_paper("Dr. Test", "", "Computer Science", "Quantum Computing", use_ai=True)
            self.assertEqual(paper["generator_engine"], "LLM API (Google Gemini)")
            self.assertEqual(paper["engine_used"], "api")
            self.assertEqual(paper["generation_note"], "Generated via AI")

    def test_08_transient_network_retry_and_http_status_mapping(self):
        """Test that transient network errors retry once with backoff and error status codes map correctly."""
        # 1. Test 429 maps to RATE_LIMIT without retry
        mock_resp_429 = MagicMock()
        mock_resp_429.status_code = 429
        mock_resp_429.text = '{"error": {"code": 429, "message": "Resource exhausted / Rate limit reached"}}'
        
        with patch.dict(os.environ, {"GEMINI_API_KEY": "fake_key"}), \
             patch('requests.post', return_value=mock_resp_429) as mock_post:
            status, data = generate_paper_via_external_api("Dr. Test", "", "Psychology", "Burnout")
            self.assertEqual(status, "RATE_LIMIT")
            self.assertIsNone(data)
            # Should not retry on 429
            self.assertEqual(mock_post.call_count, 1)

        # 2. Test 401 maps to AUTH_ERROR without retry
        mock_resp_401 = MagicMock()
        mock_resp_401.status_code = 401
        mock_resp_401.text = '{"error": {"code": 401, "message": "API_KEY_INVALID"}}'
        
        with patch.dict(os.environ, {"GEMINI_API_KEY": "fake_key"}), \
             patch('requests.post', return_value=mock_resp_401) as mock_post:
            status, data = generate_paper_via_external_api("Dr. Test", "", "Psychology", "Burnout")
            self.assertEqual(status, "AUTH_ERROR")
            self.assertIsNone(data)
            self.assertEqual(mock_post.call_count, 1)

        # 3. Test Network Timeout retries once then returns NETWORK_ERROR
        with patch.dict(os.environ, {"GEMINI_API_KEY": "fake_key"}), \
             patch('time.sleep', return_value=None), \
             patch('requests.post', side_effect=requests.exceptions.Timeout("Connection timed out")) as mock_post:
            status, data = generate_paper_via_external_api("Dr. Test", "", "Psychology", "Burnout")
            self.assertEqual(status, "NETWORK_ERROR")
            self.assertIsNone(data)
            # Should have attempted twice (initial + 1 retry)
            self.assertEqual(mock_post.call_count, 2)

    def test_09_mismatch_check_and_regeneration(self):
        """Test check_and_regenerate_mismatched_sections replaces contaminated sections in non-CS papers."""
        contaminated_paper = {
            "title": "Psychology Paper",
            "sections": [
                {
                    "number": "I",
                    "heading": "INTRODUCTION",
                    "paragraphs": [
                        "This study evaluates technostress.",
                        "We implement an ingestion pipeline and execution kernel with O(N log N) complexity."
                    ]
                },
                {
                    "number": "III",
                    "heading": "PROPOSED METHODOLOGY",
                    "paragraphs": [
                        "The workflow optimizes throughput in req/s using a high-throughput execution kernel."
                    ]
                }
            ]
        }
        fixed_paper = check_and_regenerate_mismatched_sections(contaminated_paper, "Psychology", "Digital Burnout")
        fixed_text = " ".join([s['heading'] + " " + " ".join(s['paragraphs']) for s in fixed_paper['sections']]).lower()
        self.assertNotIn("execution kernel", fixed_text)
        self.assertNotIn("o(n log n)", fixed_text)
        self.assertNotIn("ingestion pipeline", fixed_text)
        self.assertTrue("psychometric" in fixed_text or "behavioral" in fixed_text or "irb" in fixed_text)

    def test_10_manual_generation_mode_toggle(self):
        """Test manual generation mode toggle for AI vs Rule-Based mode."""
        # 1. Rule-Based Mode (use_ai=False): external API must NEVER be called
        with patch('llm_service.generate_paper_via_external_api') as mock_api:
            paper_rule = generate_paper(
                author1="Dr. Jane",
                author2="",
                subject="Computer Science",
                topic="Cloud Infrastructure Optimization",
                use_ai=False
            )
            mock_api.assert_not_called()
            self.assertEqual(paper_rule["engine_used"], "fallback")
            self.assertEqual(paper_rule["generation_note"], "Generated using rule-based template engine (user selected).")
            self.assertEqual(paper_rule["generator_engine"], "ResearchGenie Academic Engine (Rule-Based Offline)")
            self.assertIn("title", paper_rule)
            self.assertEqual(len(paper_rule["sections"]), 6)
            self.assertEqual(len(paper_rule["references"]), 10)

        # 2. Rule-Based Mode with Kannada
        with patch('llm_service.generate_paper_via_external_api') as mock_api:
            paper_kannada_rule = generate_paper(
                author1="ಪ್ರೊ. ರಮೇಶ್",
                author2="",
                subject="Kannada",
                topic="ಕನ್ನಡ ಸಾಹಿತ್ಯದಲ್ಲಿ ವಚನ ಚಳವಳಿ",
                use_ai=False
            )
            mock_api.assert_not_called()
            self.assertEqual(paper_kannada_rule["engine_used"], "fallback")
            self.assertEqual(paper_kannada_rule["generation_note"], "Generated using rule-based template engine (user selected).")
            self.assertEqual(paper_kannada_rule["generator_engine"], "ResearchGenie Kannada Academic Engine (Rule-Based Offline)")
            self.assertEqual(len(paper_kannada_rule["sections"]), 6)
            self.assertEqual(len(paper_kannada_rule["references"]), 10)

        # 3. HTTP API endpoint POST /api/generate-paper with use_ai=false
        res_rule = self.client.post('/api/generate-paper', json={
            'author1': 'Dr. Offline',
            'author2': '',
            'subject': 'Management',
            'topic': 'Agile Supply Chain Resilience',
            'use_ai': False
        })
        self.assertEqual(res_rule.status_code, 200)
        data_rule = res_rule.get_json()
        self.assertTrue(data_rule['success'])
        self.assertEqual(data_rule['paper']['engine_used'], 'fallback')
        self.assertEqual(data_rule['paper']['generation_note'], 'Generated using rule-based template engine (user selected).')

        # 4. HTTP API endpoint POST /api/generate-paper with use_ai=true (mocked external API)
        mock_paper = {
            "title": "Empirical AI Paper",
            "generator_provider": "Anthropic Claude",
            "authors": [{"name": "Dr. Online"}],
            "abstract": "Abstract content.",
            "keywords": ["AI", "Management"],
            "sections": [
                {"number": "I", "heading": "INTRODUCTION", "paragraphs": ["Introduction."]},
                {"number": "II", "heading": "RELATED WORK", "paragraphs": ["Literature."]},
                {"number": "III", "heading": "PROPOSED METHODOLOGY", "paragraphs": ["Methodology."]},
                {"number": "IV", "heading": "RESULTS AND DISCUSSION", "paragraphs": ["Results."]},
                {"number": "V", "heading": "CONCLUSION", "paragraphs": ["Conclusion."]},
                {"number": "VI", "heading": "FUTURE SCOPE", "paragraphs": ["Future."]}
            ],
            "references": ["[1] Reference 1", "[2] Reference 2", "[3] Reference 3", "[4] Reference 4", "[5] Reference 5", "[6] Reference 6", "[7] Reference 7", "[8] Reference 8", "[9] Reference 9", "[10] Reference 10"]
        }
        with patch('llm_service.generate_paper_via_external_api', return_value=("SUCCESS", mock_paper)):
            res_ai = self.client.post('/api/generate-paper', json={
                'author1': 'Dr. Online',
                'author2': '',
                'subject': 'Management',
                'topic': 'Agile Supply Chain Resilience',
                'use_ai': True
            })
            self.assertEqual(res_ai.status_code, 200)
            data_ai = res_ai.get_json()
            self.assertTrue(data_ai['success'])
            self.assertEqual(data_ai['paper']['engine_used'], 'api')
            self.assertEqual(data_ai['paper']['generation_note'], 'Generated via AI')

    def test_11_cfg_recursive_expansion_and_structural_diversity(self):
        """Test that CFG recursive descent produces structural variations on repeated generation of same topic."""
        subject = "Computer Science"
        topic = "Quantum-Resistant Cryptography in Distributed Cloud Systems"

        # Generate 5 papers with the same topic
        papers = [
            generate_fallback_english_paper("Dr. Alice", "Dr. Bob", subject, topic)
            for _ in range(5)
        ]

        # All papers must have valid IEEE components
        for p in papers:
            self.assertIn("title", p)
            self.assertIn("abstract", p)
            self.assertEqual(len(p["sections"]), 6)
            self.assertEqual(len(p["references"]), 10)

        # Check structural variation in Title or Abstract across 5 runs
        titles = set(p["title"] for p in papers)
        abstracts = set(p["abstract"] for p in papers)
        intro_p1s = set(p["sections"][0]["paragraphs"][0] for p in papers)

        # Due to 5+ rule expansions per non-terminal, 5 runs should produce multiple distinct titles and paragraphs
        self.assertGreater(len(titles), 1, "CFG should generate distinct titles across runs")
        self.assertGreater(len(abstracts), 1, "CFG should generate distinct abstract texts across runs")
        self.assertGreater(len(intro_p1s), 1, "CFG should generate distinct section paragraphs across runs")

    def test_12_cfg_coherence_pass(self):
        """Test that coherence pass cleans punctuation, duplicate connectives, and article agreement."""
        # 1. Test duplicate connective cleanup
        raw_text_1 = "Furthermore, Moreover, our analysis demonstrates robust execution."
        cleaned_1 = run_coherence_pass(raw_text_1)
        self.assertTrue(cleaned_1.startswith("Furthermore, our analysis") or cleaned_1.startswith("Moreover, our analysis"))
        self.assertNotIn("Furthermore, Moreover", cleaned_1)

        # 2. Test article agreement (a empirical -> an empirical, a unique -> a unique)
        raw_text_2 = "we propose a empirical framework and a unified architecture."
        cleaned_2 = run_coherence_pass(raw_text_2)
        self.assertIn("an empirical", cleaned_2)
        self.assertIn("a unified", cleaned_2)

        # 3. Test punctuation normalization and sentence capitalization
        raw_text_3 = "the system optimizes throughput . furthermore , it preserves stability ."
        cleaned_3 = run_coherence_pass(raw_text_3)
        self.assertIn("throughput. Furthermore, it preserves stability.", cleaned_3)

    def test_13_plagiarism_scoring_and_threshold_categorization(self):
        """Test academic plagiarism scoring, TF-IDF calculation, and threshold status assignment."""
        # 1. Test academic threshold boundaries
        status_acc, lvl_acc, msg_acc = get_academic_status(8.5)
        self.assertEqual(status_acc, "Accepted")
        self.assertEqual(lvl_acc, "success")
        self.assertIn("below 15%", msg_acc)

        status_rev, lvl_rev, msg_rev = get_academic_status(19.2)
        self.assertEqual(status_rev, "Needs Review")
        self.assertEqual(lvl_rev, "warning")
        self.assertIn("moderate similarity", msg_rev)

        status_rej, lvl_rej, msg_rej = get_academic_status(34.8)
        self.assertEqual(status_rej, "Rejected")
        self.assertEqual(lvl_rej, "danger")
        self.assertIn("above 25%", msg_rej)

        # 2. Test check_plagiarism with identical duplicate text vs novel text
        paper_sample_1 = {
            "title": "Quantum-Resistant Cryptography in Distributed Cloud Systems",
            "abstract": "This paper investigates foundational challenges in quantum cryptography.",
            "sections": [
                {"number": "I", "heading": "INTRODUCTION", "paragraphs": ["Quantum key distribution protocols are critical for cloud security."]},
                {"number": "II", "heading": "RELATED WORK", "paragraphs": ["Lattice-based cryptography has been studied extensively."]},
                {"number": "III", "heading": "METHODOLOGY", "paragraphs": ["We implement a microservices orchestration pipeline."]},
                {"number": "IV", "heading": "RESULTS", "paragraphs": ["The system achieves a 3.4x speedup in throughput."]},
                {"number": "V", "heading": "CONCLUSION", "paragraphs": ["Quantum security is achieved with minimal latency overhead."]},
                {"number": "VI", "heading": "FUTURE SCOPE", "paragraphs": ["Future directions include post-quantum key exchange."]}
            ]
        }

        # Clear generated_papers table and insert sample paper into database
        conn = get_db_connection()
        conn.execute("DELETE FROM generated_papers")
        conn.execute(
            """INSERT INTO generated_papers (user_id, author1, subject, topic, paper_data)
               VALUES (1, 'Dr. Tester', 'Computer Science', 'Quantum Cryptography', ?)""",
            (json.dumps(paper_sample_1),)
        )
        conn.commit()
        inserted_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.close()

        # Check identical duplicate paper -> should yield high similarity (> 70%) and status 'Rejected'
        dup_result = check_plagiarism(paper_sample_1)
        self.assertGreater(dup_result["similarity_score"], 70.0)
        self.assertEqual(dup_result["status"], "Rejected")
        self.assertEqual(dup_result["status_level"], "danger")

        # Check self-exclusion when paper_id is supplied
        self_excl_result = check_plagiarism(paper_sample_1, paper_id=inserted_id)
        self.assertEqual(self_excl_result["similarity_score"], 0.0)
        self.assertEqual(self_excl_result["status"], "Accepted")

        # Check completely novel paper in different subject
        novel_paper = {
            "title": "Microplastic Biodegradation Pathways in Marine Microbial Ecosystems",
            "abstract": "This biological study evaluates bacterial PETase enzymatic kinetics.",
            "sections": [
                {"number": "I", "heading": "INTRODUCTION", "paragraphs": ["Marine biofilm colonization accelerates plastic breakdown."]},
                {"number": "II", "heading": "RELATED WORK", "paragraphs": ["Spectroscopic FTIR quantification is standard in environmental assays."]}
            ]
        }
        novel_result = check_plagiarism(novel_paper)
        self.assertLess(novel_result["similarity_score"], 15.0)
        self.assertEqual(novel_result["status"], "Accepted")

    def test_14_plagiarism_api_endpoint_and_db_persistence(self):
        """Test POST /api/check-plagiarism endpoint and database persistence of originality scores."""
        # 1. Generate and persist a paper
        gen_res = self.client.post('/api/generate-paper', json={
            'author1': 'Dr. Test Author',
            'subject': 'Economics',
            'topic': 'Monetary Policy Transmission Channels',
            'use_ai': False
        })
        self.assertEqual(gen_res.status_code, 200)
        gen_data = gen_res.get_json()
        paper = gen_data['paper']

        # 2. Call /api/check-plagiarism
        plag_res = self.client.post('/api/check-plagiarism', json={
            'paper': paper
        })
        self.assertEqual(plag_res.status_code, 200)
        plag_data = plag_res.get_json()
        self.assertTrue(plag_data['success'])
        self.assertIn('similarity_score', plag_data)
        self.assertIn('originality_score', plag_data)
        self.assertIn('status', plag_data)
        self.assertIn('status_level', plag_data)
        self.assertIn('message', plag_data)
        self.assertIn('corpus_size', plag_data)

    def test_15_all_subject_cfg_grammars(self):
        """Test CFG paper generation across all 8 supported academic disciplines."""
        disciplines = [
            ("Computer Science", "Transformer Architecture Optimization for Edge AI"),
            ("Psychology", "Cognitive Behavioral Therapy for Technostress"),
            ("Management", "Agile Supply Chain Resilience"),
            ("Commerce", "Algorithmic Trading Systems in FinTech"),
            ("Social Science", "Socio-Economic Disparities in Digital Economies"),
            ("Environmental Science", "Assessing Carbon Sequestration in Restored Mangroves"),
            ("Economics", "Fiscal Multipliers in Public Infrastructure Investments"),
            ("Kannada", "ಕನ್ನಡ ಸಾಹಿತ್ಯದಲ್ಲಿ ವಚನ ಚಳವಳಿ")
        ]

        for sub, top in disciplines:
            paper = generate_paper("Author One", "Author Two", sub, top, use_ai=False)
            self.assertIn("title", paper, f"Subject {sub} missing title")
            self.assertIn("abstract", paper, f"Subject {sub} missing abstract")
            self.assertEqual(len(paper["sections"]), 6, f"Subject {sub} should have 6 sections")
            self.assertEqual(len(paper["references"]), 10, f"Subject {sub} should have 10 references")
            self.assertEqual(paper["engine_used"], "fallback")

    def test_16_conditional_chart_generation_cs_topic(self):
        """Test that CS paper with comparative metrics generates IEEE visual matching text."""
        res = self.client.post('/api/generate-paper', json={
            'author1': 'Dr. Rajesh Sharma',
            'author2': 'Prof. Emily Vance',
            'subject': 'Computer Science',
            'topic': 'Transformer Architecture Optimization for Edge AI',
            'use_ai': False
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        paper = data['paper']

        # Results and Discussion is section IV (index 3)
        results_sec = paper['sections'][3]
        self.assertIn('RESULTS', results_sec['heading'].upper())
        self.assertIn('visual', results_sec, "Quantitative CS paper must have conditional visual in Results")
        
        visual = results_sec['visual']
        self.assertIn(visual['type'], ['chart', 'table'])

        if visual['type'] == 'chart':
            self.assertEqual(visual['caption_type'], 'figure')
            self.assertTrue(visual['caption'].startswith('Fig. 1'))
            self.assertTrue(len(visual['labels']) >= 3)
            self.assertTrue(len(visual['values']) >= 3)

            # Verify extracted numbers actually appear in the Results paragraphs
            results_text = " ".join(results_sec['paragraphs'])
            for val in visual['values']:
                # The numeric value (e.g. 41.0 or 46.8) should be present in the text
                val_int = int(val) if val == int(val) else val
                self.assertTrue(
                    str(val) in results_text or str(val_int) in results_text,
                    f"Chart value {val} must be extracted from Results text"
                )
        elif visual['type'] == 'table':
            self.assertEqual(visual['caption_type'], 'table')
            self.assertTrue(visual['caption'].startswith('TABLE'))
            self.assertTrue(len(visual['rows']) >= 3)

    def test_17_conditional_chart_skips_kannada_and_qualitative(self):
        """Test that qualitative Kannada and qualitative text does NOT generate a forced chart."""
        # 1. Kannada Paper
        res = self.client.post('/api/generate-paper', json={
            'author1': 'ಪ್ರೊ. ರಮೇಶ್ ಕುಮಾರ್',
            'author2': 'ಡಾ. ಶ್ರುತಿ ಗೌಡ',
            'subject': 'Kannada',
            'topic': 'ಕನ್ನಡ ಸಾಹಿತ್ಯದಲ್ಲಿ ವಚನ ಚಳವಳಿಯ ಸಾಮಾಜಿಕ ಹಾಗೂ ಸಾಂಸ್ಕೃತಿಕ ಪ್ರಭಾವ',
            'use_ai': False
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        paper = data['paper']
        results_sec = paper['sections'][3]
        self.assertNotIn('visual', results_sec, "Kannada qualitative paper must NOT force a visual chart")
        self.assertNotIn('results_visual', paper)

        # 2. Purely qualitative English paper simulation (< 3 numeric points)
        from visual_service import build_results_visual
        qualitative_paper = {
            "title": "A Qualitative Hermeneutic Study of Existential Philosophy",
            "sections": [
                {"number": "I", "heading": "INTRODUCTION", "paragraphs": ["Introduction text."]},
                {"number": "II", "heading": "RELATED WORK", "paragraphs": ["Literature survey text."]},
                {"number": "III", "heading": "METHODOLOGY", "paragraphs": ["Phenomenological methodology."]},
                {
                    "number": "IV",
                    "heading": "RESULTS AND DISCUSSION",
                    "paragraphs": [
                        "Qualitative thematic analysis revealed deep thematic resonance across historical eras.",
                        "Participants expressed subjective satisfaction without quantitative metrics."
                    ]
                }
            ]
        }
        visual = build_results_visual(qualitative_paper, subject="Social Science", topic="Existential Philosophy")
        self.assertIsNone(visual, "Qualitative paper with <3 numeric claims must return None for visual")

    def test_18_visual_service_extractor_accuracy(self):
        """Test exact numeric extraction from Results sentences in visual_service."""
        from visual_service import extract_numeric_claims
        sample_results_text = (
            "Empirical evaluation shows our model achieves 95.4% classification accuracy. "
            "In addition, memory consumption was reduced by 38.2%. "
            "Comparative baseline testing demonstrated a 44.5% stability elevation."
        )
        claims = extract_numeric_claims(sample_results_text)
        self.assertEqual(len(claims), 3)
        extracted_values = [c['value'] for c in claims]
        self.assertIn(95.4, extracted_values)
        self.assertIn(38.2, extracted_values)
        self.assertIn(44.5, extracted_values)

if __name__ == '__main__':
    unittest.main()


