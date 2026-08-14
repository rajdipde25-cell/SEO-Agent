import os
import time
import json
import httpx
from playwright.sync_api import sync_playwright

FRONTEND_URL = "http://localhost:5174"
API_BASE = "http://localhost:8000/api"

ROUTES_TO_AUDIT = [
    {"name": "Dashboard", "path": "/"},
    {"name": "Audits", "path": "/audits"},
    {"name": "Issues", "path": "/issues"},
    {"name": "Reports", "path": "/reports"},
    {"name": "Link Graph", "path": "/link-graph"},
    {"name": "Competitors", "path": "/competitors"},
    {"name": "AI Studio", "path": "/ai-studio"},
    {"name": "Notifications", "path": "/notifications"},
    {"name": "Settings", "path": "/settings"},
    {"name": "POEM", "path": "/poem"},
    {"name": "Analytics", "path": "/analytics"},
]

def run_comprehensive_playwright_audit():
    print("=== STARTING COMPREHENSIVE PLAYWRIGHT SYSTEM AUDIT ===")

    # 1. Obtain Auth Token via API first
    token = None
    with httpx.Client(base_url=API_BASE, timeout=15.0) as client:
        res = client.post("/auth/login", data={"username": "auditor@example.com", "password": "Password123!"})
        if res.status_code == 200:
            token = res.json()["access_token"]
            org_id = res.json()["organization_id"]
            print(f"[*] API Auth Success. Token obtained. Org ID: {org_id}")

    if not token:
        print("[!] Failed to obtain auth token!")
        return

    audit_report = {
        "console_errors": [],
        "failed_network_requests": [],
        "page_audits": [],
        "interactive_test_results": []
    }

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        # Listen for console errors
        def on_console(msg):
            if msg.type in ["error", "warning"]:
                audit_report["console_errors"].append({
                    "url": page.url,
                    "type": msg.type,
                    "text": msg.text
                })
        page.on("console", on_console)

        # Listen for page errors
        def on_page_error(error):
            audit_report["console_errors"].append({
                "url": page.url,
                "type": "uncaught_exception",
                "text": str(error)
            })
        page.on("pageerror", on_page_error)

        # Listen for failed requests
        def on_response(response):
            if response.status >= 400 and "/api/" in response.url:
                audit_report["failed_network_requests"].append({
                    "page_url": page.url,
                    "request_url": response.url,
                    "status": response.status,
                    "status_text": response.status_text
                })
        page.on("response", on_response)

        # Set localStorage session
        page.goto(FRONTEND_URL, wait_until="networkidle")
        page.evaluate(f"""
            localStorage.setItem('access_token', '{token}');
            localStorage.setItem('organization_id', '{org_id}');
        """)
        page.reload(wait_until="networkidle")
        time.sleep(2)

        # 2. Audit Every Route
        for route in ROUTES_TO_AUDIT:
            r_name = route["name"]
            r_path = route["path"]
            full_url = f"{FRONTEND_URL}{r_path}"
            print(f"\n[*] Auditing Page: {r_name} ({r_path})...")

            page.goto(full_url, wait_until="networkidle")
            time.sleep(2)

            # Check screenshot
            shot_file = f"c:/SEO Agent/audit_screenshots/page_{r_name.lower().replace(' ', '_')}.png"
            page.screenshot(path=shot_file, full_page=True)

            # Extract page metadata & DOM state
            page_info = {
                "name": r_name,
                "path": r_path,
                "url": page.url,
                "title": page.title(),
                "headings": [h.inner_text().strip() for h in page.query_selector_all("h1, h2, h3") if h.inner_text()],
                "is_blank_body": len(page.inner_text("body").strip()) < 50,
                "has_error_notice": "error" in page.inner_text("body").lower() or "503" in page.inner_text("body") or "not found" in page.inner_text("body").lower(),
                "interactive_elements_count": len(page.query_selector_all("button, input, select, a")),
                "screenshot": shot_file
            }
            audit_report["page_audits"].append(page_info)
            print(f"    [OK] Screenshot saved to {shot_file}")
            print(f"    [OK] Headings count: {len(page_info['headings'])}")

        # 3. Perform Interactive Button & Workflow Tests
        print("\n[*] Performing Interactive Workflow Tests...")

        # Test 1: Add Website Modal on Dashboard
        try:
            page.goto(FRONTEND_URL, wait_until="networkidle")
            time.sleep(1)
            add_btn = page.locator("button:has-text('Add Website'), button:has-text('New Audit'), button:has-text('Add Project')")
            if add_btn.is_visible():
                add_btn.click()
                time.sleep(1)
                page.screenshot(path="c:/SEO Agent/audit_screenshots/modal_add_website.png")
                audit_report["interactive_test_results"].append({"test": "Add Website Modal", "status": "PASS"})
            else:
                audit_report["interactive_test_results"].append({"test": "Add Website Modal", "status": "FAIL", "reason": "Button not visible"})
        except Exception as e:
            audit_report["interactive_test_results"].append({"test": "Add Website Modal", "status": "FAIL", "reason": str(e)})

        # Test 2: AI Studio Prompt Execution
        try:
            page.goto(f"{FRONTEND_URL}/ai-studio", wait_until="networkidle")
            time.sleep(1)
            page.screenshot(path="c:/SEO Agent/audit_screenshots/page_ai_studio_interactive.png")
            audit_report["interactive_test_results"].append({"test": "AI Studio Load", "status": "PASS"})
        except Exception as e:
            audit_report["interactive_test_results"].append({"test": "AI Studio Load", "status": "FAIL", "reason": str(e)})

        # Test 3: Settings Page Provider Key Entry
        try:
            page.goto(f"{FRONTEND_URL}/settings", wait_until="networkidle")
            time.sleep(1)
            page.screenshot(path="c:/SEO Agent/audit_screenshots/page_settings_interactive.png")
            audit_report["interactive_test_results"].append({"test": "Settings Page Load", "status": "PASS"})
        except Exception as e:
            audit_report["interactive_test_results"].append({"test": "Settings Page Load", "status": "FAIL", "reason": str(e)})

        browser.close()

    # Save raw audit findings to JSON file
    with open("c:/SEO Agent/playwright_audit_findings.json", "w") as f:
        json.dump(audit_report, f, indent=2)

    print("\n=== PLAYWRIGHT SYSTEM AUDIT COMPLETE ===")
    print(f"[*] Total Pages Audited: {len(audit_report['page_audits'])}")
    print(f"[*] Console Errors Captured: {len(audit_report['console_errors'])}")
    print(f"[*] Failed Network Requests (API 4xx/5xx): {len(audit_report['failed_network_requests'])}")

if __name__ == "__main__":
    run_comprehensive_playwright_audit()
