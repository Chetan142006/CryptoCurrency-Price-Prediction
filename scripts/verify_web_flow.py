"""Exercise the local API using a clearly labelled disposable test account."""
import secrets
import requests


def main():
    base = "http://localhost:8000"
    session = requests.Session()
    email = f"step12-test-{secrets.token_hex(8)}@example.invalid"
    credentials = {"email": email, "password": secrets.token_urlsafe(24)}
    def check(method, path, **kwargs):
        response = session.request(method, base + path, timeout=120, **kwargs)
        if not response.ok:
            raise RuntimeError(f"{path}: HTTP {response.status_code}: {response.text}")
        return response.json()
    check("POST", "/api/auth/register", json={"name": "Step 12 test", **credentials})
    print("Registered test account", flush=True)
    check("POST", "/api/auth/login", json=credentials)
    print("Login successful", flush=True)
    candles = check("GET", "/api/market/candles/BTCUSDT?limit=10")
    if not candles:
        raise RuntimeError("No market candles returned")
    print(f"Market data: {len(candles)} candles", flush=True)
    prediction = check("POST", "/api/predictions/forecast", json={"target":"BTCUSDT", "partner":"ETHUSDT", "horizon":1, "model":"single"})
    history = check("GET", "/api/predictions/history")
    if not any(row["id"] == prediction["id"] for row in history):
        raise RuntimeError("Created forecast missing from history")
    print("Forecast present in prediction history", flush=True)
    check("POST", "/api/auth/logout")
    if session.get(base + "/api/auth/me", timeout=10).status_code != 401:
        raise RuntimeError("Session still active after logout")
    print("Logout and session revocation verified", flush=True)


if __name__ == "__main__":
    main()
