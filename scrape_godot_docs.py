
import requests
from bs4 import BeautifulSoup
import os
import time

# ---- CONFIG ----
OUTPUT_DIR = "docs/godot"
DELAY_BETWEEN_REQUESTS = 1.5

# Important Godot documentation pages (topic: url)
# Latest stable Godot 4.x docs
GODOT_DOCS = {
    "nodes_and_scenes": "https://docs.godotengine.org/en/stable/getting_started/step_by_step/nodes_and_scenes.html",
    "gdscript_basics": "https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/gdscript_basics.html",
    "signals": "https://docs.godotengine.org/en/stable/getting_started/step_by_step/signals.html",
    "physics_intro": "https://docs.godotengine.org/en/stable/tutorials/physics/index.html",
    "character_body_2d": "https://docs.godotengine.org/en/stable/classes/class_characterbody2d.html",
    "character_body_3d": "https://docs.godotengine.org/en/stable/classes/class_characterbody3d.html",
    "animation_player": "https://docs.godotengine.org/en/stable/classes/class_animationplayer.html",
    "input_handling": "https://docs.godotengine.org/en/stable/tutorials/inputs/index.html",
    "autoloads_singletons": "https://docs.godotengine.org/en/stable/tutorials/scripting/singletons_autoload.html",
    "resources": "https://docs.godotengine.org/en/stable/tutorials/scripting/resources.html",
}


def clean_text(soup):
    """HTML se sirf useful text nikaalta hai."""
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()

    # Godot docs (Sphinx-based) mein main content usually "role-main" ya article tag mein hota hai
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
    print(f"Godot docs scraping shuru ho raha hai... ({len(GODOT_DOCS)} pages)\n")

    success_count = 0
    for topic, url in GODOT_DOCS.items():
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

    print(f"\nDone! {success_count}/{len(GODOT_DOCS)} pages successfully scrape hui.")
    print(f"Files yahan saved hain: {os.path.abspath(OUTPUT_DIR)}")


if __name__ == "__main__":
    main()