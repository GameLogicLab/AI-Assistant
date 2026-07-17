
import requests
from bs4 import BeautifulSoup
import os
import time

# ---- CONFIG ----
OUTPUT_DIR = "docs/opengl"
DELAY_BETWEEN_REQUESTS = 1.5
BASE_URL = "https://learnopengl.com"

# Saare major chapters (site ke navigation structure ke hisab se)
OPENGL_DOCS = {
    "introduction": "/Introduction",

    # Getting Started
    "gs_opengl": "/Getting-started/OpenGL",
    "gs_creating_window": "/Getting-started/Creating-a-window",
    "gs_hello_window": "/Getting-started/Hello-Window",
    "gs_hello_triangle": "/Getting-started/Hello-Triangle",
    "gs_shaders": "/Getting-started/Shaders",
    "gs_textures": "/Getting-started/Textures",
    "gs_transformations": "/Getting-started/Transformations",
    "gs_coordinate_systems": "/Getting-started/Coordinate-Systems",
    "gs_camera": "/Getting-started/Camera",
    "gs_review": "/Getting-started/Review",

    # Lighting
    "light_colors": "/Lighting/Colors",
    "light_basic": "/Lighting/Basic-Lighting",
    "light_materials": "/Lighting/Materials",
    "light_maps": "/Lighting/Lighting-maps",
    "light_casters": "/Lighting/Light-casters",
    "light_multiple": "/Lighting/Multiple-lights",

    # Model Loading
    "model_assimp": "/Model-Loading/Assimp",
    "model_mesh": "/Model-Loading/Mesh",
    "model_model": "/Model-Loading/Model",

    # Advanced OpenGL
    "adv_depth_testing": "/Advanced-OpenGL/Depth-testing",
    "adv_stencil_testing": "/Advanced-OpenGL/Stencil-testing",
    "adv_blending": "/Advanced-OpenGL/Blending",
    "adv_face_culling": "/Advanced-OpenGL/Face-culling",
    "adv_framebuffers": "/Advanced-OpenGL/Framebuffers",
    "adv_cubemaps": "/Advanced-OpenGL/Cubemaps",
    "adv_data": "/Advanced-OpenGL/Advanced-Data",
    "adv_glsl": "/Advanced-OpenGL/Advanced-GLSL",
    "adv_geometry_shader": "/Advanced-OpenGL/Geometry-Shader",
    "adv_instancing": "/Advanced-OpenGL/Instancing",
    "adv_anti_aliasing": "/Advanced-OpenGL/Anti-Aliasing",

    # Advanced Lighting
    "adv_light_main": "/Advanced-Lighting/Advanced-Lighting",
    "adv_gamma_correction": "/Advanced-Lighting/Gamma-Correction",
    "shadow_mapping": "/Advanced-Lighting/Shadows/Shadow-Mapping",
    "point_shadows": "/Advanced-Lighting/Shadows/Point-Shadows",
    "normal_mapping": "/Advanced-Lighting/Normal-Mapping",
    "parallax_mapping": "/Advanced-Lighting/Parallax-Mapping",
    "hdr": "/Advanced-Lighting/HDR",
    "bloom": "/Advanced-Lighting/Bloom",
    "deferred_shading": "/Advanced-Lighting/Deferred-Shading",
    "ssao": "/Advanced-Lighting/SSAO",

    # PBR
    "pbr_theory": "/PBR/Theory",
    "pbr_lighting": "/PBR/Lighting",
    "pbr_diffuse_irradiance": "/PBR/IBL/Diffuse-irradiance",
    "pbr_specular_ibl": "/PBR/IBL/Specular-IBL",

    # In Practice
    "debugging": "/In-Practice/Debugging",
    "text_rendering": "/In-Practice/Text-Rendering",
}


def clean_text(soup):
    """HTML se sirf useful text nikaalta hai, nav/scripts hata deta hai."""
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()

    content = soup.find("div", {"id": "content"}) or soup.find("article") or soup.find("body")

    text = content.get_text(separator="\n", strip=True)
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return "\n".join(lines)


def scrape_page(topic, path):
    url = BASE_URL + path
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        text = clean_text(soup)
        return text, url
    except requests.exceptions.RequestException as e:
        print(f"  [ERROR] {topic}: {e}")
        return None, url


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"LearnOpenGL docs scraping shuru ho raha hai... ({len(OPENGL_DOCS)} pages)\n")

    success_count = 0
    for topic, path in OPENGL_DOCS.items():
        print(f"Scraping: {topic} -> {BASE_URL}{path}")
        text, url = scrape_page(topic, path)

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

    print(f"\nDone! {success_count}/{len(OPENGL_DOCS)} pages successfully scrape hui.")
    print(f"Files yahan saved hain: {os.path.abspath(OUTPUT_DIR)}")


if __name__ == "__main__":
    main()