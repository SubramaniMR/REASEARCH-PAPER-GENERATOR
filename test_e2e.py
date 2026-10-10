import requests
import json
import sys
import io

# Ensure UTF-8 output on Windows console
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

BASE_URL = "http://127.0.0.1:5000"

def test_full_application_flow():
    print("=== ResearchGenie End-to-End Test ===")
    
    session = requests.Session()
    
    # 1. Test GET / (HTML template served)
    print("\n1. Testing GET / (HTML Page)...")
    res = session.get(f"{BASE_URL}/")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    assert "ResearchGenie" in res.text
    assert "ieee-paper-sheet" in res.text
    assert "ieee-body-columns" in res.text
    print("   [PASS] HTML rendered with IEEE components.")

    # 2. Test GET /api/subjects
    print("\n2. Testing GET /api/subjects...")
    res = session.get(f"{BASE_URL}/api/subjects")
    assert res.status_code == 200
    sub_data = res.json()
    assert sub_data["success"] is True
    subjects = [s["name"] for s in sub_data["subjects"]]
    print(f"   [PASS] Found {len(subjects)} subjects: {', '.join(subjects)}")
    assert "Kannada" in subjects
    assert "Computer Science" in subjects

    # 3. Test Signup Flow
    print("\n3. Testing POST /api/auth/signup...")
    user_payload = {
        "username": "dr_chandrashekhar",
        "email": "chandu@research.edu",
        "password": "Password123!",
        "confirmPassword": "Password123!"
    }
    res = session.post(f"{BASE_URL}/api/auth/signup", json=user_payload)
    if res.status_code == 400 and "already" in res.json().get("message", ""):
        print("   [INFO] User already exists, proceeding to login...")
    else:
        assert res.status_code in [200, 201], f"Signup failed: {res.text}"
        print("   [PASS] User dr_chandrashekhar signed up successfully.")

    # 4. Test Login Flow
    print("\n4. Testing POST /api/auth/login...")
    login_res = session.post(f"{BASE_URL}/api/auth/login", json={
        "identifier": "dr_chandrashekhar",
        "password": "Password123!"
    })
    assert login_res.status_code == 200, f"Login failed: {login_res.text}"
    login_data = login_res.json()
    assert login_data["success"] is True
    print(f"   [PASS] Logged in as: {login_data['user']['username']}")

    # 5. Test Session Check GET /api/auth/me
    print("\n5. Testing GET /api/auth/me...")
    me_res = session.get(f"{BASE_URL}/api/auth/me")
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["authenticated"] is True
    assert me_data["user"]["username"] == "dr_chandrashekhar"
    print("   [PASS] User session verified via cookie.")

    # 6. Test IEEE Paper Generation with Topic Grounding (Transformer Architecture)
    print("\n6. Testing POST /api/generate-paper (Transformer / Edge AI Topic Grounding)...")
    transformer_res = session.post(f"{BASE_URL}/api/generate-paper", json={
        "author1": "Dr. Chandrashekhar",
        "author2": "Prof. Emily Vance",
        "subject": "Computer Science",
        "topic": "Transformer Architecture Optimization for Edge AI Computing"
    })
    assert transformer_res.status_code == 200, f"Transformer paper generation failed: {transformer_res.text}"
    t_paper = transformer_res.json()["paper"]
    print(f"   [PASS] Title: {t_paper['title']}")
    print(f"   [PASS] Extracted Terms: {', '.join(t_paper.get('extracted_topic_terms', []))}")
    print(f"   [PASS] Keyword Density Pass: {t_paper.get('keyword_density_pass')} ({t_paper.get('keyword_density_ratio')}%)")
    assert t_paper.get("keyword_density_pass") is True

    # Verify domain terms in body
    assert len(t_paper.get('sections', [])) == 6, f"Expected 6 sections, got {len(t_paper.get('sections', []))}"
    assert len(t_paper.get('references', [])) == 10, f"Expected 10 references, got {len(t_paper.get('references', []))}"
    assert any("FUTURE" in s.get("heading", "").upper() for s in t_paper.get('sections', [])), "Section VI Future Scope missing"
    body_text = " ".join([
        s['heading'] + " " + " ".join(s.get('paragraphs', []))
        for s in t_paper.get('sections', [])
    ]).lower()
    assert "attention" in body_text or "quantization" in body_text or "edge" in body_text
    print("   [PASS] 6 sections and 10 references validated with topic terms (attention, quantization, edge).")

    # Verify visual attachment in CS Results section
    results_sec = t_paper['sections'][3]
    assert "visual" in results_sec, "Expected visual (chart/table) in Results section for quantitative CS paper"
    print(f"   [PASS] IEEE Visual Generated: {results_sec['visual']['type']} ({results_sec['visual']['caption']})")

    # 7. Test IEEE Paper Generation (Kannada Script Grounding)
    print("\n7. Testing POST /api/generate-paper (Kannada Subject Grounding)...")
    kannada_res = session.post(f"{BASE_URL}/api/generate-paper", json={
        "author1": "ಪ್ರೊ. ಚಂದ್ರಶೇಖರ್",
        "author2": "ಡಾ. ಮಲ್ಲಿಕಾರ್ಜುನ್",
        "subject": "Kannada",
        "topic": "ಕನ್ನಡ ಸಾಹಿತ್ಯದಲ್ಲಿ ವಚನ ಚಳವಳಿಯ ಸಾಮಾಜಿಕ ಹಾಗೂ ಸಾಂಸ್ಕೃತಿಕ ಪ್ರಭಾವ"
    })
    assert kannada_res.status_code == 200, f"Kannada paper generation failed: {kannada_res.text}"
    k_paper = kannada_res.json()["paper"]
    print(f"   [PASS] Kannada Title: {k_paper['title']}")
    print(f"   [PASS] Kannada Abstract: {k_paper['abstract'][:100]}...")
    print(f"   [PASS] Kannada Keywords: {', '.join(k_paper['keywords'][:4])}")
    print(f"   [PASS] Kannada Sections ({len(k_paper['sections'])}):")
    for s in k_paper["sections"]:
        print(f"          - {s['number']}. {s['heading']}")
    assert len(k_paper["sections"]) == 6, f"Expected 6 sections in Kannada paper, got {len(k_paper['sections'])}"
    assert len(k_paper["references"]) == 10, f"Expected 10 references in Kannada paper, got {len(k_paper['references'])}"
    print(f"   [PASS] Kannada References (10 items): {k_paper['references'][0]}")
    # Verify NO visual in Kannada qualitative paper
    assert "visual" not in k_paper['sections'][3], "Kannada paper must NOT generate a chart"
    print("   [PASS] Kannada paper correctly skipped visual chart (qualitative content).")

    # 7.5 Test Rule-Based Generation Mode (use_ai: False)
    print("\n7.5 Testing POST /api/generate-paper with use_ai=False (Manual Rule-Based Mode)...")
    offline_res = session.post(f"{BASE_URL}/api/generate-paper", json={
        "author1": "Dr. Offline Researcher",
        "author2": "Prof. Local System",
        "subject": "Management",
        "topic": "Strategic Supply Chain Governance",
        "use_ai": False
    })
    assert offline_res.status_code == 200, f"Offline paper generation failed: {offline_res.text}"
    off_paper = offline_res.json()["paper"]
    assert off_paper.get("engine_used") == "fallback", f"Expected engine_used == 'fallback', got {off_paper.get('engine_used')}"
    assert len(off_paper.get("sections", [])) == 6, f"Expected 6 sections, got {len(off_paper.get('sections', []))}"
    assert len(off_paper.get("references", [])) == 10, f"Expected 10 references, got {len(off_paper.get('references', []))}"
    assert "rule-based template engine" in off_paper.get("generation_note", "").lower()
    print(f"   [PASS] Offline paper engine_used: {off_paper.get('engine_used')}")
    print(f"   [PASS] Offline paper generation_note: {off_paper.get('generation_note')}")
    print(f"   [PASS] Offline paper generator_engine: {off_paper.get('generator_engine')}")

    # 7.8 Test Academic Originality / Plagiarism Check Endpoint
    print("\n7.8 Testing POST /api/check-plagiarism (Academic Originality Check)...")
    plag_res = session.post(f"{BASE_URL}/api/check-plagiarism", json={
        "paper": off_paper
    })
    assert plag_res.status_code == 200, f"Plagiarism check failed: {plag_res.text}"
    plag_data = plag_res.json()
    assert plag_data["success"] is True
    assert "similarity_score" in plag_data
    assert "originality_score" in plag_data
    assert "status" in plag_data
    assert "status_level" in plag_data
    assert "message" in plag_data
    print(f"   [PASS] Plagiarism Similarity Score: {plag_data['similarity_score']}%")
    print(f"   [PASS] Plagiarism Originality Score: {plag_data['originality_score']}%")
    print(f"   [PASS] Originality Status: {plag_data['status']} ({plag_data['status_level']})")
    print(f"   [PASS] Academic Assessment: {plag_data['message']}")

    # 8. Test Logout
    print("\n8. Testing POST /api/auth/logout...")
    logout_res = session.post(f"{BASE_URL}/api/auth/logout")
    assert logout_res.status_code == 200
    me_after = session.get(f"{BASE_URL}/api/auth/me").json()
    assert me_after["authenticated"] is False
    print("   [PASS] Logout successful, session cleared.")


    print("\n=======================================================")
    print(" ALL TESTS PASSED SUCCESSFULLY! ResearchGenie is READY!")
    print("=======================================================")

if __name__ == "__main__":
    test_full_application_flow()
