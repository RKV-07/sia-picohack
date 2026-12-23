"""Every URL in the assets map must be fetchable from the service that made it."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from sia_service.stage4 import AssetCache, prepare_assets
from sia_service.stage4.routes import router


class Fake:
    def generate_prop(self, slug):
        return b"glb:" + slug.encode()

    def synthesize(self, text, voice):
        return b"mp3:" + text.encode()


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SIA_ASSET_CACHE_DIR", str(tmp_path / "assets"))
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_returned_urls_serve_the_generated_bytes(client, scene):
    scene["stations"][0]["prop"] = "tripo:Brass_Lift"
    assets = prepare_assets(scene, Fake(), Fake(), base_url="http://testserver")
    assert len(assets) == 5
    glb = client.get(assets["tripo:Brass_Lift"])
    assert glb.content == b"glb:brass_lift"
    assert glb.headers["content-type"] == "model/gltf-binary"
    for i, station in enumerate(scene["stations"]):
        clip = client.get(assets[f"audio:{i}"])
        assert clip.content == b"mp3:" + station["say"].encode()
        assert clip.headers["content-type"] == "audio/mpeg"


@pytest.mark.parametrize("path", [
    "/assets/props/nope.glb",
    "/assets/audio/nope.mp3",
    "/assets/props/..%2Fsecret.glb",
    "/assets/props/%2e%2e%2fsecret.glb",
    "/assets/audio/..%5Csecret.mp3",
])
def test_unknown_or_unsafe_paths_are_404(client, path):
    root = AssetCache.from_env().root
    root.mkdir(parents=True)
    (root / "secret.glb").write_bytes(b"secret")
    (root / "secret.mp3").write_bytes(b"secret")
    assert client.get(path).status_code == 404
