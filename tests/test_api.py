import json
from io import BytesIO
from http.server import ThreadingHTTPServer
from pathlib import Path
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import zipfile

import pytest

from christctf_room2.api import create_handler
from christctf_room2.build import PLAYER_FILES

PRIVATE_FLAG = "CHRISTCTF" + "{" + "ROUTE" + "}"


@pytest.fixture
def api_server(tmp_path: Path):
    archive_path = tmp_path / "player.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        for name in PLAYER_FILES:
            archive.writestr(name, b"player artifact" if name == "archive_07" else b"briefing")

    handler = create_handler(archive_path, PRIVATE_FLAG, "https://frontend.example")
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def _submit(base_url: str, payload: bytes, content_type: str = "application/json"):
    request = Request(
        f"{base_url}/api/submit",
        data=payload,
        headers={"Content-Type": content_type},
        method="POST",
    )
    with urlopen(request) as response:
        return response.status, json.loads(response.read())


def test_health_and_metadata_endpoints_expose_public_information_only(api_server: str) -> None:
    with urlopen(f"{api_server}/api/health") as response:
        health = json.loads(response.read())
        assert response.status == 200
    assert health == {"status": "ok"}

    with urlopen(f"{api_server}/api/metadata") as response:
        metadata = json.loads(response.read())
        assert response.status == 200
    assert metadata["id"] == "christctf-room2"
    assert metadata["title"] == "Aster-9: The Last Packet"
    assert metadata["submissionFormat"] == "CHRISTCTF{...}"
    serialized_metadata = json.dumps(metadata)
    assert PRIVATE_FLAG not in serialized_metadata
    assert "answer_key" not in serialized_metadata


def test_package_api_serves_only_zip_and_exact_origin_cors(api_server: str) -> None:
    request = Request(
        f"{api_server}/api/package",
        headers={"Origin": "https://frontend.example"},
    )
    with urlopen(request) as response:
        package = response.read()
        assert response.headers["Content-Type"] == "application/zip"
        assert response.headers["Access-Control-Allow-Origin"] == "https://frontend.example"

    assert package.startswith(b"PK")
    assert PRIVATE_FLAG.encode() not in package
    with zipfile.ZipFile(BytesIO(package)) as archive:
        assert set(archive.namelist()) == set(PLAYER_FILES)

    preflight = Request(
        f"{api_server}/api/submit",
        headers={
            "Origin": "https://frontend.example",
            "Access-Control-Request-Method": "POST",
        },
        method="OPTIONS",
    )
    with urlopen(preflight) as response:
        assert response.status == 204
        assert response.headers["Access-Control-Allow-Origin"] == "https://frontend.example"
        assert "POST" in response.headers["Access-Control-Allow-Methods"]


def test_handler_rejects_archive_with_private_flag(tmp_path: Path) -> None:
    archive_path = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        for name in PLAYER_FILES:
            data = b"briefing"
            if name == "README.txt":
                data = PRIVATE_FLAG.encode()
            archive.writestr(name, data)
    with pytest.raises(ValueError, match="flag-shaped"):
        create_handler(archive_path, PRIVATE_FLAG)


def test_submission_api_accepts_only_matching_flag_without_echoing_it(api_server: str) -> None:
    status, success = _submit(
        api_server,
        json.dumps({"flag": PRIVATE_FLAG}).encode(),
    )
    assert status == 200
    assert success["correct"] is True
    assert "final transfer was deliberate" in success["message"]
    assert PRIVATE_FLAG not in json.dumps(success)

    status, failure = _submit(
        api_server,
        json.dumps({"flag": "CHRISTCTF" + "{" + "WRONG" + "}"}).encode(),
    )
    assert status == 200
    assert failure["correct"] is False
    assert PRIVATE_FLAG not in json.dumps(failure)

    _, malformed_flag = _submit(
        api_server,
        json.dumps({"flag": "not-a-flag-☃"}).encode(),
    )
    assert malformed_flag["correct"] is False
    assert PRIVATE_FLAG not in json.dumps(malformed_flag)


def test_submission_api_rejects_malformed_requests(api_server: str) -> None:
    with pytest.raises(HTTPError) as malformed:
        _submit(api_server, b"{")
    assert malformed.value.code == 400

    with pytest.raises(HTTPError) as media_type:
        _submit(api_server, b'{"flag":"x"}', "text/plain")
    assert media_type.value.code == 415
