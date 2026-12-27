from pathlib import Path
from typing import Dict, Any, List


class RepairRAGService:
    def __init__(self):
        base_dir = Path(__file__).resolve().parents[3] / "knowledge_base"
        self.documents: List[Dict[str, str]] = []
        for fname in ("faq.md", "price_list.md"):
            fpath = base_dir / fname
            if fpath.exists():
                content = fpath.read_text(encoding="utf-8")
                for idx, chunk in enumerate(self._split_chunks(content)):
                    self.documents.append({
                        "id": f"{fname}#chunk-{idx}",
                        "source": fname,
                        "content": chunk.strip(),
                    })

    @staticmethod
    def _split_chunks(text: str, chunk_size: int = 380) -> List[str]:
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        chunks, current = [], ""
        for p in paragraphs:
            if len(current) + len(p) + 2 <= chunk_size:
                current = f"{current}\n\n{p}".strip()
            else:
                if current:
                    chunks.append(current)
                current = p
        if current:
            chunks.append(current)
        return chunks

    def list_documents(self) -> List[Dict[str, Any]]:
        return self.documents

    def query(self, question: str) -> Dict[str, Any]:
        q_lower = question.lower()
        # Explicit unknown pricing guard required by Case 7
        if any(term in q_lower for term in ["exact price", "how much will the repair cost", "total cost", "quote for"]):
            if "inspection" not in q_lower and "price list" not in q_lower:
                return {
                    "answer": "I'm sorry, I don't have the exact repair cost available. I'll connect you with our service representative.",
                    "grounded": False,
                    "requires_human": True,
                    "escalation_reason": "Unknown or exact repair cost question outside grounded KB.",
                    "retrieved_chunks": self.documents[:2],
                }

        keywords = [w for w in q_lower.replace("?", "").split() if len(w) > 3]
        scored = []
        for doc in self.documents:
            doc_lower = doc["content"].lower()
            score = sum(1 for kw in keywords if kw in doc_lower)
            scored.append((score, doc))
        scored.sort(key=lambda x: x[0], reverse=True)
        top_chunks = [d for s, d in scored[:3] if s > 0]

        if not top_chunks:
            return {
                "answer": "I'm sorry, I don't have enough information in our knowledge base to answer that safely. I'll connect you with our service representative.",
                "grounded": False,
                "requires_human": True,
                "escalation_reason": "No relevant RAG chunks retrieved.",
                "retrieved_chunks": [],
            }

        return {
            "answer": top_chunks[0]["content"],
            "grounded": True,
            "requires_human": False,
            "escalation_reason": None,
            "retrieved_chunks": top_chunks,
        }


rag_service = RepairRAGService()
