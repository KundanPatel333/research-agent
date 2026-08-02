"""
ingest.py
---------
Loads all PDFs from a source folder, splits them into overlapping text
chunks, embeds each chunk locally (sentence-transformers), and builds
a FAISS index for fast similarity search.

Each chunk keeps metadata (source filename + page number) so that the
query step can cite exactly where an answer came from.
"""

import os
import pickle
import numpy as np
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
import faiss

EMBED_MODEL_NAME = "all-MiniLM-L6-v2"   # small, fast, runs fully local (free)
CHUNK_SIZE = 800        # characters per chunk
CHUNK_OVERLAP = 150     # overlap between consecutive chunks

INDEX_DIR = os.path.join(os.path.dirname(__file__), "..", "faiss_index")
INDEX_PATH = os.path.join(INDEX_DIR, "index.faiss")
META_PATH = os.path.join(INDEX_DIR, "meta.pkl")


def load_pdf_pages(pdf_path):
    """Returns a list of (page_number, page_text) for one PDF."""
    reader = PdfReader(pdf_path)
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            pages.append((i, text))
    return pages


def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Simple sliding-window chunker over raw text."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks


def build_index(source_dir, verbose=True):
    """
    Walks source_dir for .pdf files, chunks each page, embeds every
    chunk, and writes a FAISS index + a parallel metadata list to disk.
    """
    os.makedirs(INDEX_DIR, exist_ok=True)

    model = SentenceTransformer(EMBED_MODEL_NAME)

    all_chunks = []      # text of every chunk, in order
    all_meta = []         # {"source": filename, "page": n} per chunk

    pdf_files = sorted(f for f in os.listdir(source_dir) if f.lower().endswith(".pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {source_dir}")

    for filename in pdf_files:
        path = os.path.join(source_dir, filename)
        pages = load_pdf_pages(path)
        for page_num, page_text in pages:
            for chunk in chunk_text(page_text):
                if chunk.strip():
                    all_chunks.append(chunk)
                    all_meta.append({"source": filename, "page": page_num})
        if verbose:
            print(f"  ingested {filename}: {len(pages)} pages")

    if verbose:
        print(f"Embedding {len(all_chunks)} chunks with {EMBED_MODEL_NAME} ...")

    embeddings = model.encode(all_chunks, show_progress_bar=verbose, normalize_embeddings=True)
    embeddings = np.array(embeddings, dtype="float32")

    # Inner product on normalized vectors == cosine similarity
    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    faiss.write_index(index, INDEX_PATH)
    with open(META_PATH, "wb") as f:
        pickle.dump({"chunks": all_chunks, "meta": all_meta}, f)

    if verbose:
        print(f"Index built: {len(all_chunks)} chunks -> {INDEX_PATH}")

    return index, all_chunks, all_meta


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build FAISS index from a folder of PDFs")
    parser.add_argument("--docs", required=True, help="Folder containing source PDFs")
    args = parser.parse_args()
    build_index(args.docs)
