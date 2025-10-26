import asyncio
import os
from playwright.async_api import async_playwright
import json

# Wait 10 secs before clicking more
DELAY_BEFORE_NEXT = 10

FOLLOWERS_RANGE = [
    # "5000+ connections",
    # "2501-5000 connections",
    # "1001-2500 connections",
    # 501-1000 connections",
    # "101-500 connections",
    "0-100 connections"
]


async def scrape_cards(page, followers):
    """Scrape all expert cards from the current page"""
    cards = await page.query_selector_all(
        ".flex.flex-col.sm\\:flex-row.gap-4.p-4.rounded-xl.border"
    )

    experts_data = []

    for card in cards:
        try:
            # Get all card data with single evaluate
            card_data = await card.evaluate(
                """
                (element) => {
                    try {
                        // Get name
                        const nameEl = element.querySelector('h3.font-medium.text-lg.capitalize');
                        const name = nameEl ? nameEl.textContent.trim() : 'N/A';
                        
                        // Get title/role
                        const titleEl = element.querySelector('p.text-gray-600');
                        const title = titleEl ? titleEl.textContent.trim() : 'N/A';
                        
                        // Get company
                        const companyEl = element.querySelector('p.text-sm.text-violet.mb-2');
                        const company = companyEl ? companyEl.textContent.trim() : 'N/A';
                        
                        // Get profile image
                        const imgEl = element.querySelector('img');
                        const imgSrc = imgEl ? imgEl.src : 'N/A';
                        
                        // Get skills/tags
                        const skillEls = element.querySelectorAll('.px-2.py-1.bg-white-smoke.text-violet.rounded-full.text-xs');
                        const skills = Array.from(skillEls).map(el => el.textContent.trim()).filter(text => text);
                        
                        // Get profile link
                        const profileLinkEl = element.querySelector('a[href*="/p/"]');
                        let profileLink = profileLinkEl ? profileLinkEl.href : 'N/A';
                        if (profileLink !== 'N/A' && !profileLink.startsWith('http')) {
                            profileLink = 'https://featured.com' + profileLink;
                        }
                        
                        return {
                            name,
                            title,
                            company,
                            imgSrc,
                            skills,
                            profileLink
                        };
                    } catch (error) {
                        return { error: error.message };
                    }
                }
            """
            )

            # if card_data.error:
            #     print(f"Error in card evaluation: {card_data.error}")
            #     continue

            # Process the data
            name = card_data["name"]
            expert_data = {
                "first_name": name.split(" ")[0] if name != "N/A" else "N/A",
                "last": (
                    name.split(" ")[1]
                    if name != "N/A" and len(name.split(" ")) > 1
                    else "N/A"
                ),
                "full_name": name,
                "title": card_data["title"],
                "company": card_data["company"],
                "image_url": card_data["imgSrc"],
                "skills": card_data["skills"],
                "profile_url": card_data["profileLink"],
                "followers_range": followers,
            }

            experts_data.append(expert_data)
            print(f"Scraped: {name} - {card_data['title']}")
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

        # all_data = {}

        for followers_range in FOLLOWERS_RANGE:
            experts = await scrape_by_followers(page, followers_range)
            # all_data[followers_range] = experts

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
        # with open("experts_data/all_experts_combined.json", "w", encoding="utf-8") as f:
        #   json.dump(all_data, f, indent=2, ensure_ascii=False)

        # total_experts = sum(len(experts) for experts in all_data.values())
        # print(f"\nScraping complete! Total experts across all ranges: {total_experts}")
        print("Data saved to experts_data/ directory")

        await browser.close()


asyncio.run(main())
