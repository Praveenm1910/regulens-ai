from __future__ import annotations

from app.models import ActionItem, User
from app.models.enums import ActionStatus, CitationStatus, ReviewStatus


def test_login_and_current_user(client, token, users):
    headers = token("officer")
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "officer@regulens.demo"
    assert body["role"] == "COMPLIANCE_OFFICER"


def test_login_returns_token_and_user(client, users):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "officer@regulens.demo", "password": "DemoPass123!"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["expires_in"] > 0
    assert body["user"]["email"] == "officer@regulens.demo"
    assert body["user"]["role"] == "COMPLIANCE_OFFICER"


def test_login_rejects_bad_password(client, users):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "officer@regulens.demo", "password": "wrong-password"},
    )
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


def test_protected_endpoint_requires_token(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_viewer_cannot_register_admin(client, token):
    response = client.post(
        "/api/v1/auth/register",
        headers=token("viewer"),
        json={
            "name": "Rogue User",
            "email": "rogue@regulens.demo",
            "password": "DemoPass123!",
            "role": "ADMIN",
        },
    )
    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


def test_officer_can_register_viewer(client, token, db):
    response = client.post(
        "/api/v1/auth/register",
        headers=token("officer"),
        json={
            "name": "New Viewer",
            "email": "new.viewer@regulens.demo",
            "password": "DemoPass123!",
            "role": "VIEWER",
        },
    )
    assert response.status_code == 201
    assert db.query(User).filter(User.email == "new.viewer@regulens.demo").one().role.value == "VIEWER"


def test_viewer_cannot_approve_finding(client, token, sample_finding):
    response = client.post(
        f"/api/v1/reviews/{sample_finding.id}/approve",
        headers=token("viewer"),
        json={"comments": "Should be forbidden"},
    )
    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


def test_officer_approval_requires_verified_citation(client, token, db, sample_finding):
    sample_finding.citation_status = CitationStatus.CITATION_UNVERIFIED
    db.commit()
    response = client.post(
        f"/api/v1/reviews/{sample_finding.id}/approve",
        headers=token("officer"),
        json={"comments": "Citation is not verified"},
    )
    assert response.status_code == 409
    assert response.json()["code"] == "CITATION_UNVERIFIED"


def test_officer_approval_approves_finding_and_actions(client, token, db, sample_finding):
    response = client.post(
        f"/api/v1/reviews/{sample_finding.id}/approve",
        headers=token("officer"),
        json={"comments": "Verified against the stored clause."},
    )
    assert response.status_code == 200
    assert response.json()["decision"] == "APPROVED"
    assert response.json()["reviewer_name"]

    db.refresh(sample_finding)
    assert sample_finding.review_status == ReviewStatus.APPROVED
    action = db.query(ActionItem).one()
    assert action.status == ActionStatus.APPROVED
    assert action.approved_by_id is not None

    history = client.get(f"/api/v1/reviews/{sample_finding.id}/history", headers=token("officer"))
    assert history.status_code == 200
    assert history.json()[0]["decision"] == "APPROVED"


def test_rejection_requires_reason(client, token, sample_finding):
    response = client.post(
        f"/api/v1/reviews/{sample_finding.id}/reject",
        headers=token("officer"),
        json={},
    )
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_finding_count_is_read_only_for_viewer(client, token, sample_finding):
    response = client.patch(
        f"/api/v1/findings/{sample_finding.id}",
        headers=token("viewer"),
        json={"severity": "CRITICAL", "reason": "unauthorised change"},
    )
    # Finding patches are available to reviewers only; viewers must not mutate AI drafts.
    assert response.status_code in {403, 422}
    if response.status_code == 403:
        assert response.json()["code"] == "FORBIDDEN"
