import os
import time
import json
import httpx
from playwright.sync_api import sync_playwright

API_BASE = "http://localhost:8000/api"
FRONTEND_URL = "http://localhost:5174"

def run_deep_research():
    print("=== STARTING DEEP PRODUCT RESEARCH & COMPONENT AUDIT ===")
    
    # 1. Login & Token
    with httpx.Client(base_url=API_BASE, timeout=15.0) as client:
        res = client.post("/auth/login", data={"username": "auditor@example.com", "password": "Password123!"})
        token = res.json()["access_token"]
        org_id = res.json()["organization_id"]
        headers = {"Authorization": f"Bearer {token}"}
        print(f"[*] Authenticated successfully. Org ID: {org_id}")

        # 2. Inspect Websites & Scans
        websites = client.get("/websites/", headers=headers).json()
        print(f"[*] Total Tracked Websites in DB: {len(websites)}")

        site = websites[0]
        website_id = site["id"]
        scans = client.get(f"/scans/websites/{website_id}", headers=headers).json().get("items", [])
        scan = scans[0] if scans else None
        scan_id = scan["id"] if scan else None

        print(f"[*] Target Website: {site['root_url']} (ID: {website_id})")
        print(f"[*] Target Scan ID: {scan_id}")

        # 3. Component Deep Dives
        # A. Link Graph
        pages = client.get(f"/scans/{scan_id}/pages", headers=headers).json().get("items", []) if scan_id else []
        print(f"    - Pages Crawled in Scan: {len(pages)}")

        # B. Category Scores
        scores = client.get(f"/scans/{scan_id}/scores", headers=headers).json() if scan_id else []
        print(f"    - Category Scores Computed: {len(scores)}")

        # C. Issues
        issues = client.get(f"/issues/?website_id={website_id}", headers=headers).json().get("items", [])
        print(f"    - Total Issues in Queue: {len(issues)}")

        # D. POEM Entries
        poem = client.get(f"/websites/{website_id}/poem", headers=headers).json()
        print(f"    - POEM Entries Count: {len(poem)}")

        # E. AI Providers
        providers = client.get("/providers/", headers=headers).json()
        print(f"    - AI Providers Configured: {len(providers)}")

        research_summary = {
            "website_count": len(websites),
            "scan_id": scan_id,
            "pages_crawled": len(pages),
            "category_scores_count": len(scores),
            "issues_count": len(issues),
            "poem_entries_count": len(poem),
            "ai_providers_count": len(providers),
            "top_issues": [
                {"rule_id": i["rule_id"], "severity": i["severity"], "category": i["category"]}
                for i in issues[:10]
            ],
            "scores_summary": {s["category"]: s["score"] for s in scores}
        }

        with open("c:/SEO Agent/research_summary.json", "w") as f:
            json.dump(research_summary, f, indent=2)

        print("[*] Research summary exported to c:/SEO Agent/research_summary.json")

def run_playwright_feature_check():
    print("\n=== RUNNING PLAYWRIGHT DEEP FEATURE INSPECTION ===")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        # Login
        page.goto(FRONTEND_URL, wait_until="networkidle")
        token = httpx.post(f"{API_BASE}/auth/login", data={"username": "auditor@example.com", "password": "Password123!"}).json()["access_token"]
        org_id = httpx.post(f"{API_BASE}/auth/login", data={"username": "auditor@example.com", "password": "Password123!"}).json()["organization_id"]
        
        page.evaluate(f"""
            localStorage.setItem('access_token', '{token}');
            localStorage.setItem('organization_id', '{org_id}');
        """)
        page.reload(wait_until="networkidle")
        time.sleep(2)

        # Inspect Link Graph Topology rendering
        page.goto(f"{FRONTEND_URL}/link-graph", wait_until="networkidle")
        time.sleep(2)
        page.screenshot(path="c:/SEO Agent/audit_screenshots/deep_link_graph.png")
        print("    [✓] Link Graph topology rendering captured.")

        # Inspect POEM Framework rendering
        page.goto(f"{FRONTEND_URL}/poem", wait_until="networkidle")
        time.sleep(2)
        page.screenshot(path="c:/SEO Agent/audit_screenshots/deep_poem.png")
        print("    [✓] POEM framework rendering captured.")

        browser.close()

if __name__ == "__main__":
    run_deep_research()
    run_playwright_feature_check()
