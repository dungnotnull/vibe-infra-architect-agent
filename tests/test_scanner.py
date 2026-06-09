"""Tests for the scanner layer."""

import tempfile
from pathlib import Path

from vibe_infra.scanner.composer import ScannerComposer
from vibe_infra.scanner.python import PythonScanner
from vibe_infra.scanner.javascript import JavaScriptScanner


def test_python_scanner_can_scan():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "requirements.txt").write_text("flask==3.0\n")
        (root / "pyproject.toml").write_text('[project]\nname = "test"\n')
        scanner = PythonScanner(root)
        assert scanner.can_scan() is True


def test_python_scanner_detects_frameworks():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "requirements.txt").write_text("fastapi==0.110.0\nuvicorn==0.29\n")
        (root / "pyproject.toml").write_text('[project]\nname = "test-api"\n')
        scanner = PythonScanner(root)
        bp = scanner.scan()
        assert bp.runtime is not None
        assert bp.runtime.language == "python"
        assert any(f.name == "fastapi" for f in bp.frameworks)


def test_python_scanner_detects_databases():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "requirements.txt").write_text("psycopg2-binary==2.9\nredis==5.0\n")
        scanner = PythonScanner(root)
        bp = scanner.scan()
        engines = [db.engine for db in bp.databases]
        assert "postgresql" in engines
        assert "redis" in engines


def test_js_scanner_can_scan():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "package.json").write_text('{"name": "test", "dependencies": {"express": "^4.18"}}')
        scanner = JavaScriptScanner(root)
        assert scanner.can_scan() is True


def test_js_scanner_detects_frameworks():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "package.json").write_text('{"name": "test", "dependencies": {"next": "^14.0"}}')
        scanner = JavaScriptScanner(root)
        bp = scanner.scan()
        assert any(f.name == "next" for f in bp.frameworks)


def test_composer_returns_blueprint():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "requirements.txt").write_text("flask==3.0\n")
        composer = ScannerComposer(root)
        bp = composer.scan()
        assert bp.project_name is not None
        assert bp.scan_path == str(root)
