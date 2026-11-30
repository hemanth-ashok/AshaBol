import re
from pathlib import Path


ROOT = Path(__file__).parents[1]


def test_confirmed_status_chip_uses_green_colors():
    css = (ROOT / "frontend" / "style.css").read_text(encoding="utf-8")
    rule = re.search(r"\.status\.confirmed\s*\{([^}]*)\}", css)
    assert rule
    assert "color:#17653b" in rule.group(1)
    assert "background:#e5f4e8" in rule.group(1)


def test_stylesheet_keeps_core_layout_and_field_status_styles():
    css = (ROOT / "frontend" / "style.css").read_text(encoding="utf-8")
    for selector in (".voice-panel", ".transcript-card", ".typing-form", ".record-field", ".status.heard", ".status.missing", ".status.check"):
        assert selector in css
    assert re.search(r":root\s*\{[^}]*--teal:", css)
    assert re.search(r"\.record-field\.focused\s*\{[^}]*var\(--teal\)", css)


def test_compose_uses_ashabol_name_and_keeps_port_8000():
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert re.search(r"(?m)^  ashabol:", compose)
    assert not re.search(r"(?m)^\s+container_name:", compose)
    assert '"8000:8000"' in compose
    assert "PORT: \"8000\"" in compose


def test_dockerfile_copies_public_routes_and_uses_publish_default_port():
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY public ./public" in dockerfile
    assert re.search(r"(?m)^EXPOSE 3000$", dockerfile)
    assert "${PORT:-3000}" in dockerfile
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert '"8000:8000"' in compose
    assert 'PORT: "8000"' in compose


def test_frontend_handles_empty_danger_signs_and_visit_list_after_save():
    script = (ROOT / "frontend" / "app.js").read_text(encoding="utf-8")
    assert "None reported" in script and "कोई नहीं बताया गया" in script
    assert "key==='danger_signs'&&(value===null||value===undefined" in script
    assert "if($('emptyVisits')) $('emptyVisits').textContent" in script
    assert "localStorage.setItem('ashabol.visits'" in script
    assert "function readVisits()" in script and "function renderVisits()" in script


def test_no_signs_uses_neutral_status_and_does_not_raise_flag():
    script = (ROOT / "frontend" / "app.js").read_text(encoding="utf-8")
    assert "status=noSigns?'none-reported'" in script
    assert "color:#59636e;background:#f1f3f5" in script
    assert "danger.length===0" in script


def test_readme_has_requested_tagline_and_draft_launch_limits():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "Built for India Runs on Voice (Scaler x Wispr Flow), theme Healthcare access." in readme
    assert "## Launch plan (draft)" in readme
    assert "small group of ASHAs/ANMs" in readme
    assert "offline-first mode and a hosted speech option" in readme
    assert "export formats matching state health apps" in readme
    assert "has not been tested with real ASHAs" in readme
