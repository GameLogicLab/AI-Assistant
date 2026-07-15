from flask import Flask, request, jsonify, render_template
import chromadb
from chromadb.utils import embedding_functions
import requests

# ---- CONFIG ----
DB_PATH = "chroma_db"
COLLECTION_NAME = "gamedev_docs"
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3.1:8b"
N_RESULTS = 4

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


def get_relevant_chunks(query, n_results=N_RESULTS):
    results = collection.query(query_texts=[query], n_results=n_results)
    chunks = results["documents"][0]
    metadatas = results["metadatas"][0]
    return list(zip(chunks, metadatas))


def build_prompt(query, relevant_chunks, history):
    context_parts = []
    for chunk, meta in relevant_chunks:
        source = f"[{meta['engine'].upper()} - {meta['topic']}]"
        context_parts.append(f"{source}\n{chunk}")
    context = "\n\n---\n\n".join(context_parts)

    # Pichli conversation history bhi shamil karo (short-term memory)
    history_text = ""
    if history:
        history_lines = []
        for turn in history[-5:]:  # sirf last 5 turns, prompt zyada bada na ho
            history_lines.append(f"User: {turn['user']}\nAI: {turn['ai']}")
        history_text = "\n\n".join(history_lines)

    prompt = f"""Tum ek game development assistant ho jo Unity, Godot, aur Blender mein expert ho.
Neeche diye gaye documentation context ka use karke user ke question ka answer do.
Agar context mein relevant info na ho, toh apne general knowledge se answer do,
lekin bata do ki ye documentation se nahi aaya.

{"PREVIOUS CONVERSATION:" + chr(10) + history_text + chr(10) + chr(10) if history_text else ""}DOCUMENTATION CONTEXT:
{context}

QUESTION: {query}

ANSWER:"""

    return prompt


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

    relevant_chunks = get_relevant_chunks(query)
    sources = sorted(set(f"{meta['engine']}/{meta['topic']}" for _, meta in relevant_chunks))

    prompt = build_prompt(query, relevant_chunks, history)
    answer = query_ollama(prompt)

    return jsonify({
        "answer": answer,
        "sources": sources
    })


if __name__ == "__main__":
    print("\nServer chalu ho raha hai...")
    print("Browser mein kholo: http://localhost:5000\n")
    app.run(host="0.0.0.0", port=5000, debug=False)