import contextvars
from copy import deepcopy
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
    "allowance_payments", "job_labour", "inventory_receipts", "warranty_service",
    "lookups"
    , "amc_contracts", "quotations", "user_audit", "inventory_price_history"
}


class DecryptedCursor:
    """Keep encrypted storage transparent to company-scoped application code."""
    def __init__(self, cursor, fields):
        self.cursor, self.fields = cursor, fields

    def sort(self, *args, **kwargs):
        self.cursor = self.cursor.sort(*args, **kwargs)
        return self

    def skip(self, count):
        self.cursor = self.cursor.skip(count)
        return self

    def limit(self, count):
        self.cursor = self.cursor.limit(count)
        return self

    async def to_list(self, length=None):
        from .utils.field_crypto import decrypt_fields
        return [decrypt_fields(row, self.fields) for row in await self.cursor.to_list(length)]

    def __aiter__(self):
        return self

    async def __anext__(self):
        from .utils.field_crypto import decrypt_fields
        return decrypt_fields(await self.cursor.__anext__(), self.fields)

class TenantCollection:
    def __init__(self, collection, name: str):
        self._collection = collection
        self.name = name

    @property
    def encrypted_fields(self):
        from .utils.encryption_migration import STAFF_ENCRYPTED_FIELDS, CUSTOMER_ENCRYPTED_FIELDS
        return STAFF_ENCRYPTED_FIELDS if self.name == 'staff' else CUSTOMER_ENCRYPTED_FIELDS if self.name == 'customers' else set()

    def _read(self, document):
        from .utils.field_crypto import decrypt_fields
        return decrypt_fields(document, self.encrypted_fields) if document is not None else None

    def _write(self, document):
        from .utils.field_crypto import decrypt_fields, encrypt_fields, hash_lookup
        document = dict(document)
        if self.name == 'customers':
            plain = decrypt_fields(document, self.encrypted_fields)
            for field, lookup in [('phone_number', 'phone_lookup_hash'), ('customer_key', 'customer_key_lookup_hash')]:
                if field in plain:
                    document[lookup] = hash_lookup(plain[field])
        return encrypt_fields(document, self.encrypted_fields)

    def _update(self, update):
        update = deepcopy(update)
        for operator in ('$set', '$setOnInsert'):
            if operator in update:
                update[operator] = self._write(update[operator])
        return update

    def _inject_query(self, query: Any) -> Any:
        if self.name == 'customers' and isinstance(query, dict):
            from .utils.field_crypto import hash_lookup
            query = dict(query)
            for field, lookup in [('phone_number', 'phone_lookup_hash'), ('customer_key', 'customer_key_lookup_hash')]:
                if isinstance(query.get(field), str):
                    value = query.pop(field)
                    query.setdefault("$and", []).append({"$or": [{lookup: hash_lookup(value)}, {field: value}]})
        if self.name not in ISOLATED_COLLECTIONS:
            return query
        company_id = get_company_id()
        if not company_id:
            return query
        if query is None:
            query = {}
        if isinstance(query, dict):
            # The request tenant is authoritative; never trust a caller-supplied company_id.
            query = {**query, "company_id": company_id}
        return query

    def _inject_doc(self, doc: Any) -> Any:
        if self.name not in ISOLATED_COLLECTIONS:
            return doc
        company_id = get_company_id()
        if not company_id:
            return doc
        if isinstance(doc, dict):
            doc = {**doc, "company_id": company_id}
        return doc

    async def find_one(self, query=None, *args, **kwargs):
        query = self._inject_query(query)
        return self._read(await self._collection.find_one(query, *args, **kwargs))

    def find(self, query=None, *args, **kwargs):
        query = self._inject_query(query)
        cursor = self._collection.find(query, *args, **kwargs)
        return DecryptedCursor(cursor, self.encrypted_fields) if self.encrypted_fields else cursor

    async def insert_one(self, document, *args, **kwargs):
        document = self._write(self._inject_doc(document))
        return await self._collection.insert_one(document, *args, **kwargs)

    async def insert_many(self, documents, *args, **kwargs):
        documents = [self._write(self._inject_doc(doc)) for doc in documents]
        return await self._collection.insert_many(documents, *args, **kwargs)

    async def update_one(self, query, update, *args, **kwargs):
        query = self._inject_query(query)
        return await self._collection.update_one(query, self._update(update), *args, **kwargs)

    async def update_many(self, query, update, *args, **kwargs):
        query = self._inject_query(query)
        return await self._collection.update_many(query, self._update(update), *args, **kwargs)

    async def find_one_and_update(self, query, update, *args, **kwargs):
        query = self._inject_query(query)
        return self._read(await self._collection.find_one_and_update(query, self._update(update), *args, **kwargs))

    async def replace_one(self, query, replacement, *args, **kwargs):
        return await self._collection.replace_one(self._inject_query(query), self._write(self._inject_doc(replacement)), *args, **kwargs)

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
        pipeline = deepcopy(pipeline)
        if self.name in ISOLATED_COLLECTIONS:
            company_id = get_company_id()
            if company_id:
                # Prepend or merge a match stage with company_id to the aggregation pipeline
                pipeline = [{"$match": {"company_id": company_id}}] + list(pipeline)
        return self._collection.aggregate(pipeline, *args, **kwargs)

    def __getattr__(self, name):
        return getattr(self._collection, name)


class TenantDatabase:
    def __init__(self, db):
        self._db = db

    def __getattr__(self, name):
        if name in {'client', 'name', 'command'}:
            return getattr(self._db, name)
        coll = getattr(self._db, name)
        # Avoid double wrapping if it's already a TenantCollection
        if isinstance(coll, TenantCollection):
            return coll
        return TenantCollection(coll, name)
