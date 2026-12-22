import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import json
import re
import time

# ==========================================
# WEBSITE CONFIGURATION
# ==========================================

BASE_URL = "https://www.sanjivanicoe.org.in"

COLLEGE_URL = BASE_URL + "/"
DEPARTMENT_URL = BASE_URL + "/departments"
DIRECTOR_URL = BASE_URL + "/director-desk"
IT_URL = BASE_URL + "/department/it"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
}

session = requests.Session()
session.headers.update(HEADERS)


# ==========================================
# COMMON FUNCTIONS
# ==========================================

def get_page(url):
    try:
        print(f"\nOpening: {url}")

        response = session.get(url, timeout=25)
        response.raise_for_status()

        print("Page loaded successfully.")

        return BeautifulSoup(response.text, "html.parser")

    except requests.RequestException as error:
        print(f"Error loading page: {error}")
        return None


def clean_text(text):
    if not text:
        return ""

    return re.sub(r"\s+", " ", text).strip()


def get_page_text(soup):
    if not soup:
        return ""

    for element in soup(["script", "style", "noscript", "svg"]):
        element.decompose()

    return clean_text(soup.get_text(" ", strip=True))


def extract_links(soup, page_url):
    links = []

    if not soup:
        return links

    for link in soup.find_all("a", href=True):

        name = clean_text(link.get_text(" ", strip=True))
        url = urljoin(page_url, link["href"])

        if name and url.startswith(("http://", "https://")):
            links.append({
                "name": name,
                "url": url
            })

    return links


def extract_tables(soup):
    tables_data = []

    if not soup:
        return tables_data

    for table in soup.find_all("table"):

        rows = []

        for row in table.find_all("tr"):

            cells = [
                clean_text(cell.get_text(" ", strip=True))
                for cell in row.find_all(["th", "td"])
            ]

            if cells:
                rows.append(cells)

        if rows:
            tables_data.append(rows)

    return tables_data


def extract_images(soup, page_url):
    images = []

    if not soup:
        return images

    for img in soup.find_all("img"):

        image_url = img.get("src") or img.get("data-src")

        if image_url:
            images.append({
                "image_url": urljoin(page_url, image_url),
                "alt": img.get("alt", "")
            })

    return images


def extract_page_information(url):
    soup = get_page(url)

    if not soup:
        return {
            "source_url": url,
            "status": "Failed to load"
        }

    headings = []

    for heading in soup.find_all(["h1", "h2", "h3", "h4", "h5"]):

        heading_text = clean_text(heading.get_text(" ", strip=True))

        if heading_text:
            headings.append(heading_text)

    paragraphs = []

    for paragraph in soup.find_all("p"):

        paragraph_text = clean_text(paragraph.get_text(" ", strip=True))

        if paragraph_text:
            paragraphs.append(paragraph_text)

    return {
        "source_url": url,
        "status": "Success",
        "page_title": (
            clean_text(soup.title.get_text())
            if soup.title else ""
        ),
        "headings": headings,
        "paragraphs": paragraphs,
        "links": extract_links(soup, url),
        "images": extract_images(soup, url),
        "tables": extract_tables(soup)
    }


# ==========================================
# 1. COLLEGE INFORMATION
# ==========================================

def extract_college_information():

    print("\n===================================")
    print("1. EXTRACTING COLLEGE INFORMATION")
    print("===================================")

    college_data = extract_page_information(COLLEGE_URL)

    return college_data


# ==========================================
# 2. ALL DEPARTMENTS
# ==========================================

def extract_all_departments():

    print("\n===================================")
    print("2. EXTRACTING ALL DEPARTMENTS")
    print("===================================")

    soup = get_page(DEPARTMENT_URL)

    departments = []

    if not soup:
        return {
            "source_url": DEPARTMENT_URL,
            "total_departments": 0,
            "departments": [],
            "status": "Failed to load department page"
        }

    # Department listing page headings
    for heading in soup.find_all(["h2", "h3"]):

        name = clean_text(heading.get_text(" ", strip=True))

        if not name:
            continue

        # Ignore headings that are not department names
        ignored_names = [
            "jump to department",
            "our departments",
            "key achievements",
            "top recruiters"
        ]

        if name.lower() in ignored_names:
            continue

        # Find a link associated with this department
        department_url = ""

        parent = heading.parent

        for _ in range(4):

            if parent is None:
                break

            link = parent.find("a", href=True)

            if link:
                department_url = urljoin(
                    DEPARTMENT_URL,
                    link["href"]
                )
                break

            parent = parent.parent

        # Try matching a department link using its name
        if not department_url:

            for link in soup.find_all("a", href=True):

                link_text = clean_text(
                    link.get_text(" ", strip=True)
                )

                if (
                    link_text.lower() == name.lower()
                    or name.lower() in link_text.lower()
                ):
                    department_url = urljoin(
                        DEPARTMENT_URL,
                        link["href"]
                    )
                    break

        # Avoid duplicate department names
        if not any(
            item["department_name"].lower() == name.lower()
            for item in departments
        ):

            departments.append({
                "department_name": name,
                "department_url": department_url
            })

    # If headings were not detected, inspect links
    if not departments:

        for link in soup.find_all("a", href=True):

            name = clean_text(link.get_text(" ", strip=True))
            url = urljoin(DEPARTMENT_URL, link["href"])

            if (
                name
                and "/department/" in url.lower()
                and not any(
                    item["department_url"].rstrip("/") == url.rstrip("/")
                    for item in departments
                )
            ):

                departments.append({
                    "department_name": name,
                    "department_url": url
                })

    result = {
        "source_url": DEPARTMENT_URL,
        "total_departments": len(departments),
        "departments": departments,
        "status": "Success"
    }

    print("\nTotal departments detected:", len(departments))

    for department in departments:
        print(
            department["department_name"],
            "->",
            department["department_url"]
        )

    return result


# ==========================================
# 3. DIRECTOR INFORMATION
# ==========================================

def extract_director_information():

    print("\n===================================")
    print("3. EXTRACTING DIRECTOR INFORMATION")
    print("===================================")

    soup = get_page(DIRECTOR_URL)

    if not soup:
        return {
            "source_url": DIRECTOR_URL,
            "status": "Failed to load"
        }

    full_text = get_page_text(soup)

    director_name = ""
    designation = ""
    email = ""

    # Extract director name
    for heading in soup.find_all(["h1", "h2", "h3", "h4"]):

        heading_text = clean_text(
            heading.get_text(" ", strip=True)
        )

        if "kapgate" in heading_text.lower():
            director_name = heading_text
            break

    # Extract designation
    if "Director" in full_text:
        designation = "Director"

    # Extract email
    email_match = re.search(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        full_text
    )

    if email_match:
        email = email_match.group(0)

    # Extract director message
    message = ""

    start_text = "Dear Students, Parents, Faculty & Well-Wishers"
    end_text = "With best wishes"

    start_index = full_text.find(start_text)
    end_index = full_text.find(end_text)

    if start_index != -1 and end_index != -1:
        message = full_text[start_index:end_index].strip()

    # Director image
    director_images = []

    for img in soup.find_all("img"):

        alt_text = img.get("alt", "")
        image_url = img.get("src") or img.get("data-src")

        if image_url and "kapgate" in alt_text.lower():
            director_images.append({
                "image_url": urljoin(DIRECTOR_URL, image_url),
                "alt": alt_text
            })

    director_data = {
        "source_url": DIRECTOR_URL,
        "director_name": director_name,
        "designation": designation,
        "email": email,
        "message": message,
        "images": director_images,
        "complete_page_information": extract_page_information(
            DIRECTOR_URL
        )
    }

    print("Director:", director_name)
    print("Designation:", designation)
    print("Email:", email)

    return director_data


# ==========================================
# 4. IT DEPARTMENT INFORMATION
# ==========================================

def extract_it_department_information():

    print("\n===================================")
    print("4. EXTRACTING IT DEPARTMENT")
    print("===================================")

    soup = get_page(IT_URL)

    if not soup:
        return {
            "source_url": IT_URL,
            "status": "Failed to load"
        }

    full_page_information = extract_page_information(IT_URL)

    # --------------------------------------
    # Extract IT department sections
    # --------------------------------------

    section_keywords = [
        "profile",
        "hod",
        "faculty",
        "laborator",
        "achievement",
        "research",
        "r&d",
        "curriculum",
        "placement",
        "csi",
        "itera",
        "innovation",
        "newsletter",
        "teaching"
    ]

    sections = {}

    # Collect headings and their nearby content
    for heading in soup.find_all(
        ["h1", "h2", "h3", "h4", "h5", "h6"]
    ):

        heading_name = clean_text(
            heading.get_text(" ", strip=True)
        )

        if not heading_name:
            continue

        heading_lower = heading_name.lower()

        if any(
            keyword in heading_lower
            for keyword in section_keywords
        ):

            parent = heading.parent

            section_text = ""

            if parent:
                section_text = clean_text(
                    parent.get_text(" ", strip=True)
                )

            sections[heading_name] = section_text

    # --------------------------------------
    # Extract IT department links
    # --------------------------------------

    it_links = extract_links(soup, IT_URL)

    # --------------------------------------
    # Find faculty section links
    # --------------------------------------

    faculty_links = []

    for link in it_links:

        name = link["name"].lower()
        url = link["url"].lower()

        if "faculty" in name or "faculty" in url:

            faculty_links.append(link)

    # --------------------------------------
    # Extract faculty information
    # --------------------------------------

    faculty_information = {
        "faculty_section_found": False,
        "faculty_source_links": faculty_links,
        "faculty_members": [],
        "faculty_tables": [],
        "faculty_text": "",
        "status": "Faculty details not detected"
    }

    # Look for faculty section in the IT page itself
    faculty_heading = None

    for heading in soup.find_all(
        ["h1", "h2", "h3", "h4", "h5", "h6"]
    ):

        if "faculty" in clean_text(
            heading.get_text(" ", strip=True)
        ).lower():

            faculty_heading = heading
            break

    if faculty_heading:

        faculty_information["faculty_section_found"] = True

        # Collect the nearest useful section/container
        faculty_container = faculty_heading.parent

        # Try to find a larger container holding faculty cards/table
        for _ in range(3):

            if faculty_container is None:
                break

            if (
                faculty_container.find("table")
                or faculty_container.find(
                    class_=re.compile(
                        "faculty|team|staff|member",
                        re.I
                    )
                )
            ):
                break

            faculty_container = faculty_container.parent

        if faculty_container:

            faculty_information["faculty_text"] = clean_text(
                faculty_container.get_text(" ", strip=True)
            )

            faculty_information["faculty_tables"] = extract_tables(
                faculty_container
            )

            # Extract faculty cards and their details
            faculty_cards = faculty_container.find_all(
                ["div", "article", "li"],
                class_=re.compile(
                    "faculty|team|staff|member",
                    re.I
                )
            )

            for card in faculty_cards:

                card_text = clean_text(
                    card.get_text(" ", strip=True)
                )

                card_images = extract_images(card, IT_URL)

                if card_text:

                    faculty_information["faculty_members"].append({
                        "details": card_text,
                        "images": card_images
                    })

            if (
                faculty_information["faculty_text"]
                or faculty_information["faculty_tables"]
                or faculty_information["faculty_members"]
            ):
                faculty_information["status"] = "Faculty section extracted"

    # --------------------------------------
    # If faculty is a separate page
    # --------------------------------------

    for link in faculty_links:

        faculty_url = link["url"]

        # Avoid repeating the same IT page
        if faculty_url.rstrip("/") == IT_URL.rstrip("/"):
            continue

        faculty_soup = get_page(faculty_url)

        if faculty_soup:

            faculty_information["separate_faculty_page"] = (
                extract_page_information(faculty_url)
            )

            faculty_information["status"] = (
                "Separate faculty page extracted"
            )

            break

    # --------------------------------------
    # Extract IT HOD section
    # --------------------------------------

    hod_information = {}

    for heading in soup.find_all(
        ["h1", "h2", "h3", "h4", "h5"]
    ):

        heading_name = clean_text(
            heading.get_text(" ", strip=True)
        )

        if "hod" in heading_name.lower():

            hod_information[heading_name] = clean_text(
                heading.parent.get_text(" ", strip=True)
            )

    # --------------------------------------
    # Final IT department data
    # --------------------------------------

    it_data = {
        "source_url": IT_URL,

        "department_name": "Information Technology",

        "department_information": full_page_information,

        "hod_information": hod_information,

        "faculty_information": faculty_information,

        "department_sections": sections,

        "department_links": it_links
    }

    print("\nIT Department extracted.")
    print("Faculty status:", faculty_information["status"])

    print(
        "Faculty members/cards detected:",
        len(faculty_information["faculty_members"])
    )

    return it_data


# ==========================================
# 5. COMBINE ALL INFORMATION
# ==========================================

def main():

    print("\n###################################")
    print("SANJIVANI COLLEGE WEBSITE SCRAPER")
    print("###################################")

    college_data = extract_college_information()

    time.sleep(1)

    departments_data = extract_all_departments()

    time.sleep(1)

    director_data = extract_director_information()

    time.sleep(1)

    it_data = extract_it_department_information()

    # --------------------------------------
    # Combine all extracted information
    # --------------------------------------

    complete_data = {

        "college_information": college_data,

        "all_departments_information": departments_data,

        "director_information": director_data,

        "information_technology_department": it_data

    }

    # --------------------------------------
    # Save JSON file
    # --------------------------------------

    output_file = "complete_college_data.json"

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            complete_data,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n###################################")
    print("SCRAPING COMPLETED")
    print("###################################")

    print("\nTotal departments detected:",
          departments_data["total_departments"])

    print("\nJSON file created:", output_file)


# ==========================================
# RUN PROGRAM
# ==========================================

if __name__ == "__main__":
    main()