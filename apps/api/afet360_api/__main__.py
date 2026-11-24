import asyncio
import sys

import uvicorn
from pydantic import ValidationError

from .config import get_settings
from .logging_setup import configure_logging
from .main import create_app


def main() -> None:
    try:
        settings = get_settings()
    except (ValidationError, ValueError):
        sys.exit("Invalid AFET360 configuration. Check the environment settings.")
    configure_logging(settings.log_level)
    config = uvicorn.Config(
        create_app(settings), host=settings.api_host, port=settings.api_port,
        access_log=False, log_config=None, server_header=False,
    )
    server = uvicorn.Server(config)
    # psycopg async does not support the Windows Proactor loop.
    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    asyncio.run(server.serve(), loop_factory=loop_factory)
    if not server.started:
        sys.exit("AFET360 API failed to start.")


if __name__ == "__main__":
    main()
