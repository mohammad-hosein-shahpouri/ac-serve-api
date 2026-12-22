from ray import serve

from config import get_settings
from deployments import entrypoint

def main() -> None:
    """Start Ray Serve locally and block on the Qwen deployment."""
    settings = get_settings()
    serve.start(http_options={"host": settings.host, "port": settings.port})
    serve.run(entrypoint, blocking=True)

if __name__ == "__main__":
    main()
