import pytest
from app.utils.timezone import today_ist_str

@pytest.fixture()
def super_admin_token(client):
    res = client.post(
        "/auth/login",
        json={"username": "superadmin", "password": "supersecure", "platform": "web"},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_company_registration_and_isolation(client, super_admin_token):
    # 1. Register Company A
    reg_a = {
        "company_name": "Company A",
        "company_code": "comp-a",
        "email": "admin@compa.com",
        "phone": "9998887771",
        "admin_password": "password123",
        "admin_full_name": "Admin A"
    }
    res = client.post("/auth/register", json=reg_a)
    assert res.status_code == 200, res.text
    token_a = res.json()["access_token"]
    company_id_a = res.json()["user"]["company_id"]
    assert company_id_a is not None

    # 2. Register Company B
    reg_b = {
        "company_name": "Company B",
        "company_code": "comp-b",
        "email": "admin@compb.com",
        "phone": "9998887772",
        "admin_password": "password123",
        "admin_full_name": "Admin B"
    }
    res = client.post("/auth/register", json=reg_b)
    assert res.status_code == 200, res.text
    token_b = res.json()["access_token"]
    company_id_b = res.json()["user"]["company_id"]
    assert company_id_b is not None
    assert company_id_a != company_id_b

    # 3. Create a customer as Company A
    headers_a = {"Authorization": f"Bearer {token_a}"}
    cust_a = {
        "customer_name": "Cust A",
        "phone_number": "1111111111",
        "location": "Loc A",
        "site_type": "Office"
    }
    # Wait, the customer schema might require specific fields or jobs creation triggers it. Let's create a job as Company A
    job_a = {
        "customer_name": "Cust A",
        "phone_number": "1111111111",
        "location": "Loc A",
        "site_type": "Office",
        "work_type": "installation",
        "complaint": "Issue A",
        "priority": "medium",
        "scheduled_date": today_ist_str()
    }
    res = client.post("/jobs/", json=job_a, headers=headers_a)
    assert res.status_code == 200, res.text
    job_id_a = res.json()["job_id"]

    # 4. List jobs as Company B, verify we don't see Job A
    headers_b = {"Authorization": f"Bearer {token_b}"}
    res = client.get("/jobs/", headers=headers_b)
    assert res.status_code == 200, res.text
    job_ids = [j["job_id"] for j in res.json()]
    assert job_id_a not in job_ids

    # 5. List jobs as Company A, verify we DO see Job A
    res = client.get("/jobs/", headers=headers_a)
    assert res.status_code == 200, res.text
    job_ids = [j["job_id"] for j in res.json()]
    assert job_id_a in job_ids


def test_technician_limits(client):
    # Register Company
    reg = {
        "company_name": "Limit Company",
        "company_code": "limit-comp",
        "email": "admin@limit.com",
        "phone": "9998887773",
        "admin_password": "password123",
        "admin_full_name": "Admin Limit"
    }
    res = client.post("/auth/register", json=reg)
    assert res.status_code == 200
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Add technician 1
    tech1 = {
        "username": "tech1@limit.com",
        "password": "password123",
        "role": "technician",
        "full_name": "Tech One",
        "phone": "9000000001"
    }
    res = client.post("/users/", json=tech1, headers=headers)
    assert res.status_code == 200, res.text

    # Add technician 2
    tech2 = {
        "username": "tech2@limit.com",
        "password": "password123",
        "role": "technician",
        "full_name": "Tech Two",
        "phone": "9000000002"
    }
    res = client.post("/users/", json=tech2, headers=headers)
    assert res.status_code == 200, res.text

    # Add technician 3 (should fail as max_technicians = 2 on trial)
    tech3 = {
        "username": "tech3@limit.com",
        "password": "password123",
        "role": "technician",
        "full_name": "Tech Three",
        "phone": "9000000003"
    }
    res = client.post("/users/", json=tech3, headers=headers)
    assert res.status_code == 400
    assert "limit" in res.json()["detail"].lower()


def test_trial_expiration(client, super_admin_token):
    # Register Company
    reg = {
        "company_name": "Trial Company",
        "company_code": "trial-comp",
        "email": "admin@trial.com",
        "phone": "9998887774",
        "admin_password": "password123",
        "admin_full_name": "Admin Trial"
    }
    res = client.post("/auth/register", json=reg)
    assert res.status_code == 200
    token = res.json()["access_token"]
    company_id = res.json()["user"]["company_id"]
    headers = {"Authorization": f"Bearer {token}"}

    # Verify we can create a job
    job = {
        "customer_name": "Cust T",
        "phone_number": "1111111112",
        "location": "Loc T",
        "work_type": "installation",
        "priority": "medium",
        "scheduled_date": today_ist_str()
    }
    res = client.post("/jobs/", json=job, headers=headers)
    assert res.status_code == 200

    # Expire company trial via super admin
    headers_sa = {"Authorization": f"Bearer {super_admin_token}"}
    res = client.post(
        f"/super-admin/companies/{company_id}/limits",
        json={"trial_end_date": "2020-01-01"},
        headers=headers_sa
    )
    assert res.status_code == 200

    # Try creating job again, should fail with trial expired
    res = client.post("/jobs/", json=job, headers=headers)
    assert res.status_code == 403
    assert "expired" in res.json()["detail"].lower()


def test_super_admin_controls(client, super_admin_token):
    # Verify non-super-admin cannot access super admin route
    reg = {
        "company_name": "Normal Company",
        "company_code": "normal-comp",
        "email": "admin@normal.com",
        "phone": "9998887775",
        "admin_password": "password123",
        "admin_full_name": "Admin Normal"
    }
    res = client.post("/auth/register", json=reg)
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.get("/super-admin/companies", headers=headers)
    assert res.status_code == 403

    # Super admin accesses list
    headers_sa = {"Authorization": f"Bearer {super_admin_token}"}
    res = client.get("/super-admin/companies", headers=headers_sa)
    assert res.status_code == 200
    assert len(res.json()) >= 1

    # Super admin gets dashboard metrics
    res = client.get("/super-admin/dashboard", headers=headers_sa)
    assert res.status_code == 200
    assert "total_companies" in res.json()


def test_super_admin_enhancements(client, super_admin_token):
    headers_sa = {"Authorization": f"Bearer {super_admin_token}"}
    
    # 1. Register a test company
    reg = {
        "company_name": "Enhance Company",
        "company_code": "enhance-comp",
        "email": "admin@enhance.com",
        "phone": "9998887779",
        "admin_password": "password123",
        "admin_full_name": "Admin Enhance"
    }
    res = client.post("/auth/register", json=reg)
    assert res.status_code == 200
    company_id = res.json()["user"]["company_id"]
    
    # 2. Test Get Company Details
    res = client.get(f"/super-admin/companies/{company_id}", headers=headers_sa)
    assert res.status_code == 200
    details = res.json()
    assert details["company"]["company_name"] == "Enhance Company"
    assert details["usage"]["total_technicians"] == 0
    assert details["activity"]["last_login"] is not None
    
    # 3. Test Impersonation
    res = client.post(f"/super-admin/companies/{company_id}/impersonate", headers=headers_sa)
    assert res.status_code == 200
    imp_token = res.json()["access_token"]
    
    # Verify impersonation token works and scopes context to company
    headers_imp = {"Authorization": f"Bearer {imp_token}"}
    res = client.get("/auth/me", headers=headers_imp)
    assert res.status_code == 200
    me = res.json()
    assert me["role"] == "admin"
    assert me["company_id"] == company_id
    assert me["is_impersonating"] is True
    
    # 4. Test Quick Trial Extension (+7 days)
    res = client.post(f"/super-admin/companies/{company_id}/extend-trial", json={"days": 7}, headers=headers_sa)
    assert res.status_code == 200
    new_end_date = res.json()["trial_end_date"]
    assert new_end_date is not None
    
    # 5. Test Audit Logs search
    res = client.get("/super-admin/audit-logs", headers=headers_sa)
    assert res.status_code == 200
    logs = res.json()
    actions = [l["action"] for l in logs]
    assert "admin_login_as_company" in actions
    assert "trial_extended" in actions
    
    # 6. Test CSV Export routes
    res = client.get(f"/super-admin/export/companies?token={super_admin_token}")
    assert res.status_code == 200
    assert "companies_report.csv" in res.headers["Content-Disposition"]

