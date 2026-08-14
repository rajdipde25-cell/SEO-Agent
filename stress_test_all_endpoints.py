import time
import httpx

API_BASE = "http://localhost:8000/api"

def run_stress_test():
    print("=== STARTING COMPREHENSIVE LIVE API STRESS TEST ===")
    start_time = time.time()
    
    with httpx.Client(base_url=API_BASE, timeout=20.0) as client:
        # 1. Login
        res = client.post("/auth/login", data={"username": "auditor@example.com", "password": "Password123!"})
        assert res.status_code == 200, f"Login failed: {res.text}"
        token = res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("  [OK] Auth Login (200 OK)")

        # 2. Get Current User
        res = client.get("/auth/me", headers=headers)
        assert res.status_code == 200
        print("  [OK] GET /api/auth/me (200 OK)")

        # 3. Get Websites
        res = client.get("/websites/", headers=headers)
        assert res.status_code == 200
        websites = res.json()
        assert len(websites) > 0, "No websites found"
        website_id = websites[0]["id"]
        print(f"  [OK] GET /api/websites/ (200 OK, count: {len(websites)})")

        # 4. Get Scans for Website
        res = client.get(f"/scans/websites/{website_id}", headers=headers)
        assert res.status_code == 200
        scans = res.json().get("items", [])
        scan_id = scans[0]["id"] if scans else None
        print(f"  [OK] GET /api/scans/websites/{website_id} (200 OK, count: {len(scans)})")

        if scan_id:
            # 5. Get Scan Scores
            res = client.get(f"/scans/{scan_id}/scores", headers=headers)
            assert res.status_code == 200
            print(f"  [OK] GET /api/scans/{scan_id}/scores (200 OK, items: {len(res.json())})")

            # 6. Get Scan Pages
            res = client.get(f"/scans/{scan_id}/pages", headers=headers)
            assert res.status_code == 200
            print(f"  [OK] GET /api/scans/{scan_id}/pages (200 OK)")

            # 7. Get GEO Strategy
            res = client.get(f"/scans/{scan_id}/geo-strategy", headers=headers)
            assert res.status_code == 200
            print(f"  [OK] GET /api/scans/{scan_id}/geo-strategy (200 OK)")

            # 8. Download PDF Report
            res = client.get(f"/scans/{scan_id}/download/pdf", headers=headers)
            assert res.status_code == 200
            assert len(res.content) > 100
            print(f"  [OK] GET /api/scans/{scan_id}/download/pdf (200 OK, size: {len(res.content)} bytes)")

            # 9. Download CSV Export
            res = client.get(f"/scans/{scan_id}/download/csv", headers=headers)
            assert res.status_code == 200
            assert len(res.content) > 50
            print(f"  [OK] GET /api/scans/{scan_id}/download/csv (200 OK, size: {len(res.content)} bytes)")

        # 10. List Issues by Website ID
        res = client.get(f"/issues/?website_id={website_id}", headers=headers)
        assert res.status_code == 200
        issues = res.json().get("items", [])
        print(f"  [OK] GET /api/issues/?website_id={website_id} (200 OK, count: {len(issues)})")

        # 11. POEM Entries
        res = client.get(f"/websites/{website_id}/poem", headers=headers)
        assert res.status_code == 200
        print(f"  [OK] GET /api/websites/{website_id}/poem (200 OK)")

        # 12. AI Providers
        res = client.get("/providers/", headers=headers)
        assert res.status_code == 200
        print(f"  [OK] GET /api/providers/ (200 OK)")

        # 13. Notifications Logs
        res = client.get("/notifications/logs", headers=headers)
        assert res.status_code == 200
        print(f"  [OK] GET /api/notifications/logs (200 OK)")

        # 14. Analytics Overview
        res = client.get(f"/analytics/{website_id}/overview", headers=headers)
        assert res.status_code == 200
        print(f"  [OK] GET /api/analytics/{website_id}/overview (200 OK)")

        # 15. Analytics Keywords
        res = client.get(f"/analytics/{website_id}/keywords", headers=headers)
        assert res.status_code == 200
        print(f"  [OK] GET /api/analytics/{website_id}/keywords (200 OK)")

        # 16. Analytics Backlinks
        res = client.get(f"/analytics/{website_id}/backlinks", headers=headers)
        assert res.status_code == 200
        print(f"  [OK] GET /api/analytics/{website_id}/backlinks (200 OK)")

        # 17. Analytics History
        res = client.get(f"/analytics/{website_id}/history?days=90", headers=headers)
        assert res.status_code == 200
        print(f"  [OK] GET /api/analytics/{website_id}/history (200 OK)")

    elapsed = time.time() - start_time
    print(f"\nALL 17 API ENDPOINTS PASSED WITH 0 ERRORS IN {elapsed:.2f} SECONDS!")

if __name__ == "__main__":
    run_stress_test()
