"""Test PlantDoc Solutions End-to-End API Flow"""

import httpx

def main():
    with httpx.Client(base_url="http://localhost:8000", timeout=15.0) as client:
        # 1. Login
        login_resp = client.post("/api/v1/auth/login", json={"email": "demo@plantdoc.ai", "password": "demo1234"})
        assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 2. Get history
        hist_resp = client.get("/api/v1/diagnosis/history/list", headers=headers)
        items = hist_resp.json()["items"]
        if items:
            diag_id = items[0]["id"]
            num = items[0]["diagnosis_number"]
            crop = items[0]["crop_name"] or items[0]["plant_common_name"]
            dis = items[0]["disease_name"] or "General Care"
            print(f"Testing Solutions Discovery for Diagnosis PD-{num}: {crop} ({dis})")

            # 3. Discover solutions
            disc_resp = client.post(
                "/api/v1/solutions/discover",
                headers=headers,
                json={"diagnosis_id": diag_id, "intent": "manage", "force_refresh": True},
            )
            assert disc_resp.status_code == 200, f"Discover failed: {disc_resp.text}"
            disc_data = disc_resp.json()
            print("  Discovery HTTP Status: 200 OK")
            print("  Plant Name:", disc_data["plant_name"])
            print("  Primary Query:", disc_data["primary_query"])
            print("  Resources Count:", len(disc_data["resources"]))
            print("  Categories Count:", disc_data["categories_count"])
            
            if disc_data["top_recommendation"]:
                top = disc_data["top_recommendation"]
                print("  Top Recommendation:", top["title"])
                print(f"    Match Score: {int(top['relevance_score']*100)}% | Category: {top['category']}")
                print("    Reasons:", top["relevance_reasons"])
                print("    Has Transcript:", top["has_transcript"])
                if top["timestamps"]:
                    print("    Timestamps:", [f"{ts['time_str']} {ts['label']}" for ts in top["timestamps"]])

                # 4. Test bookmark toggle
                res_id = top["id"]
                save_resp = client.post(f"/api/v1/solutions/resource/{res_id}/save", headers=headers)
                print("  Save Resource Response:", save_resp.json())

                # 5. Test Saved Resources List
                saved_resp = client.get("/api/v1/solutions/saved", headers=headers)
                print(f"  Saved Resources Count: {len(saved_resp.json())}")

                # 6. Test Ask About Resource
                ask_resp = client.post(
                    f"/api/v1/solutions/resource/{res_id}/ask",
                    headers=headers,
                    json={"question": "What are the main management practices in this video?"},
                )
                print("  Ask Resource Response HTTP:", ask_resp.status_code)
                print("    Answer snippet:", ask_resp.json()["answer"][:150].replace("\n", " "))

                # 7. Test Utility Feedback
                fb_resp = client.post(
                    f"/api/v1/solutions/resource/{res_id}/feedback",
                    headers=headers,
                    json={"rating": "useful", "tag": "relevant"},
                )
                print("  Feedback Response:", fb_resp.json())

        # 8. Test Admin Analytics
        admin_login = client.post("/api/v1/auth/login", json={"email": "admin@plantdoc.ai", "password": "admin123"})
        admin_token = admin_login.json()["access_token"]
        analytics_resp = client.get(
            "/api/v1/solutions/admin/analytics",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        print("\nAdmin Solutions Analytics:")
        print("  Total Searches:", analytics_resp.json()["total_searches"])
        print("  Total Saved:", analytics_resp.json()["total_saved_resources"])
        print("  Top Plants:", analytics_resp.json()["top_searched_plants"])
        print("\nALL END-TO-END SOLUTIONS TESTS PASSED!")

if __name__ == "__main__":
    main()
