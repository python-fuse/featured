import asyncio
import os
import time
from playwright.async_api import async_playwright
import csv


DELAY_BEFORE_NEXT = 10


def load_experts_from_csv_to_dict(file_path):
    experts = []
    with open(file_path, mode="r", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            experts.append(row)
    return experts


async def scrape_profile(url, page):
    # Featured links
    featured_links_tags = await page.query_selector_all("a.article-card.group")
    featured_links = [await tag.get_attribute("href") for tag in featured_links_tags]

    # LinkedIn URL
    linkedin_tag = await page.query_selector('[title="LinkedIn URL"]')
    linkedin_url = await linkedin_tag.get_attribute("href") if linkedin_tag else ""

    # website URL
    website_tag = await page.query_selector(".text-violet.break-all")
    website_url = await website_tag.get_attribute("href") if website_tag else ""

    # about paragraph
    about_tag = await page.query_selector(
        ".space-y-4.whitespace-pre-line.pr-8.text-pretty p"
    )
    about = await about_tag.text_content() if about_tag else ""
    about = about.strip() if about else ""

    # joined
    joined_tags = await page.query_selector_all("li.flex.items-baseline.gap-2")
    # the last li is joined date
    joined_tag = joined_tags[-1] if joined_tags else None
    if joined_tag:
        joined_text = await joined_tag.text_content()
        joined = joined_text.strip() if joined_text else ""
    else:
        joined = ""

    # education
    education_spans = await page.query_selector_all("li.flex.items-baseline.gap-2 span")
    education = []
    for span in education_spans:
        text = await span.text_content()
        if text:
            education.append(text.strip())

    # location is mostly missing,some have. same selector as education, so i'll have to check if it starts with "Lives in"
    location_tags = await page.query_selector_all("li.flex.items-baseline.gap-2 span")
    location = ""
    for tag in location_tags:
        text = await tag.text_content()
        if text and text.startswith("Lives in"):
            location = text
            break

    profile_data = {
        "website_url": website_url,
        "linkedin_url": linkedin_url,
        "about": about,
        "location": location,
        "education": education,
        "joined_date": joined,
        "featured_urls": featured_links,
    }

    return profile_data


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        experts_data = load_experts_from_csv_to_dict("to_scrape_profile.csv")[:1]

        for expert in experts_data:
            start_time = time.time()
            profile_url = expert.get("profile_url")
            if profile_url:
                await page.goto(profile_url, wait_until="networkidle", timeout=60000)
                profile_info = await scrape_profile(profile_url, page)
                print(f"Scraped:{profile_info}")
            else:
                print("No profile URL found for this expert.")

            # await asyncio.sleep(DELAY_BEFORE_NEXT)
            end_time = time.time()

            duration = end_time - start_time
            print(f"Scraping completed in {duration} seconds.")

        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
