import logging
from app.core.config import settings

def setup_logging():
    FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    logging.basicConfig(
        level=logging.DEBUG if settings.debug else logging.INFO,
        format=FORMAT,
    )
    # Silence uvicorn.access in non-debug mode
    if not settings.debug:
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)