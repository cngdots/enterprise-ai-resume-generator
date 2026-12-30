import os
from pathlib import Path

import numpy as np
from docx import Document
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[1]
JD_FOLDER = BASE_DIR / "data" / "job_descriptions"

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "gemini-embedding-001"
)

# Step 1: Read Word documents
def load_documents():
    documents = []

    for file in sorted(JD_FOLDER.glob("*.docx")):

        if file.name.startswith("~$"):
            continue

        doc = Document(file)

        parts = [para.text for para in doc.paragraphs]

        for table in doc.tables:
            for row in table.rows:
                parts.append(
                    " | ".join(cell.text for cell in row.cells)
                )

        text = "\n".join(parts)

        if text.strip():
            documents.append({
                "source": file.name,
                "text": text
            })

    return documents

# Step 2: Split documents into chunks
def chunk_text(text, chunk_size=150, overlap=30):

    words = text.split()
    chunks = []

    for start in range(
        0, len(words), chunk_size - overlap
    ):
        chunk = words[start:start + chunk_size]

        chunks.append(" ".join(chunk))

        if start + chunk_size >= len(words):
            break

    return chunks

# Step 3: Generate vector embeddings
def get_embedding(client, text, task_type):

    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text,
        config=types.EmbedContentConfig(
            task_type=task_type
        )
    )

    vector = np.array(
        response.embeddings[0].values,
        dtype=np.float32
    )

    return vector

# Step 4: Calculate cosine similarity
def cosine_similarity(vector1, vector2):

    denominator = (
        np.linalg.norm(vector1)
        * np.linalg.norm(vector2)
    )

    if denominator == 0:
        return 0.0

    return float(
        np.dot(vector1, vector2) / denominator
    )

# Step 5: Build the vector store
class RAGEngine:

    def __init__(self):

        self.client = genai.Client(
            api_key=os.getenv("GEMINI_API_KEY")
        )

        self.vector_store = []

    def build_index(self):

        documents = load_documents()

        if not documents:
            raise ValueError("No Word documents found")

        self.vector_store = []

        for doc in documents:

            chunks = chunk_text(doc["text"])

            for index, chunk in enumerate(chunks):

                embedding = get_embedding(
                    self.client,
                    chunk,
                    "RETRIEVAL_DOCUMENT"
                )

                self.vector_store.append({
                    "source": doc["source"],
                    "chunk_id": index + 1,
                    "text": chunk,
                    "embedding": embedding
                })

        return len(self.vector_store)

    # Step 6: Retrieve relevant chunks
    def retrieve(self, query, top_k=3, document=None):

        query_embedding = get_embedding(
            self.client,
            query,
            "RETRIEVAL_QUERY"
        )

        results = []

        for item in self.vector_store:

            if document and item["source"] != document:
                continue

            score = cosine_similarity(
                query_embedding,
                item["embedding"]
            )

            results.append({
                "source": item["source"],
                "chunk_id": item["chunk_id"],
                "text": item["text"],
                "score": round(score, 4)
            })

        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return results[:top_k]

# Step 7: Test the RAG engine
if __name__ == "__main__":

    rag = RAGEngine()

    print("Building vector index...")

    count = rag.build_index()

    print("Total chunks indexed:", count)

    query = input("\nEnter your target job role: ")

    results = rag.retrieve(query, top_k=3)

    print("\nRetrieved Job Descriptions:")

    for result in results:

        print("\nSource:", result["source"])
        print("Chunk ID:", result["chunk_id"])
        print("Similarity:", result["score"])
        print("Content:", result["text"])
        print("-" * 50)