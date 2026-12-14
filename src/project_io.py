import json
import zipfile
from pathlib import Path
from datetime import datetime

def save_project(project_data: dict, path: str, include_assets: bool = False):
    p = Path(path)
    # Prepare a JSON-serializable copy for metadata storage
    proj_copy = {k: v for k, v in project_data.items() if k != "assets"}
    meta = {
        "version": project_data.get("version", "0.1"),
        "created_at": datetime.utcnow().isoformat() + "Z",
        "auto_insert_citation": project_data.get("auto_insert_citation", True),
        "tts_settings": project_data.get("tts_settings", {}),
    }
    full_data = {
        "meta": meta,
        "project": proj_copy
    }
    with zipfile.ZipFile(p, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('project.json', json.dumps(full_data, ensure_ascii=False, indent=2))
        content = project_data.get('content', '')
        z.writestr('content.txt', content)
        # sources
        sources = project_data.get('sources', [])
        if sources:
            z.writestr('sources/sources.json', json.dumps(sources, ensure_ascii=False, indent=2))
        # assets
        if include_assets and 'assets' in project_data and isinstance(project_data['assets'], dict):
            for name, data in project_data['assets'].items():
                # data can be bytes or str path
                if isinstance(data, (bytes, bytearray)):
                    z.writestr(f'assets/{name}', data)
                else:
                    # assume path to file
                    try:
                        with open(data, 'rb') as f:
                            z.writestr(f'assets/{name}', f.read())
                    except Exception:
                        pass

def load_project(path: str) -> dict:
    p = Path(path)
    assets_dir = {}
    with zipfile.ZipFile(p, 'r') as z:
        full_data = json.loads(z.read('project.json').decode('utf-8'))
        project = full_data.get('project', {})
        content = z.read('content.txt').decode('utf-8')
        project['content'] = content
        # load sources if present
        try:
            sources = json.loads(z.read('sources/sources.json').decode('utf-8'))
            project['sources'] = sources
        except KeyError:
            pass
        # load assets if present
        asset_names = [n for n in z.namelist() if n.startswith('assets/')]
        if asset_names:
            assets_dir = {}
            for name in asset_names:
                data = z.read(name)
                assets_dir[name.split('assets/',1)[1]] = data
            project['assets'] = assets_dir
        project['_meta'] = full_data.get('meta', {})
    return project
