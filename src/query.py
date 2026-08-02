"""
query.py
--------
Given a question:
  1. Embed it with the same local embedding model used at ingest time.
  2. Retrieve the top-k most similar chunks from the FAISS index.
  3. Build a prompt that labels each chunk as a numbered source [S1], [S2]...
  4. Ask the LLM (Groq, free tier) to answer using ONLY those sources,
     citing which source number backs each claim, and to say clearly
     if the answer isn't in the sources.
"""

import os
import pickle
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

EMBED_MODEL_NAME = "all-MiniLM-L6-v2"
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
TOP_K = 4

INDEX_DIR = os.path.join(os.path.dirname(__file__), "..", "faiss_index")
INDEX_PATH = os.path.join(INDEX_DIR, "index.faiss")
META_PATH = os.path.join(INDEX_DIR, "meta.pkl")

SYSTEM_PROMPT = """You are a research assistant that answers questions using ONLY the
numbered sources provided in the user message. Follow these rules strictly:

1. Every factual claim in your answer must be followed by the source tag(s) that
   support it, like [S1] or [S1][S3].
2. Do not use any outside knowledge. Only use what is in the provided sources.
3. If the sources do not contain enough information to answer the question,
   say clearly: "The provided sources do not contain enough information to
   answer this." Do not guess.
4. Be concise and direct. Do not repeat the sources verbatim; synthesize in
   your own words.
"""

_model = None
_index = None
_chunks = None
_meta = None


def _load():
    global _model, _index, _chunks, _meta
    if _model is None:
        _model = SentenceTransformer(EMBED_MODEL_NAME)
    if _index is None:
        if not os.path.exists(INDEX_PATH):
            raise FileNotFoundError(
                "No FAISS index found. Run `python src/agent.py ingest --docs <folder>` first."
            )
        _index = faiss.read_index(INDEX_PATH)
        with open(META_PATH, "rb") as f:
            data = pickle.load(f)
        _chunks, _meta = data["chunks"], data["meta"]
    return _model, _index, _chunks, _meta


def retrieve(question, k=TOP_K):
    model, index, chunks, meta = _load()
    q_vec = model.encode([question], normalize_embeddings=True)
    q_vec = np.array(q_vec, dtype="float32")
    scores, ids = index.search(q_vec, k)
    results = []
    for score, idx in zip(scores[0], ids[0]):
        if idx == -1:
            continue
        results.append({
            "text": chunks[idx],
            "source": meta[idx]["source"],
            "page": meta[idx]["page"],
            "score": float(score),
        })
    return results


def build_prompt(question, sources):
    labeled = []
    for i, s in enumerate(sources, start=1):
        labeled.append(f"[S{i}] (source: {s['source']}, page {s['page']})\n{s['text'].strip()}")
    context = "\n\n".join(labeled)
    return f"""Sources:
{context}

Question: {question}

Answer the question using only the sources above, citing [S#] for every claim."""


def ask(question, k=TOP_K, api_key=None):
    """Retrieves context and returns (answer_text, sources_used)."""
    sources = retrieve(question, k=k)
    if not sources:
        return "The provided sources do not contain enough information to answer this.", []

    prompt = build_prompt(question, sources)

    client = Groq(api_key=api_key or os.getenv("GROQ_API_KEY"))
    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
    )
    answer = completion.choices[0].message.content
    return answer, sources


def format_citation_key(sources):
    lines = ["\nSource key:"]
    for i, s in enumerate(sources, start=1):
        lines.append(f"  [S{i}] {s['source']}, page {s['page']} (similarity={s['score']:.2f})")
    return "\n".join(lines)
