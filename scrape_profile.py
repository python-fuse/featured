import asyncio
import os
import time
import signal
import json
import random
from playwright.async_api import async_playwright
import csv


OUTPUT_FILE = "scraped_profiles.json"
PROGRESS_FILE = "scrape_progress.txt"
NUM_WORKERS = 5
DELAY_MIN = 2  # Minimum delay between requests (seconds)
DELAY_MAX = 4  # Maximum delay between requests (seconds)

# Global variable to track scraped data
scraped_data = []
scraped_lock = asyncio.Lock()
current_index = 0
should_exit = False


def load_experts_from_csv_to_dict(file_path):
    experts = []
    with open(file_path, mode="r", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            experts.append(row)
    return experts


def save_progress(data, index):
    """Save scraped data and current index to files"""
    # Save scraped data
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    # Save progress index
    with open(PROGRESS_FILE, "w") as f:
        f.write(str(index))

    print(f"\n✅ Progress saved: {len(data)} profiles scraped, last index: {index}")


def load_progress():
    """Load previously saved progress"""
    data = []
    start_index = 0

    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            print(f"📂 Loaded {len(data)} previously scraped profiles")
        except Exception as e:
            print(f"⚠️  Could not load previous data: {e}")

    if os.path.exists(PROGRESS_FILE):
        try:
            with open(PROGRESS_FILE, "r") as f:
                start_index = int(f.read().strip())
            print(f"📍 Resuming from index: {start_index}")
        except Exception as e:
            print(f"⚠️  Could not load progress: {e}")

    return data, start_index


def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    global should_exit
    print("\n\n⚠️  Ctrl+C detected! Saving progress...")
    should_exit = True


async def scrape_profile(url, page):
    # Use single page.evaluate() to extract all data at once
    profile_data = await page.evaluate(
        """
        () => {
            try {
                // Featured links
                const featuredLinkTags = document.querySelectorAll('a.article-card.group');
                const featuredLinks = Array.from(featuredLinkTags).map(tag => tag.href || '');

                // LinkedIn URL
                const linkedinTag = document.querySelector('[title="LinkedIn URL"]');
                const linkedinUrl = linkedinTag ? linkedinTag.href : '';

                // Website URL
                const websiteTag = document.querySelector('.text-violet.break-all');
                const websiteUrl = websiteTag ? websiteTag.href : '';

                // About paragraph
                const aboutTag = document.querySelector('.space-y-4.whitespace-pre-line.pr-8.text-pretty p');
                const about = aboutTag ? aboutTag.textContent.trim() : '';

                // Joined date - get all li tags and take the last one
                const joinedTags = document.querySelectorAll('li.flex.items-baseline.gap-2');
                const joinedTag = joinedTags.length > 0 ? joinedTags[joinedTags.length - 1] : null;
                const joined = joinedTag ? joinedTag.textContent.trim() : '';

                // Education and location - from span elements
                const infoSpans = document.querySelectorAll('li.flex.items-baseline.gap-2 span');
                const education = [];
                let location = '';
                
                Array.from(infoSpans).forEach(span => {
                    const text = span.textContent.trim();
                    if (text) {
                        if (text.startsWith('Lives in')) {
                            location = text;
                        } else {
                            education.push(text);
                        }
                    }
                });

                return {
                    website_url: websiteUrl,
                    linkedin_url: linkedinUrl,
                    about: about,
                    location: location,
                    education: education,
                    joined_date: joined,
                    featured_urls: featuredLinks,
                };
            } catch (error) {
                return {
                    error: error.message,
                    website_url: '',
                    linkedin_url: '',
                    about: '',
                    location: '',
                    education: [],
                    joined_date: '',
                    featured_urls: [],
                };
            }
        }
    """
    )

    return profile_data


async def worker(worker_id, queue, browser, total_experts):
    """Worker function to process experts from queue"""
    global scraped_data, should_exit

    page = await browser.new_page()
    processed = 0

    while not should_exit:
        try:
            # Get next expert from queue
            index, expert = await asyncio.wait_for(queue.get(), timeout=1.0)

            start_time = time.time()
            profile_url = expert.get("profile_url")

            if profile_url:
                try:
                    await page.goto(
                        profile_url, wait_until="networkidle", timeout=60000
                    )
                    profile_info = await scrape_profile(profile_url, page)

                    # Merge expert data with profile info
                    complete_data = {**expert, **profile_info, "scraped_index": index}

                    # Thread-safe append
                    async with scraped_lock:
                        scraped_data.append(complete_data)

                    end_time = time.time()
                    duration = end_time - start_time
                    processed += 1

                    print(
                        f"[Worker-{worker_id}] [{len(scraped_data)}/{total_experts}] ✅ {expert.get('full_name', 'Unknown')} - {duration:.2f}s"
                    )

                    # Random delay to avoid rate limiting (looks more human)
                    delay = random.uniform(DELAY_MIN, DELAY_MAX)
                    print(f"[Worker-{worker_id}] 😴 Waiting {delay:.1f}s...")
                    await asyncio.sleep(delay)

                except Exception as e:
                    print(f"[Worker-{worker_id}] ❌ Error scraping {profile_url}: {e}")
                    error_data = {**expert, "error": str(e), "scraped_index": index}
                    async with scraped_lock:
                        scraped_data.append(error_data)
            else:
                print(
                    f"[Worker-{worker_id}] ⚠️  No profile URL for {expert.get('full_name', 'Unknown')}"
                )

            queue.task_done()

        except asyncio.TimeoutError:
            # No more items in queue, check if we should exit
            if queue.empty():
                break
        except Exception as e:
            print(f"[Worker-{worker_id}] Error: {e}")
            break

    await page.close()
    print(f"[Worker-{worker_id}] 🏁 Finished. Processed {processed} profiles")


async def save_progress_worker(queue, total_experts):
    """Background worker to save progress periodically"""
    global scraped_data, should_exit

    while not should_exit:
        await asyncio.sleep(30)  # Save every 30 seconds

        if scraped_data:
            async with scraped_lock:
                save_progress(scraped_data, len(scraped_data))

                if len(scraped_data) > 0:
                    # Updated average time including delay
                    avg_time = 6.0 + (
                        (DELAY_MIN + DELAY_MAX) / 2
                    )  # scrape time + avg delay
                    remaining = total_experts - len(scraped_data)
                    estimated_minutes = (remaining * avg_time) / (NUM_WORKERS * 60)
                    print(
                        f"\n⏱️  Progress: {len(scraped_data)}/{total_experts} | Est. time remaining: {estimated_minutes:.1f} minutes\n"
                    )


async def main():
    global scraped_data, scraped_lock, current_index, should_exit

    # Set up signal handler for Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)

    # Load previous progress if any
    scraped_data, start_index = load_progress()

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        # Load all experts
        all_experts = load_experts_from_csv_to_dict("to_scrape_profile.csv")
        total_experts = len(all_experts)

        # Filter out already scraped ones
        already_scraped_urls = {
            item.get("profile_url") for item in scraped_data if "profile_url" in item
        }
        experts_to_scrape = [
            (i, expert)
            for i, expert in enumerate(all_experts)
            if expert.get("profile_url") not in already_scraped_urls
        ]

        print(f"\n🚀 Starting scrape with {NUM_WORKERS} workers")
        print(f"📊 Total experts: {total_experts}")
        print(f"✅ Already scraped: {len(scraped_data)}")
        print(f"⏳ Remaining: {len(experts_to_scrape)}")
        print(f"⏱️  Delay per request: {DELAY_MIN}-{DELAY_MAX}s (random)")
        avg_time_with_delay = 6.0 + ((DELAY_MIN + DELAY_MAX) / 2)
        print(
            f"⏱️  Estimated time: {(len(experts_to_scrape) * avg_time_with_delay) / (NUM_WORKERS * 60):.1f} minutes (~{(len(experts_to_scrape) * avg_time_with_delay) / (NUM_WORKERS * 3600):.1f} hours)\n"
        )

        # Create queue and add all experts
        queue = asyncio.Queue()
        for index, expert in experts_to_scrape:
            await queue.put((index, expert))

        # Start workers
        workers = [
            asyncio.create_task(worker(i, queue, browser, total_experts))
            for i in range(NUM_WORKERS)
        ]

        # Start progress saver
        progress_saver = asyncio.create_task(save_progress_worker(queue, total_experts))

        # Wait for all tasks to complete
        await queue.join()
        should_exit = True

        # Wait for workers to finish
        await asyncio.gather(*workers, return_exceptions=True)

        # Cancel progress saver
        progress_saver.cancel()
        try:
            await progress_saver
        except asyncio.CancelledError:
            pass

        # Final save
        save_progress(scraped_data, len(scraped_data))

        print(f"\n🎉 Scraping complete! Total profiles scraped: {len(scraped_data)}")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
