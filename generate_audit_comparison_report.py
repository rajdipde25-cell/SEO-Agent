import httpx
import json

API_BASE = "http://localhost:8000/api"
TARGET_URL = "https://example.com"

def generate_comparison():
    with httpx.Client(base_url=API_BASE, timeout=30.0) as client:
        # 1. Login
        res_login = client.post("/auth/login", data={"username": "auditor@example.com", "password": "Password123!"})
        token = res_login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 2. Fetch site & scan details
        websites = client.get("/websites/", headers=headers).json()
        site = websites[0]
        website_id = site["id"]
        
        scans = client.get(f"/scans/websites/{website_id}", headers=headers).json()["items"]
        scan_id = scans[0]["id"]
        scan_details = client.get(f"/scans/{scan_id}", headers=headers).json()
        scores = client.get(f"/scans/{scan_id}/scores", headers=headers).json()
        issues_res = client.get(f"/issues/?website_id={website_id}", headers=headers).json()
        issues = issues_res.get("items", [])

        # 3. Perform Independent HTTP/HTML Audit
        indep_res = httpx.get(TARGET_URL, follow_redirects=True)
        indep_headers = indep_res.headers
        indep_html = indep_res.text.lower()

        indep_audit = {
            "status_code": indep_res.status_code,
            "has_hsts": "strict-transport-security" in indep_headers,
            "has_csp": "content-security-policy" in indep_headers,
            "has_x_frame_options": "x-frame-options" in indep_headers,
            "has_x_content_type_options": "x-content-type-options" in indep_headers,
            "has_canonical": '<link rel="canonical"' in indep_html or "<link rel='canonical'" in indep_html,
            "has_og_title": 'property="og:title"' in indep_html or "property='og:title'" in indep_html,
            "has_og_description": 'property="og:description"' in indep_html or "property='og:description'" in indep_html,
            "has_og_image": 'property="og:image"' in indep_html or "property='og:image'" in indep_html,
            "has_twitter_card": 'name="twitter:card"' in indep_html or "name='twitter:card'" in indep_html,
            "has_json_ld": 'type="application/ld+json"' in indep_html or "type='application/ld+json'" in indep_html,
            "has_meta_description": '<meta name="description"' in indep_html or '<meta name=\'description\'' in indep_html,
        }

        # 4. Map WIP detected issues by rule_id
        wip_issues_map = {i["rule_id"]: i for i in issues}

        comparison = {
            "wip_pages_crawled": scan_details.get("pages_crawled"),
            "wip_total_issues_count": len(issues),
            "wip_category_scores": {s["category"]: s["score"] for s in scores},
            "wip_detected_issues": [
                {
                    "rule_id": i["rule_id"],
                    "title": i["title"],
                    "severity": i["severity"],
                    "category": i["category"]
                }
                for i in issues
            ],
            "independent_findings": indep_audit
        }

        return comparison

if __name__ == "__main__":
    comp = generate_comparison()
    print("=== AUDIT COMPARISON ANALYSIS ===")
    print(json.dumps(comp, indent=2))
