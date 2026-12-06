from backend.app.core.settings import Settings


def test_settings_use_safe_local_defaults(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("API_PORT", raising=False)
    monkeypatch.delenv("MARKET_DATA_PROVIDER", raising=False)

    settings = Settings.from_environment()

    assert settings.environment == "development"
    assert settings.api_port == 8000
    assert settings.market_data_provider == "binance"


def test_settings_read_environment_overrides(monkeypatch):
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("API_PORT", "8123")
    monkeypatch.setenv("FRONTEND_ORIGIN", "http://localhost:3001")

    settings = Settings.from_environment()

    assert settings.environment == "test"
    assert settings.api_port == 8123
    assert settings.frontend_origin == "http://localhost:3001"
