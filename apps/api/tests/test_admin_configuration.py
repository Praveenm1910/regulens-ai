from __future__ import annotations

from sqlalchemy import select

from app.models import AuditLog, ConfigurationEntry, Notification
from app.models.enums import CitationStatus
from app.services import ConfigurationService, NotificationService


def test_admin_settings_load_with_masked_secrets(client, token):
    response = client.get("/api/v1/admin/settings", headers=token("admin"))
    assert response.status_code == 200
    body = response.json()
    assert len(body["sections"]) == 15
    section_ids = {section["id"] for section in body["sections"]}
    assert {
        "general", "users", "sources", "ai", "documents", "rules", "risk", "findings", "review",
        "policies", "actions", "notifications", "audit", "integrations", "reports",
    } <= section_ids
    secrets = [
        entry
        for section in body["sections"]
        for entry in section["entries"]
        if entry["sensitive"]
    ]
    assert secrets
    assert all(entry["masked"] is True for entry in secrets)
    assert all(entry["configured"] is False for entry in secrets)
    assert "password_hash" not in response.text.lower()
    assert "DemoPass123!" not in response.text


def test_setting_versions_are_admin_only_and_track_updates(client, token):
    viewer = token("viewer")
    assert client.get("/api/v1/admin/settings/versions", headers=viewer).status_code == 403

    admin = token("admin")
    before = client.get("/api/v1/admin/settings/versions", headers=admin)
    assert before.status_code == 200
    previous = next(item for item in before.json() if item["key"] == "application_name")
    assert previous["version"] >= 1

    changed = client.put(
        "/api/v1/admin/settings/general/application_name",
        headers=admin,
        json={"value": "Versioned Console"},
    )
    assert changed.status_code == 200
    after = client.get("/api/v1/admin/settings/versions", headers=admin)
    current = next(item for item in after.json() if item["key"] == "application_name")
    assert current["version"] == previous["version"] + 1
    assert current["updated_by"] == "Admin User"


def test_non_admin_cannot_read_or_change_settings(client, token):
    viewer = token("viewer")
    assert client.get("/api/v1/admin/settings", headers=viewer).status_code == 403
    assert client.put(
        "/api/v1/admin/settings/general/application_name",
        headers=viewer,
        json={"value": "Unauthorized"},
    ).status_code == 403


def test_configuration_updates_persist_and_are_audited(client, db, token):
    admin = token("admin")
    response = client.put(
        "/api/v1/admin/settings/general/application_name",
        headers=admin,
        json={"value": "ReguLens Test Console", "reason": "automated test"},
    )
    assert response.status_code == 200
    assert response.json()["value"] == "ReguLens Test Console"
    assert ConfigurationService(db).value("general.application_name") == "ReguLens Test Console"
    assert client.get("/").json()["name"] == "ReguLens Test Console"

    history = client.get(
        "/api/v1/admin/settings/history",
        headers=admin,
        params={"section": "general", "key": "application_name"},
    )
    assert history.status_code == 200
    assert history.json()[0]["old_value"] == "ReguLens AI"
    audit = db.scalars(
        select(AuditLog).where(AuditLog.entity_type == "ConfigurationEntry")
    ).all()
    assert any(entry.action == "CONFIGURATION_UPDATED" for entry in audit)

    reset = client.post(
        "/api/v1/admin/settings/general/application_name/reset",
        headers=admin,
        json={"reason": "restore"},
    )
    assert reset.status_code == 200
    assert reset.json()["value"] == "ReguLens AI"


def test_configuration_validation_and_secret_protection(client, token):
    admin = token("admin")
    invalid = client.post(
        "/api/v1/admin/settings/validate",
        headers=admin,
        params={"section": "sources", "key": "max_upload_mb"},
        json={"value": 500},
    )
    assert invalid.status_code == 200
    assert invalid.json()["valid"] is False
    rejected = client.put(
        "/api/v1/admin/settings/sources/max_upload_mb",
        headers=admin,
        json={"value": 500},
    )
    assert rejected.status_code == 422
    secret = client.put(
        "/api/v1/admin/settings/integrations/api_key",
        headers=admin,
        json={"value": "super-secret-value"},
    )
    assert secret.status_code == 422
    assert "super-secret-value" not in client.get("/api/v1/admin/settings", headers=admin).text


def test_profile_update_persists_and_security_fields_are_immutable(client, token):
    officer = token("officer")
    payload = {
        "name": "Aarav Updated",
        "first_name": "Aarav",
        "last_name": "Updated",
        "email": "aarav.updated@regulens.demo",
        "phone": "+91 98765 43210",
        "job_title": "Senior Compliance Officer",
        "department": "Compliance",
        "organization": "ReguLens Demo",
        "avatar_url": None,
        "timezone": "Asia/Kolkata",
        "preferred_language": "en-GB",
        "role": "ADMIN",
        "is_active": False,
    }
    response = client.patch("/api/v1/profile/me", headers=officer, json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Aarav Updated"
    assert body["role"] == "COMPLIANCE_OFFICER"
    assert body["is_active"] is True
    me = client.get("/api/v1/auth/me", headers=officer)
    assert me.status_code == 200
    assert me.json()["phone"] == "+91 98765 43210"
    reloaded = client.post(
        "/api/v1/auth/login",
        json={"email": "aarav.updated@regulens.demo", "password": "DemoPass123!"},
    )
    assert reloaded.status_code == 200
    assert reloaded.json()["user"]["name"] == "Aarav Updated"

    bad_phone = client.patch(
        "/api/v1/profile/me", headers=officer, json={**payload, "phone": "not-a-phone"}
    )
    assert bad_phone.status_code == 422
    bad_email = client.patch(
        "/api/v1/profile/me", headers=officer, json={**payload, "email": "invalid-email"}
    )
    assert bad_email.status_code == 422

    password = client.post(
        "/api/v1/profile/change-password",
        headers=officer,
        json={"current_password": "wrong-password", "new_password": "AnotherDemoPass123!"},
    )
    assert password.status_code == 401
    password = client.post(
        "/api/v1/profile/change-password",
        headers=officer,
        json={"current_password": "DemoPass123!", "new_password": "AnotherDemoPass123!"},
    )
    assert password.status_code == 200


def test_only_admin_manages_user_access(client, users, token):
    viewer = token("viewer")
    response = client.patch(
        f"/api/v1/admin/users/{users['viewer'].id}/access",
        headers=viewer,
        json={"role": "ADMIN"},
    )
    assert response.status_code == 403
    admin = token("admin")
    response = client.patch(
        f"/api/v1/admin/users/{users['viewer'].id}/access",
        headers=admin,
        json={"role": "CONTROL_OWNER"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "CONTROL_OWNER"


def test_configuration_changes_affect_behaviour(client, db, sample_finding, token):
    admin = token("admin")
    officer = token("officer")
    sample_finding.citation_status = CitationStatus.CITATION_UNVERIFIED
    db.commit()

    blocked = client.post(f"/api/v1/reviews/{sample_finding.id}/approve", headers=officer, json={})
    assert blocked.status_code == 409
    updated = client.put(
        "/api/v1/admin/settings/findings/require_verified_citations",
        headers=admin,
        json={"value": False},
    )
    assert updated.status_code == 200
    allowed = client.post(f"/api/v1/reviews/{sample_finding.id}/approve", headers=officer, json={})
    assert allowed.status_code == 200

    queue_setting = client.put(
        "/api/v1/admin/settings/review/max_items",
        headers=admin,
        json={"value": 1},
    )
    assert queue_setting.status_code == 200
    queue = client.get("/api/v1/dashboard/review-queue", headers=officer)
    assert queue.status_code == 200
    assert len(queue.json()) <= 1

    events = client.put(
        "/api/v1/admin/settings/notifications/events",
        headers=admin,
        json={"value": ["CONFIG_CHANGED"]},
    )
    assert events.status_code == 200
    service = NotificationService(db)
    assert service.emit("REVIEW_DECIDED", [sample_finding.id], "test", "test") == 0
    enabled = client.put(
        "/api/v1/admin/settings/notifications/events",
        headers=admin,
        json={"value": ["REVIEW_DECIDED", "CONFIG_CHANGED"]},
    )
    assert enabled.status_code == 200
    assert service.emit("REVIEW_DECIDED", [sample_finding.id], "test", "test") == 1
    assert db.scalar(select(Notification).where(Notification.event == "REVIEW_DECIDED")) is not None


def test_configuration_entries_are_created_once(client, db, token):
    client.get("/api/v1/admin/settings", headers=token("admin"))
    before = len(db.scalars(select(ConfigurationEntry)).all())
    client.get("/api/v1/admin/settings", headers=token("admin"))
    assert len(db.scalars(select(ConfigurationEntry)).all()) == before
