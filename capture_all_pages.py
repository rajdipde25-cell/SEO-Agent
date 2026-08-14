import asyncio
import os
import sys
from playwright.async_api import async_playwright

PAGES = [
    ("/", "dashboard.png"),
    ("/audits", "audits.png"),
    ("/issues", "issues.png"),
    ("/reports", "reports.png"),
    ("/link-graph", "link_graph.png"),
    ("/analytics", "analytics.png"),
    ("/competitors", "competitors.png"),
    ("/ai-studio", "ai_studio.png"),
    ("/notifications", "notifications.png"),
    ("/settings", "settings.png"),
    ("/login", "login.png"),
]

async def main():
    os.makedirs("frontend/qa_shots", exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        
        # Inject access_token into localStorage BEFORE any page loads
        await context.add_init_script("""
            window.localStorage.setItem('access_token', 'demo_token');
            window.localStorage.setItem('user', JSON.stringify({ full_name: 'Rajdip De Sarkar', email: 'rajdip@wiip.com' }));
        """)
        
        page = await context.new_page()

        base_url = "http://localhost:4173"

        for path, filename in PAGES:
            target_url = f"{base_url}{path}"
            print(f"Navigating to {target_url}...")
            await page.goto(target_url, wait_until="networkidle")
            await page.wait_for_timeout(1000)
            print(f"Current page URL after goto: {page.url}")
            out_path = os.path.join("frontend", "qa_shots", filename)
            await page.screenshot(path=out_path, full_page=True)
            print(f"Saved screenshot to {out_path}")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
