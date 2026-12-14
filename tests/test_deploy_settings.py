# FILE: tests/test_deploy_settings.py  (Raju)
# What it does : Checks the settings that matter when the backend is deployed: database address, secret strength, allowed demo-form hosts.
# Run          : python -m pytest tests/test_deploy_settings.py

import os
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("JWT_SECRET", "test-secret-only-for-pytest-1234567890")
os.environ.setdefault("DEMO_MODE", "true")
os.environ.setdefault("NVIDIA_API_KEY", "")
os.environ.setdefault("ELEVENLABS_API_KEY", "")

import functions  # noqa: E402
import main  # noqa: E402

ROOT = Path(__file__).parent.parent


def test_old_postgres_spelling_is_fixed_and_others_are_kept():
    assert functions.normalize_db_url("postgres://u:p@h:5432/d") == "postgresql://u:p@h:5432/d"
    assert functions.normalize_db_url("postgresql://u:p@h/d") == "postgresql://u:p@h/d"
    assert functions.normalize_db_url("sqlite:///x.db") == "sqlite:///x.db"


def import_functions(tmp_path, **env):
    """Start a fresh Python so the settings are read as they would be on a server."""
    settings = {**os.environ, "DATABASE_URL": "sqlite:///%s" % (tmp_path / "t.db").as_posix(), **env}
    return subprocess.run([sys.executable, "-c", "import functions"], cwd=ROOT, env=settings, capture_output=True, text=True)


def test_deployed_backend_refuses_a_weak_or_example_secret(tmp_path):
    for secret in ("short", "replace-with-a-long-random-secret"):
        run = import_functions(tmp_path, DEMO_MODE="false", JWT_SECRET=secret)
        assert run.returncode != 0 and "JWT_SECRET is too weak" in run.stderr


def test_deployed_backend_accepts_a_strong_secret(tmp_path):
    assert import_functions(tmp_path, DEMO_MODE="false", JWT_SECRET="x" * 48).returncode == 0


def test_demo_mode_still_allows_a_short_secret(tmp_path):
    assert import_functions(tmp_path, DEMO_MODE="true", JWT_SECRET="short").returncode == 0


def test_demo_forms_online_are_allowed_only_when_listed(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.delenv("DEMO_FORM_HOSTS", raising=False)
    assert not main.is_government_url("https://my-forms.vercel.app/pension.html")
    monkeypatch.setenv("DEMO_FORM_HOSTS", "my-forms.vercel.app, other.example")
    assert main.is_government_url("https://my-forms.vercel.app/pension.html")
    assert not main.is_government_url("http://my-forms.vercel.app/pension.html")  # https only
    assert not main.is_government_url("https://evil.vercel.app/pension.html")  # only the listed hosts


def test_government_sites_and_localhost_rules_are_unchanged(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    assert main.is_government_url("https://scholarships.gov.in/x")
    assert not main.is_government_url("http://127.0.0.1:8001/pension.html")  # local demo forms need DEMO_MODE=true
    monkeypatch.setenv("DEMO_MODE", "true")
    assert main.is_government_url("http://127.0.0.1:8001/pension.html")
    assert not main.is_government_url("https://example.com")
