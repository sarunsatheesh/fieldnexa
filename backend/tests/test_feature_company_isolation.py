"""Regression checks for adapting single-company features to FieldNexa."""
import asyncio
from types import SimpleNamespace

from app.mock_database import MockCollection
from app.tenant import TenantDatabase, set_company_id, _current_company_id
from app.utils.field_crypto import ENC_PREFIX


def memory_database():
    names = ['customers', 'staff', 'quotations', 'amc_contracts', 'user_audit', 'job_labour', 'inventory_receipts', 'allowance_payments', 'warranty_service', 'inventory_price_history', 'billing']
    raw = SimpleNamespace(data={name: [] for name in names}, save=lambda: None)
    for name in names:
        setattr(raw, name, MockCollection(raw, name))
    return raw, TenantDatabase(raw)


def test_imported_feature_collections_cannot_read_or_mutate_other_companies():
    async def check():
        raw, db = memory_database()
        for name in ['quotations', 'amc_contracts', 'user_audit', 'job_labour', 'inventory_receipts', 'allowance_payments', 'warranty_service', 'inventory_price_history']:
            collection = getattr(db, name)
            context = set_company_id('company-a')
            try:
                await collection.insert_one({'record': 'a', 'company_id': 'company-b'})
                assert raw.data[name][0]['company_id'] == 'company-a'
                assert await collection.find_one({'company_id': 'company-b'}) is not None
            finally:
                _current_company_id.reset(context)
            context = set_company_id('company-b')
            try:
                assert await collection.find_one({'record': 'a'}) is None
                result = await collection.update_many({'company_id': 'company-a'}, {'$set': {'changed': True}})
                assert result.modified_count == 0
                assert 'changed' not in raw.data[name][0]
            finally:
                _current_company_id.reset(context)
    asyncio.run(check())


def test_new_customer_workflows_encrypt_storage_and_support_existing_lookups():
    async def check():
        raw, db = memory_database()
        context = set_company_id('company-a')
        try:
            await db.customers.insert_one({'customer_id': 'C1', 'customer_name': 'Test Customer',
                'phone_number': '9876543210', 'customer_key': 'customer-key', 'location': 'Test site'})
            assert raw.data['customers'][0]['customer_name'].startswith(ENC_PREFIX)
            assert raw.data['customers'][0]['phone_number'].startswith(ENC_PREFIX)
            customer = await db.customers.find_one({'phone_number': '9876543210'})
            assert customer['customer_name'] == 'Test Customer'
            await db.customers.update_one({'customer_key': 'customer-key'}, {'$set': {'location': 'New site'}})
            rows = await db.customers.find({}).to_list(None)
            assert rows[0]['location'] == 'New site'
            assert raw.data['customers'][0]['location'].startswith(ENC_PREFIX)
        finally:
            _current_company_id.reset(context)
    asyncio.run(check())


def test_aggregation_does_not_accept_foreign_company_override():
    async def check():
        raw, db = memory_database()
        raw.data['billing'] = [{'company_id': 'company-a', 'invoice_amount': 10},
                               {'company_id': 'company-b', 'invoice_amount': 900}]
        context = set_company_id('company-a')
        try:
            rows = await db.billing.aggregate([{'$match': {'company_id': 'company-b'}},
                {'$group': {'_id': None, 'total': {'$sum': '$invoice_amount'}}}]).to_list(None)
            assert not rows
        finally:
            _current_company_id.reset(context)
    asyncio.run(check())

def test_company_complaint_tracking(client):
    data = {"company_code": "default", "customer_name": "Test Customer",
            "phone_number": "9876543210", "complaint": "Service request", "location": "Shop"}
    result = client.post("/public/complaints", json=data)
    assert result.status_code == 200, result.text
    path = "/public/track/" + result.json()["job_id"]
    assert client.post(path, json={"phone_number": "9876543211"}).status_code == 404
    tracked = client.post(path, json={"phone_number": data["phone_number"]})
    assert tracked.status_code == 200
    assert "customer_name" not in tracked.json()
