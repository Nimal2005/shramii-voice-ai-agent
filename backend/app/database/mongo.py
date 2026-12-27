from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pymongo import MongoClient
from app.config.settings import settings


class InMemoryMongoFallback:
    def __init__(self):
        self.collections: Dict[str, List[Dict[str, Any]]] = {
            "call_transcripts": [],
            "extracted_customer_details": [],
            "agent_decision_logs": [],
            "rag_escalations": [],
        }

    def insert_one(self, col: str, doc: Dict[str, Any]) -> Dict[str, Any]:
        record = {**doc, "created_at": doc.get("created_at") or datetime.now(timezone.utc).isoformat()}
        self.collections.setdefault(col, []).append(record)
        return record

    def find(self, col: str, query: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        docs = self.collections.get(col, [])
        if not query:
            return list(reversed(docs))
        results = []
        for d in docs:
            match = True
            for k, v in query.items():
                if isinstance(v, dict) and "$in" in v:
                    if d.get(k) not in v["$in"]:
                        match = False
                elif d.get(k) != v:
                    match = False
            if match:
                results.append(d)
        return list(reversed(results))


class MongoStore:
    def __init__(self):
        self._client: Optional[MongoClient] = None
        self._db = None
        self._memory = InMemoryMongoFallback()
        self.connected = False

        if settings.mongodb_uri:
            try:
                self._client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=1500)
                self._client.admin.command("ping")
                self._db = self._client[settings.mongodb_db]
                self.connected = True
            except Exception:
                self.connected = False

    def insert_document(self, collection: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        doc = {**payload, "timestamp": datetime.now(timezone.utc).isoformat()}
        if self.connected and self._db is not None:
            res = self._db[collection].insert_one(doc)
            doc["_id"] = str(res.inserted_id)
            return doc
        return self._memory.insert_one(collection, doc)

    def get_documents(self, collection: str, query: Optional[Dict[str, Any]] = None, limit: int = 100) -> List[Dict[str, Any]]:
        if self.connected and self._db is not None:
            cursor = self._db[collection].find(query or {}).sort("timestamp", -1).limit(limit)
            out = []
            for item in cursor:
                item["_id"] = str(item["_id"])
                out.append(item)
            return out
        return self._memory.find(collection, query)[:limit]

    def find_human_intervention_cases(self) -> List[Dict[str, Any]]:
        query = {"$or": [{"requires_human": True}, {"decision": {"$in": ["HUMAN_HANDOFF", "URGENT", "DO_NOT_CALL"]}}]}
        if self.connected and self._db is not None:
            cursor = self._db["agent_decision_logs"].find(query).sort("timestamp", -1)
            out = []
            for item in cursor:
                item["_id"] = str(item["_id"])
                out.append(item)
            return out
        docs = self._memory.find("agent_decision_logs")
        return [
            d for d in docs
            if d.get("requires_human") is True or d.get("decision") in {"HUMAN_HANDOFF", "URGENT", "DO_NOT_CALL"}
        ]


mongo_store = MongoStore()
