import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.models.job import SiteMaterialsUpdate
from app.routers import jobs


def test_assigned_technician_saves_planning_sheet_only(monkeypatch):
    collection = SimpleNamespace(find_one=AsyncMock(return_value={"status": "complete", "assigned_staff_id": "T1"}),
                                 update_one=AsyncMock(return_value=SimpleNamespace(matched_count=1)))
    monkeypatch.setattr(jobs, "get_db", lambda: SimpleNamespace(jobs=collection))
    payload = SiteMaterialsUpdate(revision=0, items=[{"name": " CAT6 ", "quantity": 42.5, "unit": "m"}])
    result = asyncio.run(jobs.save_site_materials("J1", payload, {"role": "technician", "staff_id": "T1", "full_name": "Tech"}))
    assert result["items"][0]["name"] == "CAT6"
    assert result["revision"] == 1
    filters, changes = collection.update_one.call_args.args
    assert filters["site_materials.revision"] is None
    assert changes == {"$set": {"site_materials": result}}


@pytest.mark.parametrize("staff,revision,status", [("T2", 0, 403), ("T1", 0, 409)])
def test_unassigned_or_stale_materials_write_does_not_save(monkeypatch, staff, revision, status):
    collection = SimpleNamespace(find_one=AsyncMock(return_value={"status": "pending", "assigned_staff_id": "T1",
                                                                  "site_materials": {"revision": 1}}), update_one=AsyncMock())
    monkeypatch.setattr(jobs, "get_db", lambda: SimpleNamespace(jobs=collection))
    with pytest.raises(HTTPException) as error:
        asyncio.run(jobs.save_site_materials("J1", SiteMaterialsUpdate(revision=revision, items=[]),
                                            {"role": "technician", "staff_id": staff}))
    assert error.value.status_code == status
    collection.update_one.assert_not_awaited()


@pytest.mark.parametrize("name,quantity", [(" ", 1), ("Cable", 0), ("Cable", -2)])
def test_rejects_invalid_material_lines(name, quantity):
    with pytest.raises(ValidationError):
        SiteMaterialsUpdate(revision=0, items=[{"name": name, "quantity": quantity, "unit": "m"}])
