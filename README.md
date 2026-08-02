# Research Agent (with Citations)

A CLI agent that takes a question and a folder of PDF source documents,
retrieves the relevant passages, and returns an answer where every claim
is tagged with the source document and page it came from. If the answer
isn't in the provided sources, the agent says so instead of guessing.

Built for the Rooman AI Challenge — Category 4 (Voice & Agentic),
Research Agent (with Citations).

## How it works

```
PDFs  ->  chunk text  ->  embed locally (sentence-transformers)  ->  FAISS index
                                                                          |
question -> embed -> search FAISS for top-k similar chunks -> prompt LLM (Groq)
                                                                          |
                                                            answer with [S1][S2] citations
```

This is Retrieval-Augmented Generation (RAG): the LLM never answers from
its own memory, only from the retrieved chunks that are pasted into its
prompt, and it's instructed to cite which chunk backs each claim.

## Tech stack

- **Embeddings**: `sentence-transformers` (`all-MiniLM-L6-v2`) — runs
  fully locally, no API cost, no network dependency for retrieval.
- **Vector search**: FAISS (`IndexFlatIP` over normalized vectors, i.e.
  cosine similarity).
- **LLM (answer synthesis)**: [Groq](https://console.groq.com) —
  free tier, fast inference, OpenAI-compatible chat API.
- **PDF parsing**: `pypdf`.

## Setup

1. Clone the repo and install dependencies:

   ```bash
   git clone <your-repo-url>
   cd research-agent
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Get a free Groq API key from https://console.groq.com/keys, then:

   ```bash
   cp .env.example .env
   # edit .env and paste your key into GROQ_API_KEY
   ```

3. Build the index from the sample PDFs (or your own):

   ```bash
   python src/agent.py ingest --docs data/sample_docs
   ```

   This creates `faiss_index/index.faiss` and `faiss_index/meta.pkl`.
   The first run also downloads the embedding model (~90MB) from
   Hugging Face — this needs internet access once, after that
   embedding runs fully offline.

## Running the agent

Ask a single question:

```bash
python src/agent.py ask "How many days of paid annual leave does a full-time employee get?"
```

Interactive mode:

```bash
python src/agent.py chat
```

Regenerate the full sample transcript (used for `outputs/sample_qa_transcript.md`):

```bash
python src/batch_ask.py
```

### Using your own documents

Drop any PDFs into a folder and re-run ingest against that folder:

```bash
python src/agent.py ingest --docs path/to/your/pdfs
```

## Sample output

```
$ python src/agent.py ask "How long is maternity leave?"

Answer:
Maternity leave is granted for 26 weeks, in line with the Maternity
Benefit Act [S1]. Paternity leave is separate and is granted for 2
weeks, to be taken within 3 months of the child's birth [S1].

Source key:
  [S1] leave_policy.pdf, page 1 (similarity=0.81)
  [S2] remote_work_policy.pdf, page 1 (similarity=0.24)
```

See `data/sample_questions.md` for the full question set and
`outputs/sample_qa_transcript.md` for the complete generated transcript
(9 questions, including one deliberately outside the source documents
to demonstrate the "not enough information" behaviour).

## Design choices & tradeoffs

- **Local embeddings, hosted LLM**: Embeddings run locally
  (`all-MiniLM-L6-v2`) so retrieval is free and works offline after the
  first download. Only answer synthesis calls the Groq API, which
  keeps costs at zero on Groq's free tier while still using a strong
  model (`llama-3.3-70b-versatile`) for reasoning.
- **Chunking**: Fixed-size character chunks (800 chars, 150 overlap)
  rather than sentence- or semantic-based chunking. Simple and fast to
  implement in 24 hours; the overlap reduces the chance of splitting a
  fact across two chunks. Semantic chunking (e.g. splitting on headings)
  would likely improve retrieval precision on longer documents.
- **Flat FAISS index (`IndexFlatIP`)**: Exact search, no approximation.
  Fine for the demo corpus (dozens of chunks); would not scale well
  past ~100K chunks, where an IVF or HNSW index would be needed.
- **Citation enforcement is prompt-based, not structurally verified**:
  The system prompt instructs the model to tag every claim with
  `[S#]`, but nothing currently checks that a cited source actually
  contains the claim. A stronger version would post-hoc verify each
  citation against the source text (e.g. via a second, smaller
  similarity check) and flag unsupported claims.
- **Top-k = 4**: Chosen empirically as a balance between giving the
  model enough context and keeping the prompt small. Not tuned against
  a labeled retrieval-quality benchmark due to the time limit.
- **No re-ranking step**: Retrieval is pure vector similarity. A
  cross-encoder re-ranker on top of the initial FAISS results would
  likely improve precision, especially for questions with more than
  one plausible matching chunk.
- **What I'd improve with more time**: structured citation
  verification, semantic/heading-based chunking, a re-ranking step,
  support for non-PDF sources (docx, web pages via a search tool), and
  a small eval set with expected answers to measure retrieval
  precision/recall rather than spot-checking outputs manually.

## Project structure

```
research-agent/
├── README.md
├── requirements.txt
├── .env.example
├── src/
│   ├── ingest.py       # PDF -> chunks -> embeddings -> FAISS index
│   ├── query.py         # retrieval + Groq-based answer synthesis
│   ├── agent.py         # CLI entry point (ingest / ask / chat)
│   └── batch_ask.py     # runs the sample question set end-to-end
├── data/
│   ├── sample_docs/     # 3 sample company-policy PDFs
│   ├── make_sample_pdfs.py
│   └── sample_questions.md
└── outputs/
    └── sample_qa_transcript.md   # generated by batch_ask.py
```
