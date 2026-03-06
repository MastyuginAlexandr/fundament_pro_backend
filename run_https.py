import os
import ssl
from pathlib import Path
from wsgiref.simple_server import make_server

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "fundament_pro_backend.settings")

from django.contrib.staticfiles.handlers import StaticFilesHandler  # noqa: E402
from django.core.wsgi import get_wsgi_application  # noqa: E402


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    cert_file = Path(
        os.getenv("CERT_FILE", str(base_dir.parent / "certs" / "localhost.pem"))
    )
    key_file = Path(
        os.getenv("CERT_KEY", str(base_dir.parent / "certs" / "localhost-key.pem"))
    )

    if not cert_file.exists() or not key_file.exists():
        raise FileNotFoundError(
            "Certificates not found. Generate them with mkcert in ../certs."
        )

    app = StaticFilesHandler(get_wsgi_application())
    server = make_server("0.0.0.0", 8000, app)

    ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ssl_context.load_cert_chain(certfile=cert_file, keyfile=key_file)
    server.socket = ssl_context.wrap_socket(server.socket, server_side=True)

    print("Django HTTPS server is running on https://localhost:8000")
    server.serve_forever()


if __name__ == "__main__":
    main()
