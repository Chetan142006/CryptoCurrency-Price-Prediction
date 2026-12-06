"""Small, explicit application settings loader.

Database and authentication services are not initialised here. This file only
collects the values that later steps need, without hiding configuration inside
module-level environment reads.
"""

from __future__ import annotations

from dataclasses import dataclass
import os

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Configuration needed to start the local web application."""

    environment: str
    api_host: str
    api_port: int
    frontend_origin: str
    database_url: str
    market_data_provider: str
    binance_rest_url: str
    binance_websocket_url: str

    @classmethod
    def from_environment(cls) -> "Settings":
        """Read local settings with safe development defaults."""
        load_dotenv()
        return cls(
            environment=os.getenv("APP_ENV", "development"),
            api_host=os.getenv("API_HOST", "127.0.0.1"),
            api_port=int(os.getenv("API_PORT", "8000")),
            frontend_origin=os.getenv("FRONTEND_ORIGIN", "http://localhost:3000"),
            database_url=os.getenv("DATABASE_URL", ""),
            market_data_provider=os.getenv("MARKET_DATA_PROVIDER", "binance"),
            binance_rest_url=os.getenv("BINANCE_REST_URL", "https://api.binance.com"),
            binance_websocket_url=os.getenv("BINANCE_WEBSOCKET_URL", "wss://stream.binance.com:9443"),
        )
