import builtins
import importlib
import sys
import types
import uuid
from io import BytesIO
from zipfile import ZipFile

fake_genai = types.ModuleType("google.generativeai")
fake_genai.configure = lambda *args, **kwargs: None
fake_genai.GenerativeModel = lambda *args, **kwargs: None
sys.modules.setdefault("google.generativeai", fake_genai)

import app


def test_template_choices_include_more_variants():
    assert set(app.TEMPLATE_CHOICES) >= {
        "classic",
        "modern",
        "minimal",
        "executive",
        "creative",
        "tech",
        "corporate",
        "dark",
        "academic",
        "elegant",
        "minimalist",
    }


def test_login_and_registration_have_a_dedicated_page():
    client = app.app.test_client()

    home_response = client.get("/")
    login_response = client.get("/login")
    register_response = client.get("/login?mode=register")

    assert home_response.status_code == 302
    assert home_response.headers["Location"] == "/login"
    assert login_response.status_code == 200
    assert b'id="authForm"' in login_response.data
    assert b'class="login-header"' in login_response.data
    assert b"<h1 id=\"loginTitle\">AI Resume Generator</h1>" in login_response.data
    assert b"<h2>Login</h2>" in login_response.data
    assert b"Don't have an account?" in login_response.data
    assert register_response.status_code == 200
    assert b"Create your account" in register_response.data
    assert b"Already have an account?" in register_response.data


def test_app_imports_when_google_sdk_is_missing(monkeypatch):
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "google.generativeai" or name.startswith("google."):
            raise ModuleNotFoundError("No module named 'google.generativeai'")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    sys.modules.pop("google.generativeai", None)
    sys.modules.pop("google", None)
    sys.modules.pop("app", None)

    reloaded_app = importlib.import_module("app")
    assert reloaded_app.model is None


def test_generate_resume_falls_back_without_ai():
    client = app.app.test_client()
    response = client.post(
        "/generate",
        json={
            "name": "Asha Patel",
            "target_role": "Python Developer",
            "skills": "Python, SQL, Flask",
            "education": "B.Tech in Computer Science",
            "job_description": "Python developer with SQL, Flask and backend development experience",
            "summary": "",
            "projects": "Resume Builder - Built a Flask app for generating resumes."
        }
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["summary"]
    assert payload["skills"]
    assert payload["projects"][0]["title"]
    assert payload["ats_score"] >= 0


def test_generate_resume_falls_back_when_ai_request_fails(monkeypatch):
    client = app.app.test_client()
    monkeypatch.setattr(app, "ask_ai", lambda prompt: None)

    response = client.post(
        "/generate",
        json={
            "name": "Asha Patel",
            "target_role": "Python Developer",
            "skills": "Python, SQL, Flask",
            "education": "B.Tech in Computer Science",
            "job_description": "Python developer with SQL, Flask and backend development experience",
            "summary": "",
            "projects": "Resume Builder - Built a Flask app for generating resumes."
        }
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["summary"]
    assert payload["skills"]
    assert payload["projects"][0]["title"]


def test_stacked_resume_section_renders_label_and_value_on_separate_lines():
    stacked = app._stacked_resume_section("CERTIFICATIONS", "Google Data Analytics Certificate – Coursera, 2024 • AWS Cloud Practitioner – Amazon, 2023")
    assert "CERTIFICATIONS" in stacked
    assert "Google Data Analytics Certificate" in stacked
    assert "AWS Cloud Practitioner" in stacked
    assert "<br/>" in stacked


def test_sample_data_handler_is_defined():
    script = (app.app.root_path + "/static/script.js")
    with open(script, "r", encoding="utf-8") as handle:
        content = handle.read()
    assert "function fillSampleData" in content
    client = app.app.test_client()

    draft = {
        "name": "Nisha Verma",
        "email": "nisha@example.com",
        "target_role": "Data Analyst",
        "skills": ["Python", "SQL", "Power BI"],
        "summary": "Data analyst with strong dashboarding experience."
    }

    save_response = client.post("/drafts", json=draft)
    assert save_response.status_code == 201
    payload = save_response.get_json()
    assert payload["name"] == "Nisha Verma"
    assert payload["id"]

    list_response = client.get("/drafts")
    assert list_response.status_code == 200
    items = list_response.get_json()
    assert any(item["id"] == payload["id"] for item in items)


def test_application_tracker_is_removed_from_ui():
    html = app.app.jinja_env.loader.get_source(app.app, "index.html")[0]
    assert "Application Tracker" not in html
    assert "Add Job" not in html

    script = (app.app.root_path + "/static/script.js")
    with open(script, "r", encoding="utf-8") as handle:
        script_content = handle.read()
    assert "addJobApplication" not in script_content
    assert "/jobs" not in script_content


def test_saved_resume_and_extra_templates_are_available():
    html = app.app.jinja_env.loader.get_source(app.app, "index.html")[0]
    assert "Save Resume" in html
    assert "premium" in html
    assert "mono" in html

    script = (app.app.root_path + "/static/script.js")
    with open(script, "r", encoding="utf-8") as handle:
        script_content = handle.read()
    assert "saveCurrentResume" in script_content
    assert "localStorage" in script_content


def test_completeness_checklist_and_docx_export_are_available():
    html = app.app.jinja_env.loader.get_source(app.app, "index.html")[0]
    script = (app.app.root_path + "/static/script.js")
    with open(script, "r", encoding="utf-8") as handle:
        script_content = handle.read()

    assert 'id="checklistItems"' in html
    assert "downloadResumeDocx()" in html
    assert "function updateResumeChecklist" in script_content

    response = app.app.test_client().post(
        "/download/docx",
        json={
            "summary": "Python developer",
            "skills": ["Python", "Flask"],
            "personal": {"name": "Asha Patel", "email": "asha@example.com"},
            "projects": [{"title": "Resume Builder", "description": "Built a resume app"}],
        },
    )

    assert response.status_code == 200
    assert response.mimetype == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    with ZipFile(BytesIO(response.data)) as document:
        content = document.read("word/document.xml").decode("utf-8")
    assert "ASHA PATEL" in content
    assert "Resume Builder" in content


def test_user_can_register_and_save_resume():
    client = app.app.test_client()
    email = f"test-{uuid.uuid4().hex[:8]}@example.com"

    register = client.post("/auth/register", json={"name": "Test User", "email": email, "password": "secret123"})
    assert register.status_code == 201

    login = client.post("/auth/login", json={"email": email, "password": "secret123"})
    assert login.status_code == 200
    assert client.get("/").status_code == 200

    save = client.post("/api/resumes", json={"name": "My Resume", "template": "modern", "content": {"summary": "Strong candidate"}})
    assert save.status_code == 201
    payload = save.get_json()
    assert payload["name"] == "My Resume"
    assert payload["versions"] >= 1


def test_resume_tools_page_requires_login_and_loads_for_users():
    client = app.app.test_client()
    assert client.get("/tools").status_code == 302

    email = f"tools-{uuid.uuid4().hex[:8]}@example.com"
    register = client.post("/auth/register", json={"name": "Tools User", "email": email, "password": "secret123"})
    assert register.status_code == 201

    response = client.get("/tools")
    assert response.status_code == 200
    assert b"Resume Tools" in response.data
    assert b"compareResumeA" in response.data


def test_role_suggestions_endpoint_works_for_key_skills():
    client = app.app.test_client()
    response = client.post(
        "/suggest-roles",
        json={"skills": "Python, Flask, SQL, React"}
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["roles"]
    assert any("Python" in role["role"] or "Developer" in role["role"] or "Full Stack" in role["role"] for role in payload["roles"])


def test_live_preview_includes_certifications_extracurricular_and_languages():
    script = (app.app.root_path + "/static/script.js")
    with open(script, "r", encoding="utf-8") as handle:
        content = handle.read()
    assert "previewCertifications" in content
    assert "previewExtracurricular" in content
    assert "previewLanguages" in content
    assert "document.getElementById(\"previewCertifications\")" in content
    assert "document.getElementById(\"previewExtracurricular\")" in content
    assert "document.getElementById(\"previewLanguages\")" in content


def test_generate_resume_preserves_certifications_in_fallback(monkeypatch):
    client = app.app.test_client()

    response = client.post(
        "/generate",
        json={
            "name": "Asha Patel",
            "target_role": "Python Developer",
            "skills": "Python, SQL, Flask",
            "education": "B.Tech in Computer Science",
            "job_description": "Python developer with SQL, Flask and backend development experience",
            "summary": "",
            "projects": "Resume Builder - Built a Flask app for generating resumes.",
            "experience": "",
            "certifications": "Google Data Analytics - Coursera, 2024",
            "extracurricular": "",
            "languages": "English (Fluent)"
        }
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["certifications"] == ["Google Data Analytics - Coursera", "2024"]


def test_generate_resume_fills_missing_ats_score_when_ai_omits_it(monkeypatch):
    client = app.app.test_client()

    monkeypatch.setattr(app, "ask_ai", lambda prompt: '{"summary": "Strong Python developer.", "skills": ["Python", "SQL", "Flask"], "projects": [{"title": "Resume Builder", "description": "Built a resume generator app."}], "experience": [], "suggestion": "Good fit."}')

    response = client.post(
        "/generate",
        json={
            "name": "Asha Patel",
            "target_role": "Python Developer",
            "skills": "Python, SQL, Flask",
            "education": "B.Tech in Computer Science",
            "job_description": "Python developer with SQL, Flask and backend development experience",
            "summary": "",
            "projects": "Resume Builder - Built a Flask app for generating resumes.",
            "experience": "",
            "extracurricular": "President, University Coding Club",
            "languages": "English (Fluent), Hindi (Native)"
        }
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["ats_score"] >= 0
    assert payload["ats_score"] <= 100
    assert payload["skills"]


def test_sample_data_handler_is_defined_again():
    script = (app.app.root_path + "/static/script.js")
    with open(script, "r", encoding="utf-8") as handle:
        content = handle.read()
    assert "function fillSampleData" in content
