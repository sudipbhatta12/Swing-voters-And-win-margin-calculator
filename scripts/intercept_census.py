import asyncio
from playwright.async_api import async_playwright
import json
import os

OUTPUT_DIR = "intercepted_jsons"
os.makedirs(OUTPUT_DIR, exist_ok=True)

async def run(playwright):
    browser = await playwright.chromium.launch(headless=True)
    context = await browser.new_context(ignore_https_errors=True)
    page = await context.new_page()

    print("Listening for JSON responses...")

    async def handle_response(response):
        if "application/json" in response.headers.get("content-type", ""):
            if response.request.resource_type in ["fetch", "xhr"]:
                url = response.url
                try:
                    data = await response.json()
                    filename = "".join([c if c.isalnum() else "_" for c in url])[-200:] + ".json"
                    filepath = os.path.join(OUTPUT_DIR, filename)
                    with open(filepath, "w", encoding="utf-8") as f:
                        json.dump({
                            "url": url,
                            "data": data
                        }, f, ensure_ascii=False, indent=2)
                    print(f"Intercepted: {url[:100]} -> {filename[:50]}...")
                except Exception as e:
                    pass

    page.on("response", handle_response)

    print("Navigating to https://censusnepal.cbs.gov.np/results ...")
    try:
        await page.goto("https://censusnepal.cbs.gov.np/results", wait_until="networkidle", timeout=30000)
    except Exception as e:
        print(f"Error navigating: {e}")
    
    # Let's see if there are dropdowns / filters for province/district/local level
    # Find all select elements
    selectors = await page.query_selector_all("select")
    print(f"Found {len(selectors)} select dropdowns.")
    
    # Wait a bit for background requests
    await asyncio.sleep(5)
    
    # Let's try to click some tabs or buttons that might trigger data loads
    tabs = await page.query_selector_all("button, [role='tab'], a.nav-link")
    print(f"Found {len(tabs)} clickable elements. Clicking a few...")
    for i, tab in enumerate(tabs[:10]):
        try:
            await tab.click(timeout=1000)
            await asyncio.sleep(2)
        except:
            pass
            
    await browser.close()
    print("Done!")

async def main():
    async with async_playwright() as playwright:
        await run(playwright)

if __name__ == "__main__":
    asyncio.run(main())
