import pytest
import httpx

BASE_URL = "http://127.0.0.1:8000"

@pytest.fixture(scope="session")
def client():
    # follow_redirects=False allows us to catch 302/303 redirects safely
    return httpx.Client(base_url=BASE_URL, follow_redirects=False)

class TestInputValidation:
    def test_large_integer_crash(self, client):
        """S-02: App should NOT crash (500) on huge integers. Should return 404 or 422."""
        res = client.get("/products/999999999999999999999999999999999999")
        assert res.status_code != 500, f"VULNERABILITY: App crashed with {res.status_code} on large integers. DoS vector still exists!"  # nosec B101
        
    def test_boolean_in_path(self, client):
        """S-02: App should NOT crash (500) on boolean strings."""
        res = client.get("/products/false")
        assert res.status_code != 500, f"VULNERABILITY: App crashed with {res.status_code} on invalid type."  # nosec B101
