import httpx
import json

API_BASE = "http://localhost:8000/api"
TARGET_URL = "https://example.com"

def get_wip_report():
    with httpx.Client(base_url=API_BASE, timeout=30.0) as client:
        # Auth
        res_login = client.post("/auth/login", data={"username": "auditor@example.com", "password": "Password123!"})
        token = res_login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Get latest website and scan
        websites = client.get("/websites/", headers=headers).json()
        site = next((w for w in websites if "example.com" in w.get("root_url", "")), None)
        if not site:
            print("No website found!")
            return None

        website_id = site["id"]
        scans_res = client.get(f"/scans/websites/{website_id}", headers=headers).json()
        scans = scans_res.get("items", []) if isinstance(scans_res, dict) else []
        
        if not scans:
            # Trigger a new scan right now
            trig_res = client.post(f"/scans/websites/{website_id}", headers=headers)
            scan_id = trig_res.json()["id"]
            import time
            for _ in range(30):
                time.sleep(1)
                st = client.get(f"/scans/{scan_id}", headers=headers).json().get("status")
                if st in ["completed", "failed"]:
                    break
        else:
            scan_id = scans[0]["id"]
        scan_details = client.get(f"/scans/{scan_id}", headers=headers).json()
        scores = client.get(f"/scans/{scan_id}/scores", headers=headers).json()
        issues = client.get(f"/issues?website_id={website_id}", headers=headers).json().get("items", [])
        geo = client.get(f"/scans/{scan_id}/geo-strategy", headers=headers).json()

        return {
            "website_id": website_id,
            "scan_id": scan_id,
            "pages_crawled": scan_details.get("pages_crawled"),
            "scores": {s["category"]: s["score"] for s in scores},
            "issues": issues,
            "geo_strategy": geo
        }

def run_independent_audit():
    with httpx.Client(timeout=15.0, follow_redirects=True) as client:
        res = client.get(TARGET_URL)
        headers = res.headers
        html = res.text.lower()

        audit = {
            "status_code": res.status_code,
            "has_hsts": "strict-transport-security" in headers,
            "has_csp": "content-security-policy" in headers,
            "has_x_frame_options": "x-frame-options" in headers,
            "has_x_content_type_options": "x-content-type-options" in headers,
            "has_canonical": '<link rel="canonical"' in html or "<link rel='canonical'" in html,
            "has_og_title": 'property="og:title"' in html or "property='og:title'" in html,
            "has_og_description": 'property="og:description"' in html or "property='og:description'" in html,
            "has_og_image": 'property="og:image"' in html or "property='og:image'" in html,
            "has_twitter_card": 'name="twitter:card"' in html or "name='twitter:card'" in html,
            "has_json_ld": 'type="application/ld+json"' in html or "type='application/ld+json'" in html,
            "has_favicon": 'rel="icon"' in html or 'rel="shortcut icon"' in html,
            "has_h1": "<h1" in html,
            "h1_count": html.count("<h1"),
            "has_meta_description": '<meta name="description"' in html or '<meta name=\'description\'' in html,
        }
        return audit

if __name__ == "__main__":
    wip = get_wip_report()
    indep = run_independent_audit()

    print("=== WIP PLATFORM REPORT ===")
    print(json.dumps(wip, indent=2))

    print("\n=== INDEPENDENT AUDITOR FINDINGS ===")
    print(json.dumps(indep, indent=2))
