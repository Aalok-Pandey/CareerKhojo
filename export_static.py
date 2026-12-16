"""Build an optional static site. No requests to a production server."""
from pathlib import Path
import shutil
import tempfile

from app import app, public_paths, BASE


def build(destination):
    destination = Path(destination)
    old = app.config.get('STATIC_EXPORT', False)
    try:
        app.config['STATIC_EXPORT'] = True
        with app.test_request_context():
            pages = list(public_paths())
        client = app.test_client()
        for route in [*pages, '/sitemap.xml', '/robots.txt']:
            response = client.get(route)
            if response.status_code != 200:
                raise RuntimeError(f'Could not build {route}')
            path = destination / route.lstrip('/')
            if route in pages:
                path = path / 'index.html'
            path.parent.mkdir(parents=True, exist_ok=True)
            if route in pages:
                html = response.text
                for target in pages:
                    if target != '/':
                        html = html.replace(f'href="{target}"', f'href="{target}/"')
                path.write_text(html, encoding='utf-8')
            else:
                path.write_bytes(response.data)
        shutil.copytree(BASE / 'static', destination / 'static', dirs_exist_ok=True)
        print(f'Generated {len(pages)} public pages.')
    finally:
        app.config['STATIC_EXPORT'] = old


if __name__ == '__main__':
    output = BASE / 'dist'
    if output.exists() and not (output / '.careerkhojo-build').is_file():
        raise SystemExit('Choose an empty output location by moving the existing dist directory.')
    with tempfile.TemporaryDirectory(dir=BASE) as tmp:
        stage = Path(tmp) / 'site'
        build(stage)
        (stage / '.careerkhojo-build').touch()
        if output.exists():
            shutil.rmtree(output)
        stage.rename(output)
