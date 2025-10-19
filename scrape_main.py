import asyncio
from playwright.async_api import async_playwright
import json

# Wait 10 secs before clicking more
DELAY_BEFORE_NEXT = 10


async def scrape_cards(page):
    """Scrape all expert cards from the current page"""
    cards = await page.query_selector_all(
        ".flex.flex-col.sm\\:flex-row.gap-4.p-4.rounded-xl.border"
    )

    experts_data = []

    for card in cards:
        try:
            # Get name
            name_element = await card.query_selector(
                "h3.font-medium.text-lg.capitalize"
            )
            name = await name_element.text_content() if name_element else "N/A"

            # Get title/role
            title_element = await card.query_selector("p.text-gray-600")
            title = await title_element.text_content() if title_element else "N/A"

            # Get company
            company_element = await card.query_selector("p.text-sm.text-violet.mb-2")
            company = await company_element.text_content() if company_element else "N/A"

            # Get profile image
            img_element = await card.query_selector("img")
            img_src = await img_element.get_attribute("src") if img_element else "N/A"

            # Get skills/tags
            skill_elements = await card.query_selector_all(
                ".px-2.py-1.bg-white-smoke.text-violet.rounded-full.text-xs"
            )
            skills = []
            for skill in skill_elements:
                skill_text = await skill.text_content()
                if skill_text:
                    skills.append(skill_text.strip())

            # Get profile link
            profile_link_element = await card.query_selector('a[href*="/p/"]')
            profile_link = (
                await profile_link_element.get_attribute("href")
                if profile_link_element
                else "N/A"
            )
            if profile_link != "N/A" and not profile_link.startswith("http"):
                profile_link = f"https://featured.com{profile_link}"

            expert_data = {
                "name": name.strip(),
                "title": title.strip(),
                "company": company.strip(),
                "image_url": img_src,
                "skills": skills,
                "profile_url": profile_link,
            }

            experts_data.append(expert_data)
            print(f"Scraped: {name.strip()} - {title.strip()}")

        except Exception as e:
            print(f"Error scraping card: {e}")
            continue

    return experts_data


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        await page.goto(
            "https://featured.com/experts/marketing", wait_until="networkidle"
        )

        all_experts = []
        page_count = 1

        while True:
            print(f"\n--- Scraping page {page_count} ---")

            # Scrape current page
            experts_on_page = await scrape_cards(page)
            all_experts.extend(experts_on_page)

            print(f"Found {len(experts_on_page)} experts on page {page_count}")
            print(f"Total experts so far: {len(all_experts)}")

            # Look for the "Load More Experts" button
            try:
                next_button = await page.wait_for_selector(
                    'button:has-text("Load More Experts")', timeout=5000
                )

                if next_button:
                    print("Clicking Load More Experts button...")
                    await next_button.click()

                    # Wait for new content to load
                    await asyncio.sleep(DELAY_BEFORE_NEXT)
                    await page.wait_for_load_state("networkidle")

                    page_count += 1
                else:
                    print("No more Load More button found. Finished scraping.")
                    break

            except Exception as e:
                print(f"No more pages or error: {e}")
                break

        # Save to JSON file
        with open("experts_data.json", "w", encoding="utf-8") as f:
            json.dump(all_experts, f, indent=2, ensure_ascii=False)

        print(f"\nScraping complete! Total experts: {len(all_experts)}")
        print("Data saved to experts_data.json")

        await browser.close()


asyncio.run(main())
