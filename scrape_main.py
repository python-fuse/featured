import asyncio
import os
from playwright.async_api import async_playwright
import json

# Wait 10 secs before clicking more
DELAY_BEFORE_NEXT = 10

FOLLOWERS_RANGE = [
    "5000+ connections",
    "2501-5000 connections",
    "1001-2500 connections",
    "501-1000 connections",
    "101-500 connections",
]


async def scrape_cards(page, followers):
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
                "first_name": name.split(" ")[0] if name != "N/A" else "N/A",
                "last": (
                    name.split(" ")[1]
                    if name != "N/A" and len(name.split(" ")) > 1
                    else "N/A"
                ),
                "full_name": name.strip(),
                "title": title.strip(),
                "company": company.strip(),
                "image_url": img_src,
                "skills": skills,
                "profile_url": profile_link,
                "followers_range": followers,
            }

            experts_data.append(expert_data)
            print(f"Scraped: {name.strip()} - {title.strip()}")

        except Exception as e:
            print(f"Error scraping card: {e}")
            continue

    return experts_data


async def scrape_by_followers(page, followers_range):
    """Scrape experts for a specific followers range"""
    print(f"\n=== Starting scrape for: {followers_range} ===")

    # Click on the button with the range
    try:
        # look for the button
        button_selector = (
            f"span:has-text('{followers_range}') >> xpath=preceding-sibling::button"
        )

        button = await page.wait_for_selector(button_selector, timeout=5000)

        if button:
            print(f"Selecting filter for: {followers_range}")
            await button.click()
            await asyncio.sleep(2)

            await page.wait_for_load_state("networkidle")
        else:
            print(f"Filter not found for: {followers_range}")

    except Exception as e:
        print(f"Error clicking button for {followers_range}: {e}")
        return []

    all_experts = []
    page_count = 1

    while True:
        print(f"\n--- Scraping page {page_count} for {followers_range} ---")

        # Scrape current page
        experts_on_page = await scrape_cards(page, followers_range)
        all_experts.append(experts_on_page)

        print(f"Found {len(experts_on_page)} experts on page {page_count}")
        print(f"Total experts for {followers_range}: {len(all_experts)}")

        # look for loadmore
        try:
            next_button = await page.wait_for_selector(
                "body > div:nth-child(3) > div > main > div.relative > div > div > section:nth-child(2) > div > div > div:nth-child(2) > div > div.flex.justify-center.pt-4 > div > button"
            )

            if next_button:
                print("Clicking Load More Experts button...")
                await next_button.click()

                # Wait for new content to load
                await asyncio.sleep(DELAY_BEFORE_NEXT)
                await page.wait_for_load_state("networkidle")

                page_count += 1
            else:
                print("No more Load More button found.")
                break

        except Exception as e:
            print(f"No more pages or error: {e}")
            break
    return all_experts


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--start-maximized"])
        page = await browser.new_page()

        await page.goto(
            "https://featured.com/experts/marketing",
            wait_until="networkidle",
            timeout=60000,
        )

        # Create data directory if it doesn't exist
        os.makedirs("experts_data", exist_ok=True)

        all_data = {}

        for followers_range in FOLLOWERS_RANGE[:1]:
            experts = await scrape_by_followers(page, followers_range)
            all_data[followers_range] = experts

            # save individual file for this range
            filename = (
                followers_range.replace("+", "plus")
                .replace("-", "_to_")
                .replace(" ", "_")
                .lower()
            )
            with open(f"experts_data/{filename}.json", "w", encoding="utf-8") as f:
                json.dump(experts, f, indent=2, ensure_ascii=False)

        # Save combined file
        with open("experts_data/all_experts_combined.json", "w", encoding="utf-8") as f:
            json.dump(all_data, f, indent=2, ensure_ascii=False)

        total_experts = sum(len(experts) for experts in all_data.values())
        print(f"\nScraping complete! Total experts across all ranges: {total_experts}")
        print("Data saved to experts_data/ directory")

        await browser.close()


asyncio.run(main())
