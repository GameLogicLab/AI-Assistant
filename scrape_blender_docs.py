"""
Blender Documentation Scraper
------------------------------
Ye script Blender ki official documentation (Manual + Python API) se
important pages ka content nikaal ke local text files mein save karta hai.

Usage:
    python scrape_blender_docs.py

Output:
    docs/blender/ folder mein .txt files banengi.
"""

import requests
from bs4 import BeautifulSoup
import os
import time

# ---- CONFIG ----
OUTPUT_DIR = "docs/blender"
DELAY_BETWEEN_REQUESTS = 1.5

# Important Blender documentation pages (topic: url)
BLENDER_DOCS = {
    "modeling_intro": "https://docs.blender.org/manual/en/latest/modeling/introduction.html",
    "mesh_editing": "https://docs.blender.org/manual/en/latest/modeling/meshes/editing/introduction.html",
    "materials_intro": "https://docs.blender.org/manual/en/latest/render/shader_nodes/introduction.html",
    "animation_intro": "https://docs.blender.org/manual/en/latest/animation/introduction.html",
    "rigging_armatures": "https://docs.blender.org/manual/en/latest/animation/armatures/introduction.html",
    "python_api_intro": "https://docs.blender.org/api/current/info_quickstart.html",
    "python_bmesh": "https://docs.blender.org/api/current/bmesh.html",
    "uv_unwrapping": "https://docs.blender.org/manual/en/latest/modeling/meshes/uv/unwrapping.html",
    "lighting": "https://docs.blender.org/manual/en/latest/render/lights/introduction.html",
    "exporting_fbx": "https://docs.blender.org/manual/en/latest/addons/import_export/scene_fbx.html",
}


def clean_text(soup):
    """HTML se sirf useful text nikaalta hai."""
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()

    # Blender docs (Sphinx-based) mein main content usually "role-main" ya article tag mein hota hai
    content = soup.find("div", {"role": "main"}) or soup.find("article") or soup.find("body")

    text = content.get_text(separator="\n", strip=True)
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return "\n".join(lines)


def scrape_page(topic, url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        text = clean_text(soup)
        return text
    except requests.exceptions.RequestException as e:
        print(f"  [ERROR] {topic}: {e}")
        return None


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"Blender docs scraping shuru ho raha hai... ({len(BLENDER_DOCS)} pages)\n")

    success_count = 0
    for topic, url in BLENDER_DOCS.items():
        print(f"Scraping: {topic} -> {url}")
        text = scrape_page(topic, url)

        if text:
            filepath = os.path.join(OUTPUT_DIR, f"{topic}.txt")
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(f"Source: {url}\nTopic: {topic}\n\n")
                f.write(text)
            print(f"  [OK] Saved -> {filepath}")
            success_count += 1
        else:
            print(f"  [SKIP] {topic} fail ho gaya")

        time.sleep(DELAY_BETWEEN_REQUESTS)

    print(f"\nDone! {success_count}/{len(BLENDER_DOCS)} pages successfully scrape hui.")
    print(f"Files yahan saved hain: {os.path.abspath(OUTPUT_DIR)}")


if __name__ == "__main__":
    main()