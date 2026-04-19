import asyncio
from playwright.async_api import async_playwright

async def run(playwright):
    browser = await playwright.chromium.launch(args=["--ignore-certificate-errors"])
    context = await browser.new_context(ignore_https_errors=True, bypass_csp=True)
    page = await context.new_page()

    urls = [
        "https://censusnepal.cbs.gov.np",
        "https://censusnepal.cbs.gov.np/results",
        "https://nationaldata.gov.np/",
        "https://microdata.nsonepal.gov.np/index.php/catalog/central-census/about"
    ]

    for url in urls:
        print(f"Loading {url}...")
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=15000)
            await asyncio.sleep(2)
            safe_name = url.replace("https://", "").replace("/", "_").replace(".", "_") + ".png"
            await page.screenshot(path=safe_name, full_page=True)
            print(f"Saved {safe_name}")
        except Exception as e:
            print(f"Failed to load {url}: {e}")

    await browser.close()

async def main():
    async with async_playwright() as playwright:
        await run(playwright)

if __name__ == "__main__":
    asyncio.run(main())
