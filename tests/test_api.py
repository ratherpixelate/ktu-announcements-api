from fastapi.testclient import TestClient
from datetime import datetime, timezone, date
from app.main import app
from app import cache
from app.models import Announcement, Attachment

client = TestClient(app)

def test_root_endpoint():
    cache.state["announcements"] = []
    cache.state["last_error"] = None
    response = client.get("/")
    assert response.status_code == 200
    assert "KTU Announcements API" in response.text
    assert "Camoufox" in response.text
    assert 'href="/health"' in response.text
    assert "status-badge" in response.text
    assert "Warming up" in response.text

    # Test with cached items
    ann = Announcement(
        id="123",
        title="Notice",
        date=date(2026, 5, 10),
        is_new=False,
        attachments=[],
        schemes=[],
        scraped_at=datetime.now(timezone.utc)
    )
    cache.state["announcements"] = [ann]
    res_cached = client.get("/")
    assert res_cached.status_code == 200
    assert "Live • 1 items" in res_cached.text
    assert "status-healthy" in res_cached.text

def test_favicon_endpoint():
    response = client.get("/favicon.ico")
    assert response.status_code == 204

def test_health_check():
    cache.state["announcements"] = []
    cache.state["last_updated"] = datetime.now(timezone.utc)
    cache.state["x_token"] = "sample_test_token_12345"
    cache.state["last_error"] = None

    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers.get("cache-control") == "public, max-age=60"
    data = response.json()
    assert data["status"] == "online"
    assert data["has_token"] is True
    assert "token_preview" not in data

def test_get_announcements_empty():
    cache.state["announcements"] = []
    cache.state["last_updated"] = None
    response = client.get("/announcements")
    assert response.status_code == 200
    assert response.headers.get("cache-control") == "public, max-age=300"
    data = response.json()
    assert data["success"] is True
    assert data["count"] == 0
    assert data["last_updated"] is None
    assert data["data"] == []

def test_get_announcements_with_data_and_filters():
    ann1 = Announcement(
        id="101",
        title="Exam schedule",
        description_text="Details for 2019 scheme",
        date=date(2026, 5, 10),
        is_new=True,
        attachments=[],
        schemes=["2019"],
        scraped_at=datetime.now(timezone.utc)
    )
    ann2 = Announcement(
        id="102",
        title="General circular",
        description_text="General information",
        date=date(2026, 5, 11),
        is_new=False,
        attachments=[],
        schemes=["General"],
        scraped_at=datetime.now(timezone.utc)
    )
    cache.state["announcements"] = [ann1, ann2]

    # Test limit filter
    res = client.get("/announcements?limit=1")
    assert res.status_code == 200
    assert len(res.json()["data"]) == 1

    # Test new_only filter
    res = client.get("/announcements?new_only=true")
    assert res.status_code == 200
    assert len(res.json()["data"]) == 1
    assert res.json()["data"][0]["id"] == "101"

    # Test scheme filter (includes General)
    res = client.get("/announcements?scheme=2019")
    assert res.status_code == 200
    assert len(res.json()["data"]) == 2

    # Test scheme filter with unmatched scheme (only General matches)
    res_none = client.get("/announcements?scheme=9999")
    assert res_none.status_code == 200
    assert len(res_none.json()["data"]) == 1
    assert res_none.json()["data"][0]["id"] == "102"

def test_get_announcements_degree_general_and_sort_filters():
    a_btech = Announcement(
        id="201",
        title="B.Tech S5 Timetable (2024 Scheme)",
        date=date(2026, 11, 13),
        is_new=False,
        attachments=[],
        schemes=["2024"],
        degrees=["B.Tech"],
        scraped_at=datetime.now(timezone.utc),
    )
    a_bca = Announcement(
        id="202",
        title="BCA Honours S1 Exam",
        date=date(2026, 12, 5),
        is_new=False,
        attachments=[],
        schemes=["2024"],
        degrees=["BCA"],
        scraped_at=datetime.now(timezone.utc),
    )
    a_ug = Announcement(
        id="203",
        title="UG programmes - Revised Examination Calendar",
        date=date(2026, 11, 16),
        is_new=False,
        attachments=[],
        schemes=["General"],
        degrees=["UG"],
        scraped_at=datetime.now(timezone.utc),
    )
    a_mca_int = Announcement(
        id="204",
        title="MCA Integrated S6 (2020 Scheme)",
        date=date(2026, 12, 5),
        is_new=False,
        attachments=[],
        schemes=["2020"],
        degrees=["MCA Integrated"],
        scraped_at=datetime.now(timezone.utc),
    )
    a_gen = Announcement(
        id="205",
        title="Staff Recruitment Notice",
        date=date(2026, 10, 14),
        is_new=True,
        attachments=[],
        schemes=["General"],
        degrees=["General"],
        scraped_at=datetime.now(timezone.utc),
    )
    cache.state["announcements"] = [a_btech, a_bca, a_ug, a_mca_int, a_gen]

    # ?degree=btech includes B.Tech + UG + General by default (excludes BCA and MCA Integrated)
    res_btech = client.get("/announcements?degree=btech")
    assert [x["id"] for x in res_btech.json()["data"]] == ["201", "203", "205"]

    # ?degree=btech&scheme=2024&include_general=false excludes General staff notice & UG General calendar
    res_strict = client.get("/announcements?degree=btech&scheme=2024&include_general=false")
    assert [x["id"] for x in res_strict.json()["data"]] == ["201"]

    # ?degree=mca matches MCA Integrated when include_general=false
    res_mca = client.get("/announcements?degree=mca&include_general=false")
    assert [x["id"] for x in res_mca.json()["data"]] == ["204"]

    # ?degree=mba excludes UG calendar
    res_mba = client.get("/announcements?degree=mba")
    assert [x["id"] for x in res_mba.json()["data"]] == ["205"]

    # ?sort=date_desc orders newest date first (breaking ties by higher numeric ID)
    res_desc = client.get("/announcements?sort=date_desc")
    assert [x["id"] for x in res_desc.json()["data"]] == ["204", "202", "203", "201", "205"]

    # ?sort=date_asc orders oldest date first
    res_asc = client.get("/announcements?sort=date_asc")
    assert [x["id"] for x in res_asc.json()["data"]] == ["205", "201", "203", "202", "204"]

def test_get_single_announcement():
    ann = Announcement(
        id="999",
        title="Specific Notice",
        date=date(2026, 5, 10),
        is_new=False,
        attachments=[],
        schemes=["General"],
        scraped_at=datetime.now(timezone.utc)
    )
    cache.state["announcements"] = [ann]

    res = client.get("/announcements/999")
    assert res.status_code == 200
    assert res.json()["id"] == "999"

    res_404 = client.get("/announcements/000")
    assert res_404.status_code == 404

def test_sync_endpoint_unauthorized():
    res = client.post("/api/sync", json={"announcements": []}, headers={"X-Sync-Secret": "wrong"})
    assert res.status_code == 403

def test_sync_endpoint_success(monkeypatch):
    monkeypatch.setenv("SYNC_SECRET", "super_secret_123")
    payload = {
        "announcements": [
            {
                "id": "777",
                "title": "Synced Notice",
                "date": "2026-05-12",
                "is_new": True,
                "attachments": [],
                "schemes": ["2019"],
                "scraped_at": "2026-05-12T10:00:00Z"
            }
        ],
        "x_token": "token_abc"
    }
    res = client.post("/api/sync", json=payload, headers={"X-Sync-Secret": "super_secret_123"})
    assert res.status_code == 200
    assert res.json()["status"] == "success"
    assert res.json()["synced_items"] == 1
    assert cache.state["x_token"] == "token_abc"
    assert len(cache.state["announcements"]) == 1
    assert cache.state["announcements"][0].id == "777"

def test_sync_and_download_cached_attachment(monkeypatch):
    import base64
    monkeypatch.setenv("SYNC_SECRET", "super_secret_123")
    sample_pdf = b"%PDF-1.4 sample pdf content for testing"
    payload = {
        "announcements": [
            {
                "id": "888",
                "title": "Notice With Attachment",
                "date": "2026-05-15",
                "is_new": True,
                "attachments": [
                    {
                        "name": "Exam Schedule",
                        "encrypt_id": "test_enc_123"
                    }
                ],
                "schemes": [],
                "scraped_at": "2026-05-15T10:00:00Z"
            }
        ],
        "x_token": "token_xyz",
        "cached_attachments": [
            {
                "encrypt_id": "test_enc_123",
                "filename": "Exam Schedule.pdf",
                "content_b64": base64.b64encode(sample_pdf).decode("ascii")
            }
        ]
    }
    res = client.post("/api/sync", json=payload, headers={"X-Sync-Secret": "super_secret_123"})
    assert res.status_code == 200
    assert res.json()["cached_attachments"] == 1

    # Verify download serves directly from cache without 502 or external calls
    dl_res = client.get("/download/test_enc_123")
    assert dl_res.status_code == 200
    assert dl_res.content == sample_pdf
    assert dl_res.headers["content-type"] == "application/pdf"
    assert dl_res.headers.get("cache-control") == "public, max-age=86400"
    assert 'filename="Exam Schedule.pdf"' in dl_res.headers["content-disposition"]

def test_sync_merges_and_prunes_attachments(monkeypatch):
    import base64
    monkeypatch.setenv("SYNC_SECRET", "super_secret_123")
    cache.state["attachments"] = {}

    # Sync first attachment
    p1 = {
        "announcements": [],
        "cached_attachments": [
            {"encrypt_id": "id_1", "filename": "doc1.pdf", "content_b64": base64.b64encode(b"%PDF-doc1").decode()}
        ]
    }
    client.post("/api/sync", json=p1, headers={"X-Sync-Secret": "super_secret_123"})
    assert "id_1" in cache.state["attachments"]

    # Sync second attachment (should merge, not overwrite)
    p2 = {
        "announcements": [],
        "cached_attachments": [
            {"encrypt_id": "id_2", "filename": "doc2.pdf", "content_b64": base64.b64encode(b"%PDF-doc2").decode()}
        ]
    }
    client.post("/api/sync", json=p2, headers={"X-Sync-Secret": "super_secret_123"})
    assert "id_1" in cache.state["attachments"]
    assert "id_2" in cache.state["attachments"]
    assert len(cache.state["attachments"]) == 2

    # Verify 25-attachment cap
    many_atts = [
        {"encrypt_id": f"cap_id_{i}", "filename": f"f_{i}.pdf", "content_b64": base64.b64encode(b"%PDF").decode()}
        for i in range(30)
    ]
    client.post("/api/sync", json={"announcements": [], "cached_attachments": many_atts}, headers={"X-Sync-Secret": "super_secret_123"})
    assert len(cache.state["attachments"]) == 25


def test_refresh_endpoint_unauthorized(monkeypatch):
    monkeypatch.setenv("SYNC_SECRET", "super_secret_123")
    res = client.get("/refresh")
    assert res.status_code == 200
    assert res.json()["mode"] == "decoupled"
    assert res.json()["auth_required"] is True

def test_refresh_endpoint_cooldown(monkeypatch):
    monkeypatch.setenv("SYNC_SECRET", "super_secret_123")
    # Simulate a dispatch that happened 1 minute ago (within 10-minute cooldown)
    cache.state["last_dispatch"] = datetime.now(timezone.utc)
    res = client.get("/refresh?secret=super_secret_123")
    assert res.status_code == 200
    assert res.json()["status"] == "cooldown"
    assert "cooldown_remaining_seconds" in res.json()
    cache.state["last_dispatch"] = None

def test_attachment_internal_fields_excluded():
    ann = Announcement(
        id="555",
        title="Notice with attachment",
        date=date(2026, 5, 20),
        is_new=False,
        attachments=[
            Attachment(name="Circular", encrypt_id="enc_abc")
        ],
        schemes=[],
        scraped_at=datetime.now(timezone.utc)
    )
    cache.state["announcements"] = [ann]

    res = client.get("/announcements/555")
    assert res.status_code == 200
    att = res.json()["attachments"][0]
    assert att["name"] == "Circular"
    assert att["encrypt_id"] == "enc_abc"
    assert "fetch_url" not in att
    assert "method" not in att

def test_load_seed_data():
    cache.state["announcements"] = []
    cache.state["last_updated"] = None

    cache.load_seed_data()
    assert len(cache.state["announcements"]) > 0
    assert cache.state["last_updated"] is not None

    # Verify seed does not overwrite existing populated cache
    existing_len = len(cache.state["announcements"])
    cache.state["announcements"] = [
        Announcement(
            id="9999",
            title="Custom Announcement",
            date=date(2026, 1, 1),
            is_new=False,
            attachments=[],
            schemes=[],
            scraped_at=datetime.now(timezone.utc)
        )
    ]
    cache.load_seed_data()
    assert len(cache.state["announcements"]) == 1
    assert cache.state["announcements"][0].id == "9999"

def test_download_uncached_attachment_returns_404():
    # Clear cache to guarantee it is not cached
    cache.state["attachments"] = {}
    cache.state["announcements"] = [
        Announcement(
            id="1234",
            title="Known Announcement",
            date=date(2026, 11, 1),
            is_new=False,
            attachments=[Attachment(name="Circular", encrypt_id="known_enc_id")],
            schemes=[],
            scraped_at=datetime.now(timezone.utc)
        )
    ]

    res = client.get("/download/known_enc_id")
    assert res.status_code == 404
    body = res.json()
    assert body["detail"]["error"] == "Attachment not found in cache"
    assert body["detail"]["announcement"] == "Known Announcement"
    assert "official_portal_url" in body["detail"]

    # Unknown encrypt_id
    res_unknown = client.get("/download/totally_unknown_enc")
    assert res_unknown.status_code == 404
    assert res_unknown.json()["detail"]["announcement"] is None


