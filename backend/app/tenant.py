import contextvars
from typing import Optional, List, Dict, Any

# Context variable to hold the active company_id for the current request context
_current_company_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "current_company_id", default=None
)

def get_company_id() -> Optional[str]:
    try:
        return _current_company_id.get()
    except LookupError:
        return None

def set_company_id(company_id: Optional[str]):
    return _current_company_id.set(company_id)

# Set of collections that must be isolated per tenant
ISOLATED_COLLECTIONS = {
    "users",
    "staff",
    "customers",
    "jobs",
    "daily_updates",
    "attendance",
    "attendance_allowances",
    "billing",
    "inventory",
    "inventory_transactions",
    "job_inventory_usage",
    "notifications",
    "push_tokens",
    "leaves",
    "tasks",
    "lookups"
}

class TenantCollection:
    def __init__(self, collection, name: str):
        self._collection = collection
        self.name = name

    def _inject_query(self, query: Any) -> Any:
        if self.name not in ISOLATED_COLLECTIONS:
            return query
        company_id = get_company_id()
        if not company_id:
            return query
        if query is None:
            query = {}
        if isinstance(query, dict):
            if "company_id" not in query:
                # Merge company_id into the query filter
                query = {"company_id": company_id, **query}
        return query

    def _inject_doc(self, doc: Any) -> Any:
        if self.name not in ISOLATED_COLLECTIONS:
            return doc
        company_id = get_company_id()
        if not company_id:
            return doc
        if isinstance(doc, dict):
            if "company_id" not in doc:
                doc["company_id"] = company_id
        return doc

    async def find_one(self, query=None, *args, **kwargs):
        query = self._inject_query(query)
        return await self._collection.find_one(query, *args, **kwargs)

    def find(self, query=None, *args, **kwargs):
        query = self._inject_query(query)
        return self._collection.find(query, *args, **kwargs)

    async def insert_one(self, document, *args, **kwargs):
        document = self._inject_doc(document)
        return await self._collection.insert_one(document, *args, **kwargs)

    async def insert_many(self, documents, *args, **kwargs):
        documents = [self._inject_doc(doc) for doc in documents]
        return await self._collection.insert_many(documents, *args, **kwargs)

    async def update_one(self, query, update, *args, **kwargs):
        query = self._inject_query(query)
        return await self._collection.update_one(query, update, *args, **kwargs)

    async def update_many(self, query, update, *args, **kwargs):
        query = self._inject_query(query)
        return await self._collection.update_many(query, update, *args, **kwargs)

    async def find_one_and_update(self, query, update, *args, **kwargs):
        query = self._inject_query(query)
        return await self._collection.find_one_and_update(query, update, *args, **kwargs)

    async def delete_one(self, query, *args, **kwargs):
        query = self._inject_query(query)
        return await self._collection.delete_one(query, *args, **kwargs)

    async def delete_many(self, query, *args, **kwargs):
        query = self._inject_query(query)
        return await self._collection.delete_many(query, *args, **kwargs)

    async def count_documents(self, query=None, *args, **kwargs):
        query = self._inject_query(query)
        return await self._collection.count_documents(query, *args, **kwargs)

    def aggregate(self, pipeline, *args, **kwargs):
        if self.name in ISOLATED_COLLECTIONS:
            company_id = get_company_id()
            if company_id:
                # Prepend or merge a match stage with company_id to the aggregation pipeline
                if pipeline and isinstance(pipeline, list) and isinstance(pipeline[0], dict) and "$match" in pipeline[0]:
                    match_stage = pipeline[0]["$match"]
                    if isinstance(match_stage, dict) and "company_id" not in match_stage:
                        pipeline[0]["$match"] = {"company_id": company_id, **match_stage}
                else:
                    pipeline = [{"$match": {"company_id": company_id}}] + list(pipeline)
        return self._collection.aggregate(pipeline, *args, **kwargs)

    def __getattr__(self, name):
        return getattr(self._collection, name)


class TenantDatabase:
    def __init__(self, db):
        self._db = db

    def __getattr__(self, name):
        coll = getattr(self._db, name)
        # Avoid double wrapping if it's already a TenantCollection
        if isinstance(coll, TenantCollection):
            return coll
        return TenantCollection(coll, name)
