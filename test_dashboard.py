import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        print("Navigating to login...")
        await page.goto('http://localhost:5174/login', wait_until='networkidle')
        
        print("Logging in...")
        await page.locator('input[type="email"]').fill('test422@example.com')
        await page.locator('input[type="password"]').fill('password123')
        await page.locator('button[type="submit"]').click()
        
        await page.wait_for_timeout(2000)
        print("At dashboard, checking for Add Website button...")
        
        # Click Add Website
        btn = page.locator('button:has-text("Add Website")').first
        if await btn.is_visible():
            await btn.click()
            print("Clicked Add Website")
        
            await page.wait_for_timeout(1000)
            
            # Fill form
            await page.locator('input[name="name"]').fill('My Playwright Site')
            await page.locator('input[name="url"]').fill('https://playwright.dev')
            await page.locator('button:has-text("Add Website")').last.click()
            
            await page.wait_for_timeout(2000)
            await page.screenshot(path='dashboard_after_add.png')
            print("Screenshot saved to dashboard_after_add.png")
            
            # Try to start a scan
            scan_btn = page.locator('button:has-text("New Scan")')
            if await scan_btn.is_visible():
                await scan_btn.click()
                await page.wait_for_timeout(500)
                await page.locator('button:has-text("Start Scan")').click()
                await page.wait_for_timeout(2000)
                await page.screenshot(path='dashboard_after_scan.png')
                print("Started scan")
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
