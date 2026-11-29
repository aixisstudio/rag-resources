"""Minimal self-contained RAG demo: no API keys, no dependencies.

Pipeline: chunk -> index (TF-IDF vectors) -> retrieve (cosine) -> build prompt.
To go to production, replace `embed()` with a real embedding model and
`generate()` with an LLM call. The rest of the structure stays the same.
"""
import math
import re
from collections import Counter

DOCS = {
    "wiretap.md": "Wiretap is a local-first application firewall. It shows which process "
                  "opens each network connection and correlates outbound data with user presence.",
    "rag.md": "Retrieval-augmented generation retrieves relevant passages from a corpus and "
              "places them in the prompt so the model answers from evidence, reducing hallucination.",
    "chunking.md": "Chunking splits documents into passages. Chunks that are too large dilute "
                   "relevance; chunks that are too small lose context. Overlap preserves boundaries.",
}


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def chunk(text, size=40, overlap=10):
    words = text.split()
    step = max(1, size - overlap)
    return [" ".join(words[i:i + size]) for i in range(0, max(1, len(words)), step)]


def build_index(docs):
    chunks = [(name, c) for name, text in docs.items() for c in chunk(text)]
    df = Counter(t for _, c in chunks for t in set(tokenize(c)))
    n = len(chunks)
    idf = {t: math.log((1 + n) / (1 + d)) + 1 for t, d in df.items()}
    return chunks, idf


def embed(text, idf):
    tf = Counter(tokenize(text))
    vec = {t: c * idf.get(t, 0.0) for t, c in tf.items()}
    norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
    return {t: v / norm for t, v in vec.items()}


def cosine(a, b):
    return sum(v * b.get(t, 0.0) for t, v in a.items())


def retrieve(query, chunks, idf, k=2):
    q = embed(query, idf)
    scored = [(cosine(q, embed(c, idf)), name, c) for name, c in chunks]
    return sorted(scored, reverse=True)[:k]


def build_prompt(query, hits):
    context = "\n".join(f"[{name}] {c}" for _, name, c in hits)
    return f"Answer using only the context. Cite sources.\n\nContext:\n{context}\n\nQuestion: {query}\nAnswer:"


def generate(prompt):
    return "(plug your LLM call here)\n" + prompt


if __name__ == "__main__":
    chunks, idf = build_index(DOCS)
    question = "What does chunking do to relevance?"
    hits = retrieve(question, chunks, idf)
    for score, name, _ in hits:
        print(f"{score:.3f}  {name}")
    print()
    print(generate(build_prompt(question, hits)))
