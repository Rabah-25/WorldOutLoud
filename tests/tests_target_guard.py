import os
from pathlib import Path

from backend.repositories.supabase_repository import Config


def disposable_config():
    ref = os.environ["SUPABASE_TEST_PROJECT_REF"]
    production = Path("supabase/.temp/project-ref").read_text().strip()
    config = Config.environment()
    if (
        os.getenv("DISPOSABLE_AUTHORIZED") != "true"
        or ref == production
        or config.url != "https://" + ref + ".supabase.co"
    ):
        raise RuntimeError(
            "Explicit authorized separate disposable project required before cloud writes"
        )
    return config
