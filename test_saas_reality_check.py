import os
import time
import json
import httpx
from playwright.sync_api import sync_playwright

API_BASE = "http://localhost:8000/api"
FRONTEND_URL = "http://localhost:5174"
TEST_TARGET_URL = "https://example.com"
TEST_SITE_NAME = "Example Domain Test"

def run_backend_audit():
    print("=== STEP 1: Running Backend Audit via REST API ===")
    with httpx.Client(base_url=API_BASE, timeout=45.0) as client:
        # 1. Health check
        res = client.get("http://localhost:8000/")
        print(f"[*] Health Check Status: {res.status_code}")

        # 2. Register or Login Test User
        email = "auditor@example.com"
        password = "Password123!"
        
        # Try register
        res_reg = client.post("/auth/register", json={
            "email": email,
            "password": password,
            "full_name": "SaaS Auditor"
        })
        
        # Login
        res_login = client.post("/auth/login", data={
            "username": email,
            "password": password
        })
        
        if res_login.status_code != 200:
            print(f"[!] Login failed: {res_login.status_code} {res_login.text}")
            return None

        token_data = res_login.json()
        token = token_data["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print(f"[*] Successfully authenticated as {email}. Org ID: {token_data['organization_id']}")

        # 3. Get websites or create one
        res = client.get("/websites", headers=headers)
        websites = res.json() if res.status_code == 200 else []
        site = next((w for w in websites if "example.com" in w.get("root_url", "")), None)
        
        if not site:
            # Create project first
            res_p = client.get("/websites/projects", headers=headers)
            projects = res_p.json() if res_p.status_code == 200 else []
            if not projects:
                res_p = client.post("/websites/projects?name=SaaS+Audit+Project", headers=headers)
                project_id = res_p.json()["id"]
            else:
                project_id = projects[0]["id"]

            res = client.post("/websites/", headers=headers, json={
                "project_id": str(project_id),
                "name": TEST_SITE_NAME,
                "root_url": TEST_TARGET_URL
            })
            if res.status_code != 201:
                print(f"[!] Create website failed: {res.status_code} {res.text}")
                return None
            site = res.json()
            
        website_id = site["id"]
        print(f"[*] Website ID: {website_id} ({site['root_url']})")

        # 4. Trigger Scan
        res = client.post(f"/scans/websites/{website_id}", headers=headers)
        if res.status_code != 201:
            print(f"[!] Trigger scan failed: {res.status_code} {res.text}")
            return None
        scan_data = res.json()
        scan_id = scan_data["id"]
        print(f"[*] Triggered Scan ID: {scan_id}, Initial Status: {scan_data.get('status')}")

        # 5. Wait for scan completion
        for _ in range(40):
            time.sleep(2)
            s_res = client.get(f"/scans/{scan_id}", headers=headers)
            s_data = s_res.json()
            status = s_data.get("status")
            c_pages = s_data.get("pages_crawled", 0)
            print(f"    - Crawling... Status: {status}, Crawled Pages: {c_pages}")
            if status in ["completed", "failed"]:
                break
                
        # 6. Fetch Scan Results & Category Scores
        res = client.get(f"/scans/{scan_id}", headers=headers)
        final_scan = res.json()

        res_scores = client.get(f"/scans/{scan_id}/scores", headers=headers)
        category_scores = res_scores.json() if res_scores.status_code == 200 else []

        res_geo = client.get(f"/scans/{scan_id}/geo-strategy", headers=headers)
        geo_strategy = res_geo.json() if res_geo.status_code == 200 else {}

        print("\n[*] Final Scan Summary:")
        print(f"    - Status: {final_scan.get('status')}")
        print(f"    - Pages Crawled: {final_scan.get('pages_crawled')}")
        print(f"    - Category Scores Count: {len(category_scores)}")
        for cs in category_scores:
            print(f"      • {cs.get('category')}: {cs.get('score')}/{cs.get('max_score')}")

        # 7. Fetch Issues
        res = client.get(f"/issues?website_id={website_id}", headers=headers)
        issues = res.json().get("items", []) if res.status_code == 200 else []
        print(f"[*] Found {len(issues)} Issues for this site.")
        for idx, issue in enumerate(issues[:5], 1):
            print(f"    {idx}. [{issue.get('severity')}] {issue.get('title')} ({issue.get('category')})")

        # 8. Test Real AI Search Execution Endpoint
        res = client.post(f"/analytics/{website_id}/ai-simulation", headers=headers, json={
            "query": "What is example.com?",
            "engine": "chatgpt"
        })
        ai_res = res.json() if res.status_code == 200 else {}
        print("\n[*] AI Search Evaluation Result:")
        print(f"    - Cited: {ai_res.get('is_cited')}")
        print(f"    - Live Call: {ai_res.get('is_live_call')}")
        print(f"    - Provider: {ai_res.get('provider_used')}")
        if ai_res.get('real_llm_response'):
            print(f"    - Response Snippet: {ai_res.get('real_llm_response')[:120]}...")

        return {
            "token": token,
            "website_id": website_id,
            "scan_id": scan_id,
            "issues_count": len(issues),
            "issues": issues,
            "final_scan": final_scan,
            "category_scores": category_scores,
            "geo_strategy": geo_strategy,
            "ai_res": ai_res
        }

def run_playwright_e2e(audit_data):
    print("\n=== STEP 2: Running Playwright Browser Automation & UI Inspection ===")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()

        # 1. Inject LocalStorage token & org_id directly
        print("[*] Setting Auth Session in Playwright Browser...")
        page.goto(FRONTEND_URL, wait_until="networkidle")
        page.evaluate(f"""
            localStorage.setItem('access_token', '{audit_data['token']}');
            localStorage.setItem('organization_id', '{audit_data['final_scan']['website_id']}');
        """)
        page.goto(FRONTEND_URL, wait_until="networkidle")
        time.sleep(3)

        # 2. Dashboard Screenshot
        print("[*] Inspecting Dashboard UI...")
        page.screenshot(path="c:/SEO Agent/dashboard_screenshot.png")
        print("    [OK] Dashboard Screenshot captured at c:/SEO Agent/dashboard_screenshot.png")

        # 3. Analytics Screenshot
        print("[*] Inspecting Analytics UI...")
        page.goto(f"{FRONTEND_URL}/analytics", wait_until="networkidle")
        time.sleep(2)
        page.screenshot(path="c:/SEO Agent/analytics_screenshot.png")
        print("    [OK] Analytics Screenshot captured at c:/SEO Agent/analytics_screenshot.png")

        # 4. Issues Screenshot
        print("[*] Inspecting Issues UI...")
        page.goto(f"{FRONTEND_URL}/issues", wait_until="networkidle")
        time.sleep(2)
        page.screenshot(path="c:/SEO Agent/issues_screenshot.png")
        print("    [OK] Issues Screenshot captured at c:/SEO Agent/issues_screenshot.png")

        browser.close()

if __name__ == "__main__":
    data = run_backend_audit()
    run_playwright_e2e(data)
    print("\n=== Audit Execution Complete ===")
