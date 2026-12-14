import sys, tempfile, os
sys.path.append("src")
from project_io import save_project, load_project

def test_save_load():
    data = {
        "version": "0.1",
        "auto_insert_citation": False,
        "content": "테스트 내용입니다.",
        "citations": [{"id":1,"source":"A"}],
        "sources": [{"source":"A","page":1}]
    }
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "proj.pdhproj")
        save_project(data, path)
        loaded = load_project(path)
        assert loaded["content"] == data["content"]
        assert loaded.get("sources") == data["sources"]
        print("save/load ok")

def test_save_load_with_assets():
    import io
    data = {
        "version": "0.1",
        "auto_insert_citation": True,
        "content": "자산 테스트",
        "citations": [],
        "assets": {"note.txt": b"hello asset"}
    }
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "proj_assets.pdhproj")
        save_project(data, path, include_assets=True)
        loaded = load_project(path)
        assert loaded["content"] == data["content"]
        assets = loaded.get("assets", {})
        assert "note.txt" in assets
        assert assets["note.txt"] == b"hello asset"
        print("save/load with assets ok")

if __name__ == "__main__":
    test_save_load()
    test_save_load_with_assets()

if __name__ == "__main__":
    test_save_load()
