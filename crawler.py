import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
from collections import deque
import json
import re


class WebCrawler:
    def __init__(self, base_url):
        self.base_url = base_url
        self.visited_urls = set()
        self.to_visit = deque([base_url])
        self.domain = urlparse(base_url).netloc

        self.crawled_data = []
        self.career_pages = set()
        self.job_postings = set()

        # Job-posting detection patterns
        self.job_url_patterns = [
            r"/job[s]?/[a-z0-9\-]+",
            r"/career[s]?/[a-z0-9\-]+",
            r"/position[s]?/[a-z0-9\-]+",
            r"/opening[s]?/[a-z0-9\-]+",
            r"/opportunit[y|ies]/[a-z0-9\-]+",
            r"jobid=\d+",
            r"vacancy/\d+",
            r"posting/\d+",
        ]

        # Keywords to detect career-related pages
        self.career_keywords = [
            'career', 'careers', 'job', 'jobs', 'hiring', 'recruitment',
            'recruit', 'position', 'positions', 'vacancy', 'vacancies',
            'employment', 'apply', 'application', 'opportunities',
            'opportunity', 'openings', 'opening', 'join-us', 'join',
            'work-with-us', 'work'
        ]

    # ----------------------------------------------------
    # URL VALIDATION / NORMALIZATION
    # ----------------------------------------------------
    def is_valid_url(self, url):
        """Check if URL is valid and belongs to the same domain."""
        parsed = urlparse(url)
        return parsed.netloc == self.domain or parsed.netloc == ''

    def normalize_url(self, url):
        """Normalize URL to avoid duplicates."""
        parsed = urlparse(url)
        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        if parsed.query:
            normalized += f"?{parsed.query}"
        return normalized.rstrip('/')

    # ----------------------------------------------------
    # URL CATEGORY DETECTORS
    # ----------------------------------------------------
    def is_career_page(self, url):
        """Detect URLs that point to a general careers page."""
        return any(k in url.lower() for k in self.career_keywords)

    def is_job_posting(self, url):
        """Detect URLs that appear to be actual job postings."""
        url_lower = url.lower()
        if not any(k in url_lower for k in self.career_keywords):
            return False

        return any(re.search(pattern, url_lower) for pattern in self.job_url_patterns)

    def is_entry_or_internship_url(self, url):
        """Return True if URL looks related to entry-level, graduate roles, or internships.

        Checks a set of keywords and simple regexes against the URL path/query.
        """
        u = url.lower()

        # Core positive indicators we care about – must be present for the link
        # to be treated as an entry / internship type role.
        core_positive_keywords = [
            # Entry-level
            'entry-level', 'entry_level', 'entrylevel', 'entry-level-analyst',
            # Graduate
            'graduate', 'graduate-program', 'graduate_program', 'grad-scheme', 'grad_programme',
            # Internships / placements
            'intern', 'internship', 'summer-intern', 'summer_intern', 'summer-internship',
            'industrial-placement', 'placement-year', 'placement_year', 'placement',
            # Other early-career roles
            'trainee', 'junior',
        ]

        if not any(k in u for k in core_positive_keywords):
            return False

        # Additional safety: if this is a generic "register your interest" or
        # pooled assistant/manager URL without any clear student / early-career
        # signal, do NOT treat it as an entry-level posting.
        negative_fragments = [
            'register-your-interest-assistant-banking-manager',
            'assistant-banking-manager',
            'corporate-banking-manager',
            'private-banking-manager',
        ]

        if 'register-your-interest' in u and not any(
            kw in u for kw in ['intern', 'internship', 'graduate', 'grad', 'trainee', 'junior', 'placement']
        ):
            return False

        if any(n in u for n in negative_fragments) and not any(
            kw in u for kw in ['intern', 'internship', 'graduate', 'grad', 'trainee', 'junior', 'placement']
        ):
            return False

        # Still allow patterns like "entry level" written with separators.
        if re.search(r'entry[\s_\-]?level', u):
            return True

        return True

    # ----------------------------------------------------
    # HTML Parsing / Link Extraction
    # ----------------------------------------------------
    def get_links(self, html_content, current_url):
        """Extract all links from HTML content."""
        soup = BeautifulSoup(html_content, 'html.parser')
        links = set()

        for tag in soup.find_all('a', href=True):
            href = tag['href']
            absolute_url = urljoin(current_url, href)
            normalized = self.normalize_url(absolute_url)

            if self.is_valid_url(normalized):
                links.add(normalized)

        return links

    # ----------------------------------------------------
    # PAGE CRAWLING
    # ----------------------------------------------------
    def crawl_page(self, url):
        """Crawl a single page."""
        try:
            headers = {'User-Agent': 'Mozilla/5.0'}
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()

            # Only process HTML
            if 'text/html' not in response.headers.get('Content-Type', ''):
                print(f"⚠ Skipped (not HTML): {url}")
                return set()

            content = response.text
            links = self.get_links(content, url)

            # Extract text-based preview + title
            soup = BeautifulSoup(content, 'html.parser')
            title_tag = soup.find('title')
            title_text = title_tag.get_text().strip() if title_tag else "No title"

            for script in soup(["script", "style"]):
                script.decompose()

            text_content = ' '.join(
                chunk.strip()
                for line in soup.get_text().splitlines()
                for chunk in line.split("  ")
                if chunk.strip()
            )

            self.crawled_data.append({
                'url': url,
                'title': title_text,
                'text_preview': text_content[:500] + '...' if len(text_content) > 500 else text_content,
                'links_found': len(links)
            })

            print(f"✓ Crawled: {url}")

            # Detect career or job URLs
            if self.is_career_page(url):
                self.career_pages.add(url)

            # Detect job postings on this page, but only keep entry/internship related ones
            for link in links:
                if self.is_job_posting(link):
                    if self.is_entry_or_internship_url(link):
                        self.job_postings.add(link)
                        print(f"→ Found job posting (kept): {link}")
                    else:
                        print(f"→ Found job posting (skipped - not entry/intern): {link}")

            return links

        except requests.exceptions.RequestException as e:
            print(f"✗ Error crawling {url}: {str(e)}")
            return set()
        except Exception as e:
            print(f"✗ Unexpected error on {url}: {str(e)}")
            return set()

    # ----------------------------------------------------
    # MAIN CRAWLER LOOP
    # ----------------------------------------------------
    def crawl(self, max_pages=200, delay=0.1):
        print(f"Starting crawl: {self.base_url}\n")

        while self.to_visit and len(self.visited_urls) < max_pages:
            current_url = self.to_visit.popleft()

            if current_url in self.visited_urls:
                continue

            self.visited_urls.add(current_url)
            new_links = self.crawl_page(current_url)

            for link in new_links:
                if link not in self.visited_urls:
                    self.to_visit.append(link)

            time.sleep(delay)

        print("\n✓ Crawling complete!")
        print(f"Visited pages: {len(self.visited_urls)}")
        print(f"Career pages found: {len(self.career_pages)}")
        print(f"Job postings found: {len(self.job_postings)}\n")

    # ----------------------------------------------------
    # SAVE RESULTS
    # ----------------------------------------------------
    def save_results(self, filename='result.json'):
        # Keep only job postings that are entry-level / graduate / internship related
        filtered_job_postings = sorted(
            jp for jp in self.job_postings if self.is_entry_or_internship_url(jp)
        )

        result = {
            "career_pages": sorted(self.career_pages),
            "job_postings": filtered_job_postings,
            "visited_count": len(self.visited_urls)
        }

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        print(f"✓ Results saved to {filename}")


# ----------------------------------------------------
# MAIN
# ----------------------------------------------------
def main():
    try:
        with open('website_config.txt', 'r', encoding='utf-8') as f:
            website_url = f.read().strip()
    except Exception as e:
        print(f"Error reading website_config.txt: {e}")
        return

    if not website_url:
        print("Error: No URL found in website_config.txt")
        return

    crawler = WebCrawler(website_url)
    crawler.crawl(max_pages=100, delay=0.1)
    crawler.save_results()


if __name__ == "__main__":
    main()

