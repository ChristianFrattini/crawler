# Web Crawler

A Python web crawler that crawls websites and extracts information.

## Setup

1. Install required dependencies:
```bash
pip install -r requirements.txt
```

## Configuration

The website URL is stored in `website_config.txt`. Simply edit this file to change the target website.

## Usage

Run the crawler:
```bash
python crawler.py
```

The crawler will:
- Read the website URL from `website_config.txt`
- Crawl the website (up to 50 pages by default)
- Save results to `crawl_results.json`

## Features

- Respects robots.txt (manual implementation)
- Polite crawling with delays between requests
- Extracts page titles and text content
- Tracks all discovered links
- Saves results in JSON format
- Only crawls pages within the same domain

## Customization

You can modify the crawler behavior in `crawler.py`:
- `max_pages`: Maximum number of pages to crawl (default: 50)
- `delay`: Delay between requests in seconds (default: 1)


