
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import time

BASE_URL = "https://www.sanjivanicoe.org.in"

PAGES = {
    "Home": BASE_URL + "/",
    "About": BASE_URL + "/about",
    "IT Department": BASE_URL + "/department/it",
    "Director": BASE_URL + "/director-desk",
    "Contact": BASE_URL + "/contact"
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Educational Web Scraping Project)"
}


def inspect_page(page_name, url):

    print("\n" + "=" * 60)
    print("PAGE:", page_name)
    print("URL:", url)
    print("=" * 60)

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=20
        )

        print("Status Code:", response.status_code)

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        # Extract page title
        title = soup.title

        if title:
            print("\nPage Title:", title.get_text(strip=True))

        # Extract headings
        print("\n--- HEADINGS ---")

        for heading in soup.find_all(
            ["h1", "h2", "h3"]
        ):
            text = heading.get_text(" ", strip=True)

            if text:
                print(text)

        # Extract paragraphs
        print("\n--- PARAGRAPHS ---")

        paragraphs = soup.find_all("p")

        for p in paragraphs[:10]:
            text = p.get_text(" ", strip=True)

            if text:
                print(text[:300])

        # Extract links
        print("\n--- IMPORTANT LINKS ---")

        for link in soup.find_all("a", href=True):

            link_text = link.get_text(" ", strip=True)
            link_url = urljoin(url, link["href"])

            if link_text:
                print(link_text, "->", link_url)

        # Save downloaded HTML
        filename = page_name.lower().replace(" ", "_")

        with open(
            filename + ".html",
            "w",
            encoding="utf-8"
        ) as file:
            file.write(response.text)

        print("\nHTML saved:", filename + ".html")

    except requests.exceptions.RequestException as e:

        print("Request Error:", e)


# Inspect all pages
for name, url in PAGES.items():

    inspect_page(name, url)

    time.sleep(2)

print("\nWebsite inspection completed.")
