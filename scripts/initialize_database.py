"""Create all initial tables and seed supported assets.

Run after setting DATABASE_URL in .env or the shell environment.
"""

from backend.app.core.settings import Settings
from backend.app.db.models import Base
from backend.app.db.seed import seed_supported_assets
from backend.app.db.session import create_database_engine, create_session_factory


def main() -> None:
    settings = Settings.from_environment()
    engine = create_database_engine(settings.database_url)
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    with session_factory() as session:
        seed_supported_assets(session)
    print("Database tables created and BTC, ETH, BNB seed assets are ready.")


if __name__ == "__main__":
    main()
