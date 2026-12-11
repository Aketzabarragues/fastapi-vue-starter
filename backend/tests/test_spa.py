"""Tests del montaje de la SPA: traversal, assets, fallback y rutas `/api` inexistentes."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import _mount_spa

CONTENIDO_INDEX = "<html>spa-index</html>"
CONTENIDO_SECRETO = "TOP-SECRET"
CONTENIDO_ASSET = "console.log('app');"


def _construir_cliente(tmp_path: Path) -> TestClient:
    """Monta la SPA sobre `tmp_path/static` y deja un secreto fuera del directorio."""
    static_dir = tmp_path / "static"
    static_dir.mkdir()
    (static_dir / "index.html").write_text(CONTENIDO_INDEX, encoding="utf-8")
    assets_dir = static_dir / "assets"
    assets_dir.mkdir()
    (assets_dir / "app.js").write_text(CONTENIDO_ASSET, encoding="utf-8")
    (tmp_path / "secreto.txt").write_text(CONTENIDO_SECRETO, encoding="utf-8")

    app = FastAPI()
    _mount_spa(app, static_dir)
    return TestClient(app)


def test_traversal_no_revela_fichero_externo(tmp_path: Path) -> None:
    client = _construir_cliente(tmp_path)
    secreto_absoluto = tmp_path / "secreto.txt"
    # httpx normaliza los segmentos `..` sin codificar, así que la traversal viaja codificada.
    rutas = [
        "/..%2fsecreto.txt",
        "/%2e%2e/secreto.txt",
        "/..%2f..%2f..%2f..%2f..%2f..%2f..%2fetc%2fhostname",
        "/%2e%2e/%2e%2e/%2e%2e/etc/passwd",
        "/etc/passwd",
        f"/{secreto_absoluto}",
    ]
    for ruta in rutas:
        response = client.get(ruta)
        assert response.status_code == 200, f"{ruta}: status {response.status_code}"
        assert response.text == CONTENIDO_INDEX, f"{ruta}: filtró contenido externo"
        assert CONTENIDO_SECRETO not in response.text


def test_asset_legitimo_se_sirve(tmp_path: Path) -> None:
    client = _construir_cliente(tmp_path)
    response = client.get("/assets/app.js")
    assert response.status_code == 200
    assert response.text == CONTENIDO_ASSET


def test_api_inexistente_devuelve_404_json(tmp_path: Path) -> None:
    client = _construir_cliente(tmp_path)
    for ruta in ["/api", "/api/cualquier-cosa", "/api/v1/no-existe"]:
        response = client.get(ruta)
        assert response.status_code == 404, f"{ruta}: status {response.status_code}"
        assert "application/json" in response.headers["content-type"]
        assert response.json() == {"detail": "No encontrado"}
        assert CONTENIDO_INDEX not in response.text


def test_ruta_del_router_devuelve_index(tmp_path: Path) -> None:
    client = _construir_cliente(tmp_path)
    response = client.get("/users")
    assert response.status_code == 200
    assert response.text == CONTENIDO_INDEX


def test_raiz_devuelve_index(tmp_path: Path) -> None:
    client = _construir_cliente(tmp_path)
    response = client.get("/")
    assert response.status_code == 200
    assert response.text == CONTENIDO_INDEX