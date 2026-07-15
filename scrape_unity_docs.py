
import requests
from bs4 import BeautifulSoup
import os
import time

# ---- CONFIG ----
OUTPUT_DIR = "docs/unity"
DELAY_BETWEEN_REQUESTS = 1.5  # seconds - server ko overload na karein

# Important Unity documentation pages (topic: url)
# Tum yahan aur URLs add kar sakte ho jaise-jaise zaroorat ho
UNITY_DOCS = {
    "rigidbody": "https://docs.unity3d.com/Manual/class-Rigidbody.html",
    "animator": "https://docs.unity3d.com/Manual/class-Animator.html",
    "navmesh": "https://docs.unity3d.com/Manual/nav-BuildingNavMesh.html",
    "input_system": "https://docs.unity3d.com/Packages/com.unity.inputsystem@1.7/manual/index.html",
    "urp_overview": "https://docs.unity3d.com/Packages/com.unity.render-pipelines.universal@17.0/manual/index.html",
    "prefabs": "https://docs.unity3d.com/Manual/Prefabs.html",
    "physics_overview": "https://docs.unity3d.com/Manual/PhysicsSection.html",
    "scriptable_objects": "https://docs.unity3d.com/Manual/class-ScriptableObject.html",
    "coroutines": "https://docs.unity3d.com/Manual/Coroutines.html",
    "camera": "https://docs.unity3d.com/Manual/class-Camera.html",
}


def clean_text(soup):
    """HTML se sirf useful text nikaalta hai, navigation/scripts hata deta hai."""
    # Remove script, style, nav elements
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()

    # Unity docs mein main content usually ek specific div mein hota hai
    content = soup.find("div", {"id": "content-wrap"}) or soup.find("body")

    text = content.get_text(separator="\n", strip=True)

    # Multiple blank lines ko clean karo
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return "\n".join(lines)


def scrape_page(topic, url):
    """Ek page scrape karke text return karta hai."""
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
    print(f"Unity docs scraping shuru ho raha hai... ({len(UNITY_DOCS)} pages)\n")

    success_count = 0
    for topic, url in UNITY_DOCS.items():
        print(f"Scraping: {topic} -> {url}")
        text = scrape_page(topic, url)

        if text:
            filepath = os.path.join(OUTPUT_DIR, f"{topic}.txt")
            with open(filepath, "w", encoding="utf-8") as f:
                # Header add karo taaki source pata rahe
                f.write(f"Source: {url}\nTopic: {topic}\n\n")
                f.write(text)
            print(f"  [OK] Saved -> {filepath}")
            success_count += 1
        else:
            print(f"  [SKIP] {topic} fail ho gaya")

        time.sleep(DELAY_BETWEEN_REQUESTS)  # Server pe polite rehne ke liye

    print(f"\nDone! {success_count}/{len(UNITY_DOCS)} pages successfully scrape hui.")
    print(f"Files yahan saved hain: {os.path.abspath(OUTPUT_DIR)}")


if __name__ == "__main__":
    main()