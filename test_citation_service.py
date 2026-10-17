"""
Unit and integration tests for ResearchGenie Citation Service.
Mocks all requests.get calls — NO live network calls are made during these tests.
Tests IEEE formatting, et al. handling, omission of missing fields,
de-duplication, Semantic Scholar -> Crossref fallback, HTTP 429 backoff handling,
and the fewer-than-6 references threshold in AI paper generation.
"""

import unittest
from unittest.mock import patch, MagicMock
import json
import citation_service
from citation_service import (
    fetch_real_references,
    format_ieee_reference,
    format_author_name,
    _MEMORY_CACHE
)
import llm_service
from llm_service import generate_paper_via_external_api, generate_paper
from plagiarism_service import extract_clean_text_from_paper, check_plagiarism


class CitationServiceTestCase(unittest.TestCase):
    def setUp(self):
        # Clear in-memory cache and SQLite cache before each test
        _MEMORY_CACHE.clear()
        conn = citation_service._get_db_connection()
        if conn:
            try:
                conn.execute("DELETE FROM reference_cache")
                conn.commit()
            except Exception:
                pass
            finally:
                conn.close()

    # ---------------------------------------------------------
    # 1. Correct IEEE formatting
    # ---------------------------------------------------------
    def test_01_correct_ieee_formatting(self):
        """Verify IEEE-style string matches standard structure when all fields are present."""
        ref = {
            "title": "Deep Learning for Natural Language Processing",
            "authors": ["Alan Mathison Turing", "Alonzo Church", "Kurt Godel"],
            "year": 2021,
            "venue": "IEEE Transactions on Neural Networks",
            "volume": "32",
            "issue": "4",
            "pages": "120-135",
            "doi": "10.1109/TNN.2021.1234567"
        }
        formatted = format_ieee_reference(ref, 1)
        expected = '[1] A. M. Turing, A. Church, and K. Godel, "Deep Learning for Natural Language Processing," IEEE Transactions on Neural Networks, vol. 32, no. 4, pp. 120-135, 2021. doi: 10.1109/TNN.2021.1234567'
        self.assertEqual(formatted, expected)

    # ---------------------------------------------------------
    # 2. "et al." handling for > 6 authors
    # ---------------------------------------------------------
    def test_02_et_al_handling(self):
        """Verify 'et al.' is used when there are more than 6 authors."""
        ref_7_authors = {
            "title": "Large Language Models in Academic Research",
            "authors": [
                "Author One", "Author Two", "Author Three",
                "Author Four", "Author Five", "Author Six", "Author Seven"
            ],
            "year": 2023,
            "venue": "Nature Machine Intelligence"
        }
        formatted_7 = format_ieee_reference(ref_7_authors, 2)
        self.assertIn("A. One et al.", formatted_7)
        self.assertNotIn("Author Seven", formatted_7)
        self.assertNotIn("A. Seven", formatted_7)

        # Contrast with exactly 6 authors: all should be listed
        ref_6_authors = {
            "title": "Scalable Neural Networks",
            "authors": [
                "Author One", "Author Two", "Author Three",
                "Author Four", "Author Five", "Author Six"
            ],
            "year": 2022
        }
        formatted_6 = format_ieee_reference(ref_6_authors, 3)
        self.assertNotIn("et al.", formatted_6)
        self.assertIn("and A. Six", formatted_6)

    # ---------------------------------------------------------
    # 3. Missing fields omitted (never invent volume, issue, pages or DOI)
    # ---------------------------------------------------------
    def test_03_missing_fields_omitted(self):
        """Verify missing fields (volume, issue, pages, DOI, venue) are omitted without inventing values."""
        ref_sparse = {
            "title": "Quantum Computing Fundamentals",
            "authors": ["Richard Feynman"],
            "year": 1982,
            "venue": None,
            "volume": None,
            "issue": None,
            "pages": None,
            "doi": None
        }
        formatted = format_ieee_reference(ref_sparse, 1)
        self.assertEqual(formatted, '[1] R. Feynman, "Quantum Computing Fundamentals," 1982.')
        self.assertNotIn("vol.", formatted)
        self.assertNotIn("no.", formatted)
        self.assertNotIn("pp.", formatted)
        self.assertNotIn("doi:", formatted)
        self.assertNotIn("None", formatted)

    # ---------------------------------------------------------
    # 4. De-duplication by normalized title
    # ---------------------------------------------------------
    @patch("citation_service.requests.get")
    def test_04_deduplication(self, mock_get):
        """Verify duplicate papers across query responses are de-duplicated by normalized title."""
        # Mock Semantic Scholar response with duplicate titles
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "title": "Automated Question Paper Generation System",
                    "authors": [{"name": "P. Sharma"}],
                    "year": 2020,
                    "venue": "IEEE Access",
                    "citationCount": 25
                },
                {
                    "title": "automated question paper generation system!",  # duplicate normalized
                    "authors": [{"name": "P. Sharma"}],
                    "year": 2020,
                    "venue": "IEEE Access",
                    "citationCount": 25
                },
                {
                    "title": "Natural Language Question Generation Using Transformers",
                    "authors": [{"name": "R. Kumar"}],
                    "year": 2021,
                    "venue": "ACM Computing Surveys",
                    "citationCount": 40
                }
            ]
        }
        mock_get.return_value = mock_response

        refs = fetch_real_references("Question generation machine learning", "Computer Science", count=10)
        titles = [r["title"] for r in refs]
        self.assertEqual(len(refs), 2)
        self.assertIn("Automated Question Paper Generation System", titles)
        self.assertIn("Natural Language Question Generation Using Transformers", titles)

    # ---------------------------------------------------------
    # 5. Semantic Scholar -> Crossref fallback
    # ---------------------------------------------------------
    @patch("citation_service.requests.get")
    def test_05_semantic_scholar_to_crossref_fallback(self, mock_get):
        """Verify that when Semantic Scholar fails (500 error), system falls back to Crossref REST API."""
        # First call (Semantic Scholar) fails with 500
        mock_ss_error = MagicMock()
        mock_ss_error.status_code = 500

        # Second call (Crossref) succeeds with 200
        mock_cr_success = MagicMock()
        mock_cr_success.status_code = 200
        mock_cr_success.json.return_value = {
            "message": {
                "items": [
                    {
                        "title": ["Question Generation with Crossref API"],
                        "author": [{"given": "Jane", "family": "Doe"}],
                        "issued": {"date-parts": [[2022]]},
                        "container-title": ["Journal of AI Education"],
                        "volume": "10",
                        "page": "55-70",
                        "DOI": "10.1000/182",
                        "is-referenced-by-count": 18
                    }
                ]
            }
        }

        # Side effect: first calls Semantic Scholar (returns 500), then calls Crossref
        def side_effect(url, **kwargs):
            if "semanticscholar.org" in url:
                return mock_ss_error
            elif "crossref.org" in url:
                return mock_cr_success
            return mock_ss_error

        mock_get.side_effect = side_effect

        refs = fetch_real_references("Question generation in education", "Computer Science", count=10)
        self.assertTrue(len(refs) > 0)
        self.assertEqual(refs[0]["source"], "Crossref")
        self.assertEqual(refs[0]["title"], "Question Generation with Crossref API")

    # ---------------------------------------------------------
    # 6. HTTP 429 Handling with backoff retry
    # ---------------------------------------------------------
    @patch("citation_service.time.sleep")
    @patch("citation_service.requests.get")
    def test_06_429_handling_retry(self, mock_get, mock_sleep):
        """Verify HTTP 429 triggers one retry after backoff before returning success or falling back."""
        mock_429 = MagicMock()
        mock_429.status_code = 429

        mock_200 = MagicMock()
        mock_200.status_code = 200
        mock_200.json.return_value = {
            "data": [
                {
                    "title": "Machine Learning for Question Synthesis",
                    "authors": [{"name": "A. Smith"}],
                    "year": 2022,
                    "venue": "IEEE Transactions on Learning Technologies",
                    "citationCount": 30
                }
            ]
        }

        # First request returns 429, retry returns 200
        mock_get.side_effect = [mock_429, mock_200, mock_200, mock_200]

        refs = fetch_real_references("Question synthesis test topic", "Computer Science", count=10)
        self.assertTrue(mock_sleep.called)
        self.assertEqual(len(refs), 1)
        self.assertEqual(refs[0]["title"], "Machine Learning for Question Synthesis")

    # ---------------------------------------------------------
    # 7. Fewer-than-6 case keeps AI references with references_verified = False
    # ---------------------------------------------------------
    @patch("llm_service.fetch_real_references")
    @patch("llm_service.requests.post")
    def test_07_fewer_than_6_keeps_ai_references(self, mock_post, mock_fetch):
        """Verify that when fewer than 6 real references are found, AI references are kept with references_verified=False."""
        # Mock fetch returning only 4 references (< 6)
        mock_fetch.return_value = [
            {"title": f"Paper {i}", "authors": ["A. Author"], "year": 2020 + i, "source": "Semantic Scholar"}
            for i in range(4)
        ]

        # Mock Gemini LLM API returning valid paper with AI references
        mock_llm_resp = MagicMock()
        mock_llm_resp.status_code = 200
        ai_references = [f"[1] AI Citation {i}" for i in range(1, 11)]
        llm_payload = {
            "title": "Automatic Question Paper Generator Using Machine Learning",
            "authors": [{"name": "Primary Author"}],
            "abstract": "This study analyzes automated question paper generation using machine learning models.",
            "keywords": ["question paper", "machine learning"],
            "sections": [
                {"number": "I", "heading": "INTRODUCTION", "paragraphs": ["Introduction to machine learning question paper generation."]},
                {"number": "II", "heading": "RELATED WORK", "paragraphs": ["Related work on question generation algorithms."]},
                {"number": "III", "heading": "PROPOSED METHODOLOGY", "paragraphs": ["Methodology using NLP and machine learning."]},
                {"number": "IV", "heading": "RESULTS AND DISCUSSION", "paragraphs": ["Results show 92% generation accuracy."]},
                {"number": "V", "heading": "CONCLUSION", "paragraphs": ["Concluding automated question synthesis."]},
                {"number": "VI", "heading": "FUTURE SCOPE", "paragraphs": ["Future directions in machine learning."]}
            ],
            "references": ai_references
        }
        mock_llm_resp.json.return_value = {
            "candidates": [
                {"content": {"parts": [{"text": json.dumps(llm_payload)}]}}
            ]
        }
        mock_post.return_value = mock_llm_resp

        status, paper = generate_paper_via_external_api(
            "Dr. Rajesh", "", "Computer Science", "Automatic question paper generator using machine learning"
        )

        self.assertEqual(status, "SUCCESS")
        self.assertIsNotNone(paper)
        self.assertFalse(paper.get("references_verified"))
        self.assertIsNone(paper.get("references_source"))
        # AI references must be kept, NOT overwritten
        self.assertEqual(paper.get("references"), ai_references)

    # ---------------------------------------------------------
    # 8. Greater-than-or-equal-to 6 case overwrites references with verified real ones
    # ---------------------------------------------------------
    @patch("llm_service.fetch_real_references")
    @patch("llm_service.requests.post")
    def test_08_at_least_6_overwrites_with_real_references(self, mock_post, mock_fetch):
        """Verify that when >= 6 real references are found, paper references are overwritten with verified real citations."""
        # Mock 10 real references
        real_refs = [
            {
                "title": f"Real Published Paper {i}",
                "authors": [f"Author {chr(65+i)}"],
                "year": 2018 + i,
                "venue": "IEEE Transactions",
                "source": "Semantic Scholar"
            }
            for i in range(10)
        ]
        mock_fetch.return_value = real_refs

        mock_llm_resp = MagicMock()
        mock_llm_resp.status_code = 200
        llm_payload = {
            "title": "Automatic Question Paper Generator Using Machine Learning",
            "authors": [{"name": "Primary Author"}],
            "abstract": "Abstract detailing automated question synthesis.",
            "keywords": ["question paper", "machine learning"],
            "sections": [
                {"number": "I", "heading": "INTRODUCTION", "paragraphs": ["Intro paragraph discussing machine learning [1]."]},
                {"number": "II", "heading": "RELATED WORK", "paragraphs": ["Prior work by Author A [1] and Author B [2]."]},
                {"number": "III", "heading": "PROPOSED METHODOLOGY", "paragraphs": ["Proposed methodology [3]."]},
                {"number": "IV", "heading": "RESULTS AND DISCUSSION", "paragraphs": ["Empirical results [4]."]},
                {"number": "V", "heading": "CONCLUSION", "paragraphs": ["Conclusion."]},
                {"number": "VI", "heading": "FUTURE SCOPE", "paragraphs": ["Future directions."]}
            ],
            "references": ["[1] Fake AI Citation"]
        }
        mock_llm_resp.json.return_value = {
            "candidates": [
                {"content": {"parts": [{"text": json.dumps(llm_payload)}]}}
            ]
        }
        mock_post.return_value = mock_llm_resp

        status, paper = generate_paper_via_external_api(
            "Dr. Rajesh", "", "Computer Science", "Automatic question paper generator using machine learning"
        )

        self.assertEqual(status, "SUCCESS")
        self.assertIsNotNone(paper)
        self.assertTrue(paper.get("references_verified"))
        self.assertEqual(paper.get("references_source"), "Semantic Scholar")
        self.assertEqual(len(paper.get("references")), 10)
        self.assertIn("Real Published Paper 0", paper["references"][0])
        self.assertNotIn("Fake AI Citation", paper["references"])

    # ---------------------------------------------------------
    # 9. Kannada script / subject skips external reference fetching
    # ---------------------------------------------------------
    @patch("citation_service.requests.get")
    def test_09_kannada_skips_external_fetching(self, mock_get):
        """Verify that Kannada topics and Kannada subject skip external fetching completely."""
        refs_subj = fetch_real_references("Any topic", "Kannada", count=10)
        self.assertEqual(refs_subj, [])
        self.assertFalse(mock_get.called)

        refs_script = fetch_real_references("ಕನ್ನಡ ಸಾಹಿತ್ಯದಲ್ಲಿ ವಚನ ಚಳವಳಿ", "Literature", count=10)
        self.assertEqual(refs_script, [])
        self.assertFalse(mock_get.called)

    # ---------------------------------------------------------
    # 10. Plagiarism text extraction excludes references
    # ---------------------------------------------------------
    def test_10_plagiarism_excludes_references(self):
        """Verify plagiarism service excludes the References section from text extraction."""
        paper_dict = {
            "title": "Quantum Algorithm Analysis",
            "abstract": "Quantum computing abstract details.",
            "sections": [
                {"heading": "INTRODUCTION", "paragraphs": ["Quantum principles in algorithms."]},
                {"heading": "REFERENCES", "paragraphs": ["[1] Author A, Title A, 2020."]}
            ],
            "references": ["[1] Author A, Title A, 2020.", "[2] Author B, Title B, 2021."]
        }
        extracted = extract_clean_text_from_paper(paper_dict)
        self.assertIn("Quantum Algorithm Analysis", extracted)
        self.assertIn("Quantum principles in algorithms.", extracted)
        self.assertNotIn("Author A", extracted)
        self.assertNotIn("Author B", extracted)

        # Raw string with trailing References section
        raw_text = "Paper Title\n\nAbstract\n\nSome body text.\n\nREFERENCES\n[1] Real Paper Ref"
        extracted_raw = extract_clean_text_from_paper(raw_text)
        self.assertNotIn("Real Paper Ref", extracted_raw)
        self.assertIn("Some body text.", extracted_raw)

    # ---------------------------------------------------------
    # 11. Offline mode does NOT substitute real references and keeps references_verified=False
    # ---------------------------------------------------------
    @patch("llm_service.fetch_real_references")
    def test_11_offline_mode_keeps_generated_references_and_unverified(self, mock_fetch):
        """Verify that offline mode does NOT fetch real references, keeps generated reference list, and sets references_verified=False."""
        mock_fetch.return_value = [
            {"title": f"Real Published Paper {i}", "authors": ["Real Author"], "year": 2024, "source": "Semantic Scholar"}
            for i in range(10)
        ]

        paper = generate_paper(
            "Dr. Rajesh", "Prof. Vance", "Computer Science",
            "Distributed Computing Optimization",
            use_ai=False
        )

        mock_fetch.assert_not_called()
        self.assertFalse(paper.get("references_verified"))
        self.assertIsNone(paper.get("references_source"))
        self.assertEqual(len(paper.get("references", [])), 10)
        refs_str = " ".join(paper.get("references", []))
        self.assertNotIn("Real Published Paper", refs_str)

    # ---------------------------------------------------------
    # 12. AI mode strips sentences referring to Fig. or Table when paper has no visuals
    # ---------------------------------------------------------
    @patch("llm_service.fetch_real_references")
    @patch("llm_service.requests.post")
    def test_12_ai_mode_strips_nonexistent_figure_and_table_sentences(self, mock_post, mock_fetch):
        """Verify that in AI mode, sentences referring to Fig. or Table are stripped when paper has no visuals."""
        mock_fetch.return_value = []

        mock_llm_resp = MagicMock()
        mock_llm_resp.status_code = 200
        llm_payload = {
            "title": "Quantum Memory Architecture",
            "authors": [{"name": "Dr. Researcher"}],
            "abstract": "Quantum memory is essential. Fig. 1 illustrates qubit decoherence. We present a coherent buffer.",
            "keywords": ["quantum memory", "qubit decoherence"],
            "sections": [
                {
                    "number": "I",
                    "heading": "INTRODUCTION",
                    "paragraphs": [
                        "Scalable quantum systems require long coherence times. As shown in Figure 2, thermal noise limits fidelity.",
                        "We formulate a cryogenic control layer."
                    ]
                },
                {
                    "number": "II",
                    "heading": "RELATED WORK",
                    "paragraphs": ["Prior work by Smith et al. [1] investigated superconducting traps."]
                },
                {
                    "number": "III",
                    "heading": "PROPOSED METHODOLOGY",
                    "paragraphs": [
                        "Our protocol uses a hash table for fast syndrome lookups.",
                        "Fig. 4 outlines the gate pulsing sequence."
                    ]
                },
                {
                    "number": "IV",
                    "heading": "RESULTS AND DISCUSSION",
                    "paragraphs": [
                        "Experimental trials demonstrate a 42.1% fidelity improvement. Table III summarizes the comparative benchmarks across models.",
                        "Longitudinal trials confirmed stability over 72 hours."
                    ]
                },
                {
                    "number": "V",
                    "heading": "CONCLUSION",
                    "paragraphs": ["The cryogenic architecture offers practical scalability."]
                },
                {
                    "number": "VI",
                    "heading": "FUTURE SCOPE",
                    "paragraphs": ["Future directions include integrating topological qubits."]
                }
            ],
            "references": ["[1] Quantum Traps, IEEE Trans. Quantum Eng., 2022."]
        }
        mock_llm_resp.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": json.dumps(llm_payload)}]}}]
        }
        mock_post.return_value = mock_llm_resp

        status, paper = generate_paper_via_external_api(
            "Dr. Researcher", "", "Computer Science", "Quantum Memory Architecture"
        )

        self.assertEqual(status, "SUCCESS")
        self.assertIsNotNone(paper)

        # Abstract: Fig. 1 removed
        self.assertNotIn("Fig. 1", paper["abstract"])
        self.assertIn("Quantum memory is essential.", paper["abstract"])
        self.assertIn("We present a coherent buffer.", paper["abstract"])

        # Section I: Figure 2 removed
        intro_text = " ".join(paper["sections"][0]["paragraphs"])
        self.assertNotIn("Figure 2", intro_text)
        self.assertIn("Scalable quantum systems require long coherence times.", intro_text)

        # Section III: Fig. 4 removed, hash table preserved
        method_text = " ".join(paper["sections"][2]["paragraphs"])
        self.assertNotIn("Fig. 4", method_text)
        self.assertIn("hash table", method_text)

        # Section IV: Table III removed
        results_text = " ".join(paper["sections"][3]["paragraphs"])
        self.assertNotIn("Table III", results_text)
        self.assertIn("Experimental trials demonstrate a 42.1% fidelity improvement.", results_text)


if __name__ == "__main__":
    unittest.main()

