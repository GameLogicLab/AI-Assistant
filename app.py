"""
Game Dev AI Assistant - Web Server
------------------------------------
Flask backend jo browser-based chat UI ko RAG (ChromaDB) aur Ollama se
connect karta hai. Poora local, offline chalta hai.

Prerequisite:
    - Ollama background mein chal raha ho
    - chroma_db/ folder already bana ho (build_rag_db.py se, isi project
      folder ke andar honi chahiye)

Usage:
    python app.py

Phir browser mein kholo:
    http://localhost:5000
"""

from flask import Flask, request, jsonify, render_template
import chromadb
from chromadb.utils import embedding_functions
import requests
import re

# ---- CONFIG ----
DB_PATH = "chroma_db"
COLLECTION_NAME = "gamedev_docs"
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3.1:8b"
N_RESULTS = 4

# Hinglish/Hindi-ish words jo pure-English answer mein leak ho jate hain agar
# model ne rule follow nahi kiya. Agar answer mein inme se kaafi mile aur
# question pure English tha, to hum ek "force English" retry chalayenge.
HINDI_MARKERS = [
    " hai", " hain", " ka ", " ki ", " ke ", " aur ", " jo ", " karta ",
    " karte ", " karna ", " mein ", " se ", " ko ", " liye ", " yeh ",
    " apna ", " aapka ", " jaroori "
]

app = Flask(__name__)

# ---- Startup: RAG DB se connect karo ----
print("RAG database load ho raha hai...")
client = chromadb.PersistentClient(path=DB_PATH)
embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)
collection = client.get_collection(
    name=COLLECTION_NAME,
    embedding_function=embedding_fn
)
print(f"RAG database loaded. Total chunks: {collection.count()}")


def detect_language(text):
    """Devanagari script = Hindi. Warna English (Roman script) treat karo."""
    if re.search(r'[\u0900-\u097F]', text):
        return "hindi"
    return "english"


def looks_like_hinglish(text):
    """Rough heuristic: kitne Hindi/Hinglish marker words hain answer mein."""
    lower = f" {text.lower()} "
    count = sum(1 for marker in HINDI_MARKERS if marker in lower)
    return count >= 3  # threshold - 3+ markers matlab likely Hinglish hai


def get_relevant_chunks(query, n_results=N_RESULTS):
    results = collection.query(query_texts=[query], n_results=n_results)
    chunks = results["documents"][0]
    metadatas = results["metadatas"][0]
    return list(zip(chunks, metadatas))


def build_prompt(query, relevant_chunks, history, lang):
    context_parts = []
    for chunk, meta in relevant_chunks:
        source = f"[{meta['engine'].upper()} - {meta['topic']}]"
        context_parts.append(f"{source}\n{chunk}")
    context = "\n\n---\n\n".join(context_parts)

    history_text = ""
    if history:
        history_lines = []
        for turn in history[-5:]:
            history_lines.append(f"User: {turn['user']}\nAI: {turn['ai']}")
        history_text = "\n\n".join(history_lines)

    lang_label = "Hindi (Devanagari script)" if lang == "hindi" else "plain English"

    prompt = f"""You are a game development assistant expert in Unity, Godot, Blender, and OpenGL.

LANGUAGE RULE: Respond ONLY in {lang_label}. Do not mix in Hindi/Hinglish words if the
target language is English. Do not switch scripts. This rule is mandatory.

Use the documentation context below to answer the question.
If the context doesn't contain relevant info, answer from your general knowledge,
but mention that it isn't from the documentation.

{"PREVIOUS CONVERSATION:" + chr(10) + history_text + chr(10) + chr(10) if history_text else ""}DOCUMENTATION CONTEXT:
{context}

QUESTION: {query}

ANSWER (in {lang_label} only):"""

    return prompt


def build_translate_prompt(answer_text):
    """Fallback: agar English chahiye tha lekin Hinglish aa gaya, isse pure
    English mein rewrite karwate hain — content same rakhte hue."""
    return f"""Rewrite the following text in plain, natural English only.
Keep all technical meaning and information exactly the same — just remove any
Hindi/Hinglish words and phrasing, and do not add any new information.

TEXT TO REWRITE:
{answer_text}

REWRITTEN (English only):"""


def query_ollama(prompt):
    payload = {"model": MODEL_NAME, "prompt": prompt, "stream": False}
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        response.raise_for_status()
        return response.json().get("response", "[No response received]")
    except requests.exceptions.ConnectionError:
        return "[ERROR] Ollama se connect nahi ho pa raha. Check karo Ollama chal raha hai ya nahi."
    except requests.exceptions.RequestException as e:
        return f"[ERROR] {e}"


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    query = data.get("message", "").strip()
    history = data.get("history", [])

    if not query:
        return jsonify({"error": "Empty message"}), 400

    lang = detect_language(query)

    relevant_chunks = get_relevant_chunks(query)
    sources = sorted(set(f"{meta['engine']}/{meta['topic']}" for _, meta in relevant_chunks))

    prompt = build_prompt(query, relevant_chunks, history, lang)
    answer = query_ollama(prompt)

    # Fallback pass: agar English chahiye tha but Hinglish leak ho gaya,
    # ek chhota rewrite pass chala do
    if lang == "english" and looks_like_hinglish(answer):
        translate_prompt = build_translate_prompt(answer)
        answer = query_ollama(translate_prompt)

    return jsonify({
        "answer": answer,
        "sources": sources
    })


if __name__ == "__main__":
    print("\nServer chalu ho raha hai...")
    print("Browser mein kholo: http://localhost:5000\n")
    app.run(host="0.0.0.0", port=5000, debug=False)