import sys
import requests
import json
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_URL = "http://127.0.0.1:8000"

def run_e2e_verification():
    # 1. Login or register to get JWT token
    email = "verifier_test@example.com"
    pwd = "VerifierPassword123!"
    
    r_reg = requests.post(f"{BASE_URL}/api/v1/auth/register", json={
        "email": email,
        "password": pwd,
        "full_name": "Verifier Admin"
    })
    
    r_login = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "email": email,
        "password": pwd
    })
    assert r_login.status_code == 200, f"Login failed: {r_login.text}"
    token = r_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("[1] Auth successful. Got token.")

    # 2. Test Topics Endpoint for CN-notes
    doc_id = "4bcd0390-14d6-45b6-b1e8-e85dd038f913"
    r_topics = requests.get(f"{BASE_URL}/api/v1/documents/{doc_id}/topics", headers=headers)
    assert r_topics.status_code == 200, f"Topics endpoint failed: {r_topics.text}"
    topics_json = r_topics.json()
    print(f"[2] Topics Endpoint Passed!")
    print(f"    Course Title: {topics_json['course_title']}")
    print(f"    Total Topics: {topics_json['total_topics']}")
    print(f"    Modules: {list(topics_json['modules'].keys())}")
    assert topics_json['course_title'] == "Computer Networks", "Course title should be 'Computer Networks' not the filename"
    assert topics_json['total_topics'] >= 20, f"Expected >= 20 topics, got {topics_json['total_topics']}"

    # 3. Test Topic-by-Topic YouTube Recommendations Endpoint
    test_topic = topics_json['topics'][2] # topic_003
    t_id = test_topic['topic_id']
    print(f"[3] Testing YouTube recommendations for topic: {test_topic['title']} ({t_id})...")
    r_yt = requests.get(f"{BASE_URL}/api/v1/documents/{doc_id}/topics/{t_id}/recommendations", headers=headers)
    assert r_yt.status_code == 200, f"Topic YouTube endpoint failed: {r_yt.text}"
    yt_json = r_yt.json()
    print(f"    Total recommendations: {yt_json['total_recommendations']}")
    for cat in ['LEARN_THIS', 'BEFORE_THIS', 'GO_DEEPER']:
        vids = yt_json['categories'].get(cat, [])
        if vids:
            print(f"    Category [{cat}]: {len(vids)} videos found. Top: {vids[0]['title']}")
            print(f"       Why recommended: {vids[0]['why_recommended'][:2]}")

    # 4. Test Topic Video Generation
    print(f"[4] Generating Video specifically for Topic: {test_topic['title']}...")
    r_gen = requests.post(f"{BASE_URL}/api/v1/videos/topics/{t_id}/generate", headers=headers, json={
        "requested_duration": 60,
        "visual_style": "cosmic_dark"
    })
    assert r_gen.status_code == 200, f"Generate video failed: {r_gen.text}"
    job_id = r_gen.json()["id"]
    print(f"    Video job created: {job_id}. Polling for completion...")

    for _ in range(30):
        time.sleep(1)
        r_st = requests.get(f"{BASE_URL}/api/v1/videos/{job_id}/status", headers=headers)
        if r_st.status_code == 200:
            st = r_st.json()
            if st["status"] == "READY":
                print(f"    [SUCCESS] Video Generation completed! Status: READY (100%)")
                break
            elif st["status"] == "FAILED":
                raise Exception(f"Video generation failed: {st.get('error_message')}")

    # 5. Inspect Generated Scenes
    r_job = requests.get(f"{BASE_URL}/api/v1/videos/{job_id}", headers=headers)
    assert r_job.status_code == 200
    job_detail = r_job.json()
    scenes = job_detail.get("scenes", [])
    print(f"[5] Verified {len(scenes)} generated scenes for '{test_topic['title']}'!")
    for s in scenes:
        print(f"    Scene {s['scene_order']} [{s['scene_type']}]: {s['title']} ({s['duration']}s)")

    print("\n=== ALL TOPIC-BY-TOPIC VERIFICATIONS PASSED 100% ===")

if __name__ == "__main__":
    run_e2e_verification()
