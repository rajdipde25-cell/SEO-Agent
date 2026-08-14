import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        print("Navigating to http://localhost:5174/login")
        await page.goto('http://localhost:5174/login', wait_until='networkidle')
        await page.screenshot(path='login_test.png')
        
        # Test if login fields are visible and fillable
        print("Waiting for email input...")
        email_input = page.locator('input[type="email"]')
        await email_input.wait_for(state='visible')
        await email_input.fill('test@example.com')
        
        password_input = page.locator('input[type="password"]')
        await password_input.fill('password123')
        
        print("Login fields are fillable. Taking screenshot...")
        await page.screenshot(path='login_filled.png')
        
        print("Clicking submit...")
        submit_btn = page.locator('button[type="submit"]')
        await submit_btn.click()
        
        # We expect a failure because the DB is wiped, but the UI should show an error
        await page.wait_for_timeout(2000)
        await page.screenshot(path='login_error.png')
        print("Playwright test completed successfully.")
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
