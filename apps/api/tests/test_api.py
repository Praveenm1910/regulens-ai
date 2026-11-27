from __future__ import annotations


def test_health_reports_mock_provider(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["llm_provider"] == "mock"


def test_dashboard_summary_is_database_backed(client, token, sample_finding):
    response = client.get("/api/v1/dashboard/summary", headers=token("officer"))
    assert response.status_code == 200
    body = response.json()
    assert body["total_documents"] == 1
    assert body["total_obligations"] == 1
    assert body["open_findings"] == 1
    assert body["pending_approvals"] == 1
    assert body["critical_findings"] == 0


def test_all_dashboard_endpoints_return_persisted_data(client, token, sample_finding):
    paths = (
        "/api/v1/dashboard/summary",
        "/api/v1/dashboard/severity-distribution",
        "/api/v1/dashboard/compliance-status",
        "/api/v1/dashboard/regulator-summary",
        "/api/v1/dashboard/upcoming-deadlines",
        "/api/v1/dashboard/recent-activity",
        "/api/v1/dashboard/review-queue",
    )
    for path in paths:
        response = client.get(path, headers=token("officer"))
        assert response.status_code == 200, f"{path}: {response.text}"


def test_finding_detail_includes_citations_reviews_and_actions(client, token, sample_finding):
    response = client.get(f"/api/v1/findings/{sample_finding.id}", headers=token("officer"))
    assert response.status_code == 200
    body = response.json()
    assert body["citation_status"] == "VERIFIED"
    assert body["citations"][0]["verified"] is True
    assert body["citations"][0]["exact_source_text"] == body["obligation_text"]
    assert body["reviews"] == []
    assert len(body["actions"]) == 1
    assert "_sa_instance_state" not in body["actions"][0]


def test_list_endpoints_share_pagination_shape(client, token, sample_finding):
    for path in (
        "/api/v1/regulations?page=1&page_size=10",
        "/api/v1/obligations?page=1&page_size=10",
        "/api/v1/findings?page=1&page_size=10",
        "/api/v1/action-plans?page=1&page_size=10",
        "/api/v1/audit-logs?page=1&page_size=10&sort_by=timestamp",
    ):
        response = client.get(path, headers=token("officer"))
        assert response.status_code == 200, f"{path}: {response.text}"
        body = response.json()
        assert {"items", "total", "page", "page_size", "pages"} <= body.keys()


def test_findings_filter_by_citation_status(client, token, sample_finding):
    verified = client.get("/api/v1/findings?citation_status=VERIFIED", headers=token("officer"))
    assert verified.status_code == 200
    assert verified.json()["total"] == 1

    for value in ("CITATION_UNVERIFIED", "UNVERIFIED"):
        response = client.get(f"/api/v1/findings?citation_status={value}", headers=token("officer"))
        assert response.status_code == 200
        assert response.json()["total"] == 0


def test_viewer_sees_aggregate_dashboards_but_not_finding_detail(client, token, sample_finding):
    summary = client.get("/api/v1/dashboard/summary", headers=token("viewer"))
    assert summary.status_code == 200

    detail = client.get(f"/api/v1/findings/{sample_finding.id}", headers=token("viewer"))
    assert detail.status_code == 403
    assert detail.json()["code"] == "FORBIDDEN"


def test_qa_returns_insufficient_evidence_when_no_internal_sources(client, token, sample_finding):
    response = client.post(
        "/api/v1/qa/ask",
        headers=token("officer"),
        json={"question": "What exotic imaginary regulation applies to Mars colonies?"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["insufficient_evidence"] is True
    assert body["citations"] == []
