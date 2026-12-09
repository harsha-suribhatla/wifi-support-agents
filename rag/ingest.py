"""Build the vector index from the guide:  python -m src.rag.ingest"""
from .retriever import INDEX_FILE, build_index

if __name__ == "__main__":
    idx = build_index()
    print(f"Indexed {len(idx['sections'])} guide sections using '{idx['backend']}' -> {INDEX_FILE}")
    for s in idx["sections"]:
        print(f"  [{s.id}] {s.title} ({len(s.steps)} steps)")
