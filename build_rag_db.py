import os
import chromadb
from chromadb.utils import embedding_functions

# ---- CONFIG ----
DOCS_ROOT = "docs"  # yahan unity/, godot/, blender/ subfolders hain
DB_PATH = "chroma_db"
COLLECTION_NAME = "gamedev_docs"
CHUNK_SIZE = 800       # characters per chunk
CHUNK_OVERLAP = 100    # overlap taaki context na tute chunk boundary pe


def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Lambe text ko chhote overlapping chunks mein todta hai."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


def load_all_docs():
    """docs/ ke andar sab .txt files padhta hai, engine (subfolder naam) ke saath."""
    all_docs = []  # list of (engine, topic, text)

    for engine_folder in os.listdir(DOCS_ROOT):
        engine_path = os.path.join(DOCS_ROOT, engine_folder)
        if not os.path.isdir(engine_path):
            continue

        for filename in os.listdir(engine_path):
            if not filename.endswith(".txt"):
                continue

            filepath = os.path.join(engine_path, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                text = f.read()

            topic = filename.replace(".txt", "")
            all_docs.append((engine_folder, topic, text))

    return all_docs


def main():
    print("RAG database banana shuru ho raha hai...\n")

    # Step 1: Saare docs load karo
    docs = load_all_docs()
    print(f"Total {len(docs)} documents mile (unity/godot/blender combined).\n")

    if not docs:
        print("[ERROR] Koi docs nahi mile! Check karo 'docs/' folder sahi jagah hai.")
        return

    # Step 2: ChromaDB client banao (persistent - disk pe save hoga)
    client = chromadb.PersistentClient(path=DB_PATH)

    # Free local embedding model use karenge (sentence-transformers)
    # Ye automatically download hoga pehli baar (~80MB, chhota hai)
    embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )

    # Purani collection hai toh delete karo (fresh build ke liye)
    try:
        client.delete_collection(COLLECTION_NAME)
        print("Purani collection mili, delete karke fresh bana rahe hain.\n")
    except Exception:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_fn
    )

    # Step 3: Har doc ko chunk karo aur database mein add karo
    all_chunks = []
    all_ids = []
    all_metadatas = []

    chunk_counter = 0
    for engine, topic, text in docs:
        chunks = chunk_text(text)
        for i, chunk in enumerate(chunks):
            all_chunks.append(chunk)
            all_ids.append(f"{engine}_{topic}_{i}_{chunk_counter}")
            all_metadatas.append({"engine": engine, "topic": topic})
            chunk_counter += 1

    print(f"Total {len(all_chunks)} chunks banaye gaye {len(docs)} docs se.")
    print("Embeddings generate ho rahe hain aur database mein save ho raha hai...")
    print("(Pehli baar thoda time lagega, embedding model download bhi ho raha hoga)\n")

    # ChromaDB mein batch mein add karo (bade batches se speed better)
    batch_size = 50
    for i in range(0, len(all_chunks), batch_size):
        batch_chunks = all_chunks[i:i + batch_size]
        batch_ids = all_ids[i:i + batch_size]
        batch_metadatas = all_metadatas[i:i + batch_size]

        collection.add(
            documents=batch_chunks,
            ids=batch_ids,
            metadatas=batch_metadatas
        )
        print(f"  Progress: {min(i + batch_size, len(all_chunks))}/{len(all_chunks)} chunks added")

    print(f"\nDone! RAG database ban gaya hai.")
    print(f"Location: {os.path.abspath(DB_PATH)}")
    print(f"Total chunks stored: {len(all_chunks)}")


if __name__ == "__main__":
    main()