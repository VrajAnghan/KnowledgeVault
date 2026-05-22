# tests/test_backend_routes.py
import pytest

# ── Health check ────────────────────────────────────────────────
def test_health_check(test_client):
    """GET /api/health should return status: ok and 200 OK."""
    response = test_client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ── Root endpoint ───────────────────────────────────────────────
def test_root_endpoint(test_client):
    """GET / should return the running welcome message and 200 OK."""
    response = test_client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "status" in data
    assert data["status"] == "running"


# ── Upload validation ───────────────────────────────────────────
def test_upload_file_validation(test_client):
    """Uploading an invalid file extension (like .csv or .exe) should return 400 Bad Request."""
    # .csv is not in SUPPORTED_EXTENSIONS
    files = {"file": ("data.csv", b"col1,col2\nval1,val2", "text/csv")}
    response = test_client.post("/api/upload", files=files)
    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["detail"]


# ── Empty question query ────────────────────────────────────────
def test_query_empty_question(test_client):
    """Querying with an empty or whitespace question should return 400 Bad Request."""
    # Test completely empty question
    response = test_client.post("/api/query", json={"question": ""})
    assert response.status_code == 400
    assert "Question cannot be empty" in response.json()["detail"]

    # Test whitespace question
    response = test_client.post("/api/query", json={"question": "    "})
    assert response.status_code == 400
    assert "Question cannot be empty" in response.json()["detail"]


# ── Documents list ──────────────────────────────────────────────
def test_documents_list(test_client, mock_engine):
    """GET /api/documents should return a list of document info matching the schema."""
    response = test_client.get("/api/documents")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    
    # Verify elements match DocumentInfo structure
    if len(data) > 0:
        doc = data[0]
        assert "source" in doc
        assert "chunk_count" in doc
        assert "file_type" in doc
        assert "tags" in doc
        
    # Verify mock_engine's list was called
    mock_engine.get_documents_list.assert_called_once()


# ── Analytics endpoint ──────────────────────────────────────────
def test_analytics_endpoint(test_client, mock_engine):
    """GET /api/analytics should return a valid AnalyticsResponse structure."""
    response = test_client.get("/api/analytics")
    assert response.status_code == 200
    data = response.json()
    
    # Verify elements match AnalyticsResponse structure
    assert "total_queries" in data
    assert "avg_response_s" in data
    assert "context_hit_rate" in data
    assert "top_questions" in data
    assert "queries_by_day" in data
    assert "tab_distribution" in data
    
    assert data["total_queries"] == 10
    assert data["avg_response_s"] == 0.5
    
    # Verify mock_engine's analytics method was called
    mock_engine.get_analytics_summary.assert_called_once()


# ── Auth config endpoint ────────────────────────────────────────
def test_auth_config_endpoint(test_client):
    """GET /api/auth/config should return the active auth status and providers."""
    response = test_client.get("/api/auth/config")
    assert response.status_code == 200
    data = response.json()
    assert "auth_enabled" in data
    assert "providers" in data
    assert isinstance(data["providers"], list)


# ── Sessions database offline fallback ──────────────────────────
def test_sessions_database_offline(test_client):
    """When the DB is offline (get_pool() returns None), /api/sessions/ should still work using in-memory store."""
    from unittest.mock import patch
    with patch("backend.services.db.get_pool", return_value=None):
        # Clear sessions to start fresh
        from backend.services.memory_service import memory_service
        memory_service._sessions.clear()
        memory_service._messages.clear()
        
        # 1. Create a session
        create_resp = test_client.post("/api/sessions/?title=Test Offline Session")
        assert create_resp.status_code == 200
        session_id = create_resp.json()["session_id"]
        assert session_id is not None
        
        # 2. List sessions
        list_resp = test_client.get("/api/sessions/")
        assert list_resp.status_code == 200
        sessions = list_resp.json()["sessions"]
        assert len(sessions) == 1
        assert sessions[0]["title"] == "Test Offline Session"
        assert str(sessions[0]["id"]) == session_id
        
        # 3. Get history (should be empty initially)
        history_resp = test_client.get(f"/api/sessions/{session_id}/history")
        assert history_resp.status_code == 200
        assert history_resp.json()["history"] == []


# ── Credentials Authentication Integration Tests ──────────────────
def test_credentials_registration_and_login_in_memory(test_client):
    """Test registering and logging in with credentials using in-memory fallback."""
    from unittest.mock import patch
    with patch("backend.services.db.get_pool", return_value=None):
        # Ensure we run in auth enabled mode for this test
        from backend.auth.config import auth_settings
        # Temporarily enable auth settings
        auth_settings.AUTH_DISABLED = False
        try:
            # 1. Register a new user
            reg_payload = {
                "email": "testuser@example.com",
                "password": "testpassword123",
                "name": "Test User"
            }
            reg_resp = test_client.post("/api/auth/register", json=reg_payload)
            assert reg_resp.status_code == 200
            user_data = reg_resp.json()
            assert user_data["email"] == "testuser@example.com"
            assert user_data["name"] == "Test User"
            assert user_data["provider"] == "credentials"
            assert "id" in user_data

            # 2. Login with the same credentials
            login_payload = {
                "email": "testuser@example.com",
                "password": "testpassword123"
            }
            login_resp = test_client.post("/api/auth/login/credentials", json=login_payload)
            assert login_resp.status_code == 200
            login_data = login_resp.json()
            assert login_data["email"] == "testuser@example.com"
            assert login_data["name"] == "Test User"
            assert "auth_token" in login_resp.cookies

            # 3. Login with wrong password should fail
            bad_login_payload = {
                "email": "testuser@example.com",
                "password": "wrongpassword"
            }
            bad_resp = test_client.post("/api/auth/login/credentials", json=bad_login_payload)
            assert bad_resp.status_code == 401
        finally:
            # Restore default auth state
            auth_settings.AUTH_DISABLED = True

