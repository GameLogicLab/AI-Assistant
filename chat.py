import chromadb
from chromadb.utils import embedding_functions
import requests
import json

# ---- CONFIG ----
DB_PATH = "chroma_db"
COLLECTION_NAME = "gamedev_docs"
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3.1:8b"
N_RESULTS = 4  # kitne relevant chunks retrieve karne hain har query ke liye


def get_relevant_chunks(collection, query, n_results=N_RESULTS):
    """ChromaDB se query ke sabse relevant chunks dhoondta hai."""
    results = collection.query(
        query_texts=[query],
        n_results=n_results
    )

    chunks = results["documents"][0]
    metadatas = results["metadatas"][0]

    return list(zip(chunks, metadatas))


def build_prompt(query, relevant_chunks):
    """RAG context + user question ko ek prompt mein combine karta hai."""
    context_parts = []
    for chunk, meta in relevant_chunks:
        source = f"[{meta['engine'].upper()} - {meta['topic']}]"
        context_parts.append(f"{source}\n{chunk}")

    context = "\n\n---\n\n".join(context_parts)

    prompt = f"""Tum ek game development assistant ho jo Unity, Godot, aur Blender mein expert ho.
Neeche diye gaye documentation context ka use karke user ke question ka answer do.
Agar context mein relevant info na ho, toh apne general knowledge se answer do,
lekin bata do ki ye documentation se nahi aaya.

CONTEXT:
{context}

QUESTION: {query}

ANSWER:"""

    return prompt


def query_ollama(prompt):
    """Ollama API ko call karke response generate karta hai."""
    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        response.raise_for_status()
        result = response.json()
        return result.get("response", "[No response received]")
    except requests.exceptions.ConnectionError:
        return "[ERROR] Ollama se connect nahi ho pa raha. Check karo Ollama chal raha hai ya nahi."
    except requests.exceptions.RequestException as e:
        return f"[ERROR] {e}"


def main():
    print("=" * 60)
    print("  Game Dev AI Assistant (Unity + Godot + Blender)")
    print("  Type 'exit' ya 'quit' likh ke chat band kar sakte ho")
    print("=" * 60)
    print()

    # ChromaDB se connect karo
    client = chromadb.PersistentClient(path=DB_PATH)
    embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )
    collection = client.get_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_fn
    )

    print(f"RAG database loaded. Total chunks: {collection.count()}\n")

    while True:
        query = input("Tum: ").strip()

        if query.lower() in ["exit", "quit", "bye"]:
            print("\nBye! Phir milenge.")
            break

        if not query:
            continue

        print("\n[Searching relevant docs...]")
        relevant_chunks = get_relevant_chunks(collection, query)

        # Dikhado konse sources use ho rahe hain (transparency ke liye)
        sources = set(f"{meta['engine']}/{meta['topic']}" for _, meta in relevant_chunks)
        print(f"[Sources found: {', '.join(sources)}]\n")

        prompt = build_prompt(query, relevant_chunks)

        print("[Generating answer...]\n")
        answer = query_ollama(prompt)

        print(f"AI: {answer}\n")
        print("-" * 60)


if __name__ == "__main__":
    main()