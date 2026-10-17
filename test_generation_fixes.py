import unittest
from unittest.mock import patch, MagicMock
import json

from llm_service import (
    generate_paper,
    generate_paper_via_external_api,
    strip_figure_and_table_sentences,
    sentence_refers_to_figure_or_table,
    paper_has_figures_or_tables,
    sanitize_figure_and_table_references
)


class PaperGenerationFixesTestCase(unittest.TestCase):
    """Test suite verifying fixes for:
    1. Real references vs in-text citations in offline mode vs AI mode.
    2. Removal of non-existent figure/table references in offline templates and AI mode sentence stripping.
    """

    # =========================================================================
    # Issue 1: Offline Mode References
    # =========================================================================

    @patch("llm_service.fetch_real_references")
    def test_offline_mode_does_not_call_fetch_real_references(self, mock_fetch):
        """Verify that offline mode does NOT invoke fetch_real_references."""
        paper = generate_paper(
            "Dr. Rajesh", "Prof. Vance", "Computer Science",
            "Distributed Consensus in Blockchain Networks",
            use_ai=False
        )
        mock_fetch.assert_not_called()
        self.assertFalse(paper.get("references_verified"))
        self.assertIsNone(paper.get("references_source"))
        self.assertEqual(paper.get("engine_used"), "fallback")
        self.assertEqual(len(paper.get("references", [])), 10)

    @patch("llm_service.fetch_real_references")
    def test_offline_mode_keeps_generated_reference_list(self, mock_fetch):
        """Verify that offline mode retains the generated references and sets references_verified=False."""
        real_published_refs = [
            {"title": "Real Empirical Paper 1", "authors": ["R. Real"], "year": 2024, "source": "Semantic Scholar"}
            for _ in range(10)
        ]
        mock_fetch.return_value = real_published_refs

        paper = generate_paper(
            "Author A", "Author B", "Computer Science",
            "High Throughput Query Processing",
            use_ai=False
        )
        refs = paper.get("references", [])
        self.assertEqual(len(refs), 10)
        # Check that references_verified is strictly False and references_source is None
        self.assertFalse(paper.get("references_verified"))
        self.assertIsNone(paper.get("references_source"))
        # Real references from citation_service must NOT substitute the generated list
        refs_text = " ".join(refs)
        self.assertNotIn("Real Empirical Paper 1", refs_text)
        mock_fetch.assert_not_called()

    # =========================================================================
    # Issue 2 Part A: Offline Templates have no non-existent Fig / Table phrases
    # =========================================================================

    def test_offline_templates_contain_no_figure_or_table_phrases(self):
        """Verify that generated offline papers across all disciplines contain no mentions of Fig. 3, Fig. 6, Table III, Table IV, etc."""
        disciplines = [
            ("Computer Science", "Cloud Microservices Optimization"),
            ("Management", "Strategic Human Resource Alignment"),
            ("Commerce", "High-Frequency Algorithmic Trading"),
            ("Social Science", "Civic Participation in Urban Governance"),
            ("Psychology", "Cognitive Behavioral Interventions for Stress"),
            ("Economics", "Macroeconomic Policy Multipliers"),
            ("Kannada", "ಕನ್ನಡ ಸಾಹಿತ್ಯದಲ್ಲಿ ವಚನ ಚಳವಳಿ")
        ]

        for sub, top in disciplines:
            paper = generate_paper("Author One", "Author Two", sub, top, use_ai=False)
            all_text = []
            if "abstract" in paper:
                all_text.append(paper["abstract"])
            for sec in paper.get("sections", []):
                all_text.extend(sec.get("paragraphs", []))

            combined_text = " ".join(all_text)
            self.assertNotIn("Fig. 3", combined_text, f"Subject {sub} contains Fig. 3")
            self.assertNotIn("Fig. 6", combined_text, f"Subject {sub} contains Fig. 6")
            self.assertNotIn("Table III", combined_text, f"Subject {sub} contains Table III")
            self.assertNotIn("Table IV", combined_text, f"Subject {sub} contains Table IV")
            self.assertFalse(
                sentence_refers_to_figure_or_table(combined_text) if "Table" in combined_text else False,
                f"Subject {sub} contains table references: {combined_text}"
            )

    # =========================================================================
    # Issue 2 Part B: AI Mode strips sentences referring to Fig. or Table
    # =========================================================================

    def test_sentence_refers_to_figure_or_table_detector(self):
        """Verify detection of figure and table sentences vs valid domain terms like hash table."""
        self.assertTrue(sentence_refers_to_figure_or_table("Fig. 3 visualizes the scaling curve."))
        self.assertTrue(sentence_refers_to_figure_or_table("As shown in Fig. 1, latency decreases."))
        self.assertTrue(sentence_refers_to_figure_or_table("See Figure 4 for detailed ablation plots."))
        self.assertTrue(sentence_refers_to_figure_or_table("Table III summarizes the comprehensive comparative performance matrix."))
        self.assertTrue(sentence_refers_to_figure_or_table("The results are reported in Table 2."))
        self.assertTrue(sentence_refers_to_figure_or_table("Refer to the table below for hyperparameters."))

        # Domain terms with 'table' that must NOT be flagged
        self.assertFalse(sentence_refers_to_figure_or_table("We store key-value pairs in a hash table."))
        self.assertFalse(sentence_refers_to_figure_or_table("The compiler maintains an internal symbol table."))
        self.assertFalse(sentence_refers_to_figure_or_table("The router updates its routing table dynamically."))
        self.assertFalse(sentence_refers_to_figure_or_table("We compute the values using a precomputed lookup table."))
        self.assertFalse(sentence_refers_to_figure_or_table("The logic circuit is evaluated with a truth table."))

    def test_strip_figure_and_table_sentences(self):
        """Verify strip_figure_and_table_sentences removes figure and table sentences while keeping others."""
        para = (
            "Empirical evaluation was conducted across rigorous benchmarking iterations. "
            "Fig. 3 visualizes the scaling curve of throughput versus latency. "
            "Steady-state throughput improved consistently across all concurrency tiers. "
            "Table III summarizes the comparative matrix. "
            "A fast hash table is employed for key indexing."
        )
        cleaned = strip_figure_and_table_sentences(para)
        expected = (
            "Empirical evaluation was conducted across rigorous benchmarking iterations. "
            "Steady-state throughput improved consistently across all concurrency tiers. "
            "A fast hash table is employed for key indexing."
        )
        self.assertEqual(cleaned, expected)

    @patch("llm_service.fetch_real_references")
    @patch("llm_service.requests.post")
    def test_ai_mode_strips_figure_and_table_sentences_when_no_visuals(self, mock_post, mock_fetch):
        """Verify that in AI mode, sentences mentioning Fig. or Table are stripped when paper has no visuals."""
        mock_fetch.return_value = []

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_ai_payload = {
            "title": "Quantum Error Correction in Superconducting Circuits",
            "authors": [{"name": "Dr. Alice"}],
            "abstract": "Quantum circuits face decoherence. Fig. 1 illustrates error propagation in qubits. We propose a correction framework.",
            "keywords": ["quantum error correction", "superconducting circuits"],
            "sections": [
                {
                    "number": "I",
                    "heading": "INTRODUCTION",
                    "paragraphs": [
                        "Quantum information processing requires fault tolerance. As shown in Figure 2, fidelity decreases with depth.",
                        "We implement an adaptive stabilizer protocol."
                    ]
                },
                {
                    "number": "II",
                    "heading": "RELATED WORK",
                    "paragraphs": [
                        "Surface codes were studied by Smith et al. [1].",
                        "Table 1 compares existing quantum memory baselines."
                    ]
                },
                {
                    "number": "III",
                    "heading": "PROPOSED METHODOLOGY",
                    "paragraphs": [
                        "Our architecture utilizes a syndrome lookup table to decode errors in real time.",
                        "Fig. 4 depicts the syndrome decoding pipeline."
                    ]
                },
                {
                    "number": "IV",
                    "heading": "RESULTS AND DISCUSSION",
                    "paragraphs": [
                        "Syndrome decoding achieves 99.4% fidelity. Table IV provides the full numerical breakdown.",
                        "Throughput scales linearly with qubit count."
                    ]
                },
                {
                    "number": "V",
                    "heading": "CONCLUSION",
                    "paragraphs": ["This study provides a practical quantum decoder."]
                },
                {
                    "number": "VI",
                    "heading": "FUTURE SCOPE",
                    "paragraphs": ["Future work will scale to multi-node quantum architectures."]
                }
            ],
            "references": ["[1] Quantum Paper A", "[2] Quantum Paper B"]
        }
        mock_resp.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": json.dumps(mock_ai_payload)}]}}]
        }
        mock_post.return_value = mock_resp

        status, paper = generate_paper_via_external_api(
            "Dr. Alice", "", "Computer Science", "Quantum Error Correction in Superconducting Circuits"
        )

        self.assertEqual(status, "SUCCESS")
        self.assertIsNotNone(paper)
        self.assertFalse(paper_has_figures_or_tables(paper))

        # Check abstract
        self.assertNotIn("Fig. 1", paper["abstract"])
        self.assertIn("Quantum circuits face decoherence.", paper["abstract"])
        self.assertIn("We propose a correction framework.", paper["abstract"])

        # Check section paragraphs
        intro_text = " ".join(paper["sections"][0]["paragraphs"])
        self.assertNotIn("Figure 2", intro_text)
        self.assertIn("We implement an adaptive stabilizer protocol.", intro_text)

        related_text = " ".join(paper["sections"][1]["paragraphs"])
        self.assertNotIn("Table 1", related_text)
        self.assertIn("Surface codes were studied by Smith et al. [1].", related_text)

        method_text = " ".join(paper["sections"][2]["paragraphs"])
        self.assertNotIn("Fig. 4", method_text)
        # Verify lookup table was NOT stripped
        self.assertIn("lookup table", method_text)

        results_text = " ".join(paper["sections"][3]["paragraphs"])
        self.assertNotIn("Table IV", results_text)
        self.assertIn("Syndrome decoding achieves 99.4% fidelity.", results_text)
        self.assertIn("Throughput scales linearly with qubit count.", results_text)

    def test_sentences_not_stripped_if_paper_has_figures_or_tables(self):
        """Verify that sentences referencing figures/tables are NOT stripped if paper contains visuals."""
        paper_with_visual = {
            "title": "Quantum Error Correction",
            "results_visual": {"type": "chart", "caption": "Fig. 1. Latency Benchmark"},
            "sections": [
                {
                    "number": "IV",
                    "heading": "RESULTS AND DISCUSSION",
                    "paragraphs": [
                        "Fig. 1 shows the latency benchmark. Performance scales linearly."
                    ]
                }
            ]
        }
        self.assertTrue(paper_has_figures_or_tables(paper_with_visual))
        sanitized = sanitize_figure_and_table_references(paper_with_visual)
        self.assertIn("Fig. 1", sanitized["sections"][0]["paragraphs"][0])


if __name__ == "__main__":
    unittest.main()
