"""Frontend-independent HTTP API for the player package and flag submission."""

import argparse
from io import BytesIO
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import os
from pathlib import Path
import re
import sys
import zipfile

from .build import PLAYER_FILES

MAX_REQUEST_BYTES = 4096
_FLAG_PATTERN = re.compile(r"CHRISTCTF\{[A-Z]{3,25}\}\Z")
_API_PATHS = {
    "/api/health",
    "/api/metadata",
    "/api/package",
    "/api/submit",
}
PUBLIC_METADATA = {
    "id": "christctf-room2",
    "title": "Aster-9: The Last Packet",
    "category": "Digital Forensics",
    "difficulty": "Intermediate",
    "estimatedMinutes": {"minimum": 30, "maximum": 60},
    "description": (
        "Investigate an incomplete archive recovered after the Aster-9 "
        "satellite-monitoring station stopped transmitting."
    ),
    "submissionFormat": "CHRISTCTF{...}",
}


def validate_flag(flag: str) -> None:
    if not isinstance(flag, str) or not _FLAG_PATTERN.fullmatch(flag):
        raise ValueError("Flag must use CHRISTCTF{...} with 3 to 25 uppercase letters")


def create_handler(
    archive_path: Path,
    canonical_flag: str,
    cors_origin: str | None = None,
) -> type[BaseHTTPRequestHandler]:
    """Create an API handler bound to private validation data and a release ZIP."""
    validate_flag(canonical_flag)
    archive_path = archive_path.expanduser().resolve()
    if not archive_path.is_file():
        raise FileNotFoundError(f"Player archive does not exist: {archive_path}")
    package_bytes = archive_path.read_bytes()
    try:
        with zipfile.ZipFile(BytesIO(package_bytes)) as archive:
            names = archive.namelist()
            if len(names) != len(PLAYER_FILES) or set(names) != set(PLAYER_FILES):
                raise ValueError("Player archive does not match the release allowlist")
            for name in names:
                if _FLAG_PATTERN.search(archive.read(name).decode("latin-1")):
                    raise ValueError("Player archive contains flag-shaped content")
    except zipfile.BadZipFile as exc:
        raise ValueError("Player archive is not a valid ZIP file") from exc
    if cors_origin and not re.fullmatch(r"https?://[^/]+", cors_origin):
        raise ValueError("CORS origin must be a single HTTP(S) origin without a path")

    class ChallengeHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, payload: dict, body: bytes | None = None) -> None:
            data = body if body is not None else json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self._cors_headers()
            self.end_headers()
            self.wfile.write(data)

        def _cors_headers(self) -> None:
            if cors_origin and self.headers.get("Origin") == cors_origin:
                self.send_header("Access-Control-Allow-Origin", cors_origin)
                self.send_header("Vary", "Origin")

        def do_OPTIONS(self) -> None:
            if self.path not in _API_PATHS:
                self._send_json(404, {"error": "not_found"})
                return
            self.send_response(204)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Allow", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self._cors_headers()
            self.end_headers()

        def do_GET(self) -> None:
            if self.path == "/api/health":
                self._send_json(200, {"status": "ok"})
                return
            if self.path == "/api/metadata":
                self._send_json(200, PUBLIC_METADATA)
                return
            if self.path != "/api/package":
                self._send_json(404, {"error": "not_found"})
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", 'attachment; filename="christctf-room2.zip"')
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(package_bytes)))
            self._cors_headers()
            self.end_headers()
            self.wfile.write(package_bytes)

        def do_POST(self) -> None:
            if self.path != "/api/submit":
                self._send_json(404, {"error": "not_found"})
                return
            if self.headers.get_content_type() != "application/json":
                self._send_json(415, {"error": "application_json_required"})
                return
            try:
                content_length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                self._send_json(400, {"error": "invalid_content_length"})
                return
            if content_length < 0:
                self._send_json(400, {"error": "invalid_content_length"})
                return
            if content_length > MAX_REQUEST_BYTES:
                self._send_json(413, {"error": "request_too_large"})
                return
            try:
                request = json.loads(self.rfile.read(content_length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(400, {"error": "invalid_json"})
                return
            if not isinstance(request, dict) or not isinstance(request.get("flag"), str):
                self._send_json(400, {"error": "flag_required"})
                return
            submitted_flag = request["flag"]
            correct = bool(_FLAG_PATTERN.fullmatch(submitted_flag)) and hmac.compare_digest(
                submitted_flag,
                canonical_flag,
            )
            self._send_json(
                200,
                {
                    "correct": correct,
                    "message": (
                        "Investigation complete: the final transfer was deliberate, "
                        "and the shutdown report omits the station's last communication."
                        if correct
                        else "That is not the recovered message."
                    ),
                },
            )

        def log_message(self, format: str, *args: object) -> None:
            sys.stderr.write(f"{self.address_string()} - {format % args}\n")

    return ChallengeHandler


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Serve the Room 2 player API")
    parser.add_argument(
        "--archive",
        type=Path,
        default=os.environ.get("CHRISTCTF_ROOM2_ARCHIVE", "dist/christctf-room2.zip"),
        help="built player ZIP",
    )
    parser.add_argument("--host", default="127.0.0.1", help="bind interface")
    parser.add_argument("--port", type=int, default=8080, help="listen port")
    parser.add_argument(
        "--cors-origin",
        default=os.environ.get("CHRISTCTF_CORS_ORIGIN"),
        help="optional separately hosted frontend origin",
    )
    args = parser.parse_args(argv)
    canonical_flag = os.environ.get("CHRISTCTF_FLAG")
    if canonical_flag is None:
        parser.error("set CHRISTCTF_FLAG through a private environment or secret manager")
    try:
        handler = create_handler(args.archive, canonical_flag, args.cors_origin)
        server = ThreadingHTTPServer((args.host, args.port), handler)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Room 2 API listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
