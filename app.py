from flask import Flask, redirect, render_template, request, jsonify, send_file, session, url_for
from dotenv import load_dotenv
import os
import json
import re
import sqlite3
import tempfile
import hashlib
import hmac
import time
from datetime import datetime, timezone
from uuid import uuid4
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape as xml_escape
from xml.etree import ElementTree

from pypdf import PdfReader

try:
    import google.generativeai as genai
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    genai = None

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.enums import TA_LEFT
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer


# =========================================================
# APP SETUP
# =========================================================

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "resume-generator-dev-secret")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024 + 64 * 1024

DB_PATH = os.path.join(os.path.dirname(__file__), "resume_generator.db")

API_KEY = os.getenv("GEMINI_API_KEY")

if API_KEY and genai is not None:
    try:
        genai.configure(api_key=API_KEY)
        model = genai.GenerativeModel("gemini-3.6-flash")
    except Exception:
        model = None
else:
    model = None


TEMPLATE_CHOICES = [
    "classic",
    "modern",
    "elegant",
    "minimal",
    "minimalist",
    "executive",
    "creative",
    "tech",
    "corporate",
    "dark",
    "academic",
    "premium",
    "mono",
    "bold",
    "sunset",
]

DRAFTS = []

def _connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db():
    with _connect_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS resumes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                template TEXT NOT NULL DEFAULT 'classic',
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS resume_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resume_id INTEGER NOT NULL,
                version_no INTEGER NOT NULL,
                snapshot TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (resume_id) REFERENCES resumes(id)
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_resumes_user_id ON resumes(user_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_resume_versions_resume_id ON resume_versions(resume_id)"
        )


_init_db()


PASSWORD_HASH_ITERATIONS = 200000
LOGIN_ATTEMPTS = {}


def _hash_password(password):
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), PASSWORD_HASH_ITERATIONS)
    return f"pbkdf2_sha256${PASSWORD_HASH_ITERATIONS}${salt}${digest.hex()}"


def _verify_password(password, stored_hash):
    if not stored_hash:
        return False

    if stored_hash.startswith("pbkdf2_sha256$"):
        try:
            algorithm, iterations, salt, expected = stored_hash.split("$")
            if algorithm != "pbkdf2_sha256":
                return False
            digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iterations))
            return hmac.compare_digest(digest.hex(), expected)
        except (TypeError, ValueError):
            return False

    return hmac.compare_digest(hashlib.sha256(password.encode("utf-8")).hexdigest(), stored_hash)


def _current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    with _connect_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None


def _require_login():
    user = _current_user()
    if not user:
        return None
    return user


ROLE_SUGGESTIONS = [
    {
        "role": "Python Developer",
        "keywords": ["python", "flask", "django", "api", "sql", "backend"],
        "reason": "Great match for Python, backend, API, and data skills."
    },
    {
        "role": "Full Stack Developer",
        "keywords": ["python", "javascript", "react", "html", "css", "sql", "api"],
        "reason": "Strong overlap with frontend, backend, and database skills."
    },
    {
        "role": "Data Analyst",
        "keywords": ["python", "sql", "pandas", "power bi", "excel", "analytics"],
        "reason": "Excellent fit for data handling, reporting, and analysis work."
    },
    {
        "role": "AI / ML Engineer",
        "keywords": ["python", "machine learning", "tensorflow", "pytorch", "numpy", "pandas", "ai"],
        "reason": "Best-fit profile for model development, experimentation, and data workflows."
    },
    {
        "role": "Frontend Developer",
        "keywords": ["html", "css", "javascript", "react", "ui", "design"],
        "reason": "Matches modern web interface and component-building skills."
    },
    {
        "role": "DevOps Engineer",
        "keywords": ["docker", "linux", "cloud", "ci/cd", "aws", "git"],
        "reason": "Works well for reliability, deployment, and automation-focused profiles."
    }
]


# =========================================================
# AI FUNCTION
# =========================================================

def ask_ai(prompt):

    if model is None:
        return None

    try:
        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        print("AI ERROR:", e)
        return None


def _parse_text_list(value):
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]

    if isinstance(value, str):
        parts = re.split(r"[\n,;]+", value)
        return [part.strip() for part in parts if part.strip()]

    return []


def _fallback_summary(name, summary, role, education, skills):
    if summary and summary.strip():
        return summary.strip()

    skill_text = ", ".join(skills[:5]) if skills else "core technical skills"
    role_text = role or "target role"
    education_text = education.strip() if isinstance(education, str) else "" 
    if education_text:
        return f"{name or 'Professional'} is a motivated {role_text} candidate with a background in {education_text}. Skilled in {skill_text}, with a focus on practical problem-solving, collaboration, and delivering results."
    return f"{name or 'Professional'} is a motivated {role_text} candidate with strong technical and communication skills, including {skill_text}. Focused on building practical solutions and contributing effectively to team goals."


def _fallback_projects(projects_text, role):
    raw_projects = []
    if isinstance(projects_text, list):
        raw_projects = [str(item) for item in projects_text if str(item).strip()]
    elif isinstance(projects_text, str):
        raw_projects = [part.strip() for part in projects_text.split("\n") if part.strip()]

    if not raw_projects:
        fallback_project = f"{role or 'Professional'} Portfolio Project"
        return [{"title": fallback_project, "description": "Developed and delivered a practical project focused on solving a real-world problem using relevant technical skills and structured problem-solving."}]

    project_items = []
    for item in raw_projects:
        if "-" in item:
            title, description = item.split("-", 1)
        elif ":" in item:
            title, description = item.split(":", 1)
        else:
            title = f"Project {len(project_items) + 1}"
            description = item
        project_items.append({
            "title": title.strip() or f"Project {len(project_items) + 1}",
            "description": description.strip() or "Implemented the project with a focus on clean design, functionality, and measurable outcomes."
        })

    return project_items


def _fallback_experience(experience_text):
    if not experience_text:
        return []

    if isinstance(experience_text, list):
        items = [str(item).strip() for item in experience_text if str(item).strip()]
    else:
        items = [part.strip() for part in str(experience_text).split("\n") if part.strip()]

    result = []
    for idx, item in enumerate(items[:3], start=1):
        title = f"Experience {idx}"
        description = item
        if "-" in item:
            title, description = item.split("-", 1)
        elif ":" in item:
            title, description = item.split(":", 1)
        result.append({"role": title.strip() or f"Experience {idx}", "description": description.strip() or "Contributed to team goals by applying technical skills to solve practical tasks and deliver measurable results."})

    return result


def _fallback_resume(data):
    name = str(data.get("name", "")).strip()
    role = str(data.get("target_role", "") or data.get("job_role", "") or "").strip()
    summary = str(data.get("summary", "") or "").strip()
    education = str(data.get("education", "") or "").strip()
    skills = _parse_text_list(data.get("skills", ""))
    projects_raw = data.get("projects", "")
    experience_raw = data.get("experience", "")
    job_description = str(data.get("job_description", "") or "").strip()

    if not skills and job_description:
        skills = [part.strip() for part in re.findall(r"[A-Za-z][A-Za-z+/#.-]*", job_description) if part.strip()][:12]

    project_entries = _fallback_projects(projects_raw, role)
    experience_entries = _fallback_experience(experience_raw)
    summary_text = _fallback_summary(name, summary, role, education, skills)

    keyword_tokens = set(re.findall(r"[A-Za-z][A-Za-z+/#.-]*", job_description.lower()))
    skill_tokens = set(token.lower() for token in skills)
    missing_keywords = sorted(keyword_tokens - skill_tokens)[:8]
    ats_score = max(0, min(100, 60 + (len(skill_tokens & keyword_tokens) * 4) - len(missing_keywords)))

    resume = {
        "summary": summary_text,
        "skills": skills or ["Communication", "Problem Solving", "Teamwork", "Time Management"],
        "projects": project_entries,
        "experience": experience_entries,
        "ats_score": ats_score,
        "missing_keywords": missing_keywords,
        "ats_breakdown": [
            {
                "category": "Keyword match",
                "score": max(0, min(25, len(skill_tokens & keyword_tokens))),
                "max_score": 25,
                "feedback": "Relevant keywords were matched from your profile and the target role."
            },
            {
                "category": "Experience strength",
                "score": 20 if experience_entries else 12,
                "max_score": 25,
                "feedback": "Relevant experience details improve alignment with the target job."
            },
            {
                "category": "Skills coverage",
                "score": max(0, min(25, len(skills) * 2)),
                "max_score": 25,
                "feedback": "Skills coverage reflects the technical and professional fit for the role."
            },
            {
                "category": "Presentation",
                "score": 20,
                "max_score": 25,
                "feedback": "A clear summary and structured sections support ATS readability."
            }
        ],
        "suggestion": "Add concrete achievements, role-specific keywords, and measurable outcomes to improve ATS alignment."
    }
    languages = _parse_text_list(data.get("languages", ""))
    if languages:
        resume["languages"] = languages
    certifications = _parse_text_list(data.get("certifications", ""))
    if certifications:
        resume["certifications"] = certifications
    extracurricular = data.get("extracurricular", "")
    if extracurricular:
        if isinstance(extracurricular, list):
            resume["extracurricular"] = extracurricular
        else:
            resume["extracurricular"] = [line.strip().lstrip("•-* ") for line in str(extracurricular).splitlines() if line.strip()] or [str(extracurricular).strip()]
    return resume


def _normalize_resume_payload(resume, job_description, fallback_data=None):
    if not isinstance(resume, dict):
        return _fallback_resume(fallback_data or {})

    skills = resume.get("skills")
    if isinstance(skills, str):
        skills = _parse_text_list(skills)
    elif isinstance(skills, list):
        skills = [str(item).strip() for item in skills if str(item).strip()]
    else:
        skills = []

    if not skills and fallback_data:
        skill_source = fallback_data.get("skills", "")
        skills = _parse_text_list(skill_source)

    if not skills and job_description:
        skills = [part.strip() for part in re.findall(r"[A-Za-z][A-Za-z+/#.-]*", job_description) if part.strip()][:12]

    keyword_tokens = set(re.findall(r"[A-Za-z][A-Za-z+/#.-]*", str(job_description or "").lower()))
    skill_tokens = set(token.lower() for token in skills)
    missing_keywords = sorted(keyword_tokens - skill_tokens)[:8]
    ats_score = resume.get("ats_score")
    if not isinstance(ats_score, (int, float)):
        ats_score = max(0, min(100, 60 + (len(skill_tokens & keyword_tokens) * 4) - len(missing_keywords)))
    else:
        ats_score = max(0, min(100, int(ats_score)))

    resume["skills"] = skills or ["Communication", "Problem Solving", "Teamwork", "Time Management"]
    resume["ats_score"] = ats_score
    resume["missing_keywords"] = resume.get("missing_keywords") if isinstance(resume.get("missing_keywords"), list) else missing_keywords
    if not isinstance(resume.get("ats_breakdown"), list) or not resume["ats_breakdown"]:
        resume["ats_breakdown"] = [
            {
                "category": "Keyword match",
                "score": max(0, min(25, len(skill_tokens & keyword_tokens))),
                "max_score": 25,
                "feedback": "Relevant skills were matched against the target job description."
            },
            {
                "category": "Experience strength",
                "score": 20 if resume.get("experience") else 12,
                "max_score": 25,
                "feedback": "Relevant experience details improve alignment with the target role."
            },
            {
                "category": "Skills coverage",
                "score": max(0, min(25, len(skills) * 2)),
                "max_score": 25,
                "feedback": "Skills coverage reflects the technical fit for the role."
            },
            {
                "category": "Presentation",
                "score": 20,
                "max_score": 25,
                "feedback": "A clear summary and structured sections support ATS readability."
            }
        ]
    resume["suggestion"] = resume.get("suggestion") or "Add concrete achievements and role-specific keywords to improve ATS alignment."
    return resume


MAX_FIELD_LENGTH = 12000


def _validate_payload(data, require_job=True):
    """Reject malformed or unexpectedly large public API input."""
    if not isinstance(data, dict):
        return "Invalid resume data."
    for key, value in data.items():
        if isinstance(value, str) and len(value) > MAX_FIELD_LENGTH:
            return f"{key.replace('_', ' ').title()} is too long."
    name = data.get("name", "")
    if not isinstance(name, str) or not name.strip():
        return "Please enter your name."
    if require_job:
        job = data.get("job_description", "")
        if not isinstance(job, str) or not job.strip():
            return "Please enter or select a job description."
    email = data.get("email", "")
    if email and (not isinstance(email, str) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip())):
        return "Please enter a valid email address."
    for field in ("linkedin", "github"):
        value = data.get(field, "")
        if value and not isinstance(value, str):
            return f"{field.title()} must be text."
    return None


RESUME_SECTION_HEADINGS = {
    "summary": {"summary", "professional summary", "profile", "professional profile", "about me", "objective", "career objective"},
    "skills": {"skills", "technical skills", "core skills", "key skills", "areas of expertise"},
    "education": {"education", "academic background", "educational background"},
    "projects": {"projects", "personal projects", "academic projects", "project experience"},
    "experience": {"experience", "work experience", "professional experience", "employment history", "internships", "work history"},
    "certifications": {"certifications", "certificates", "licenses and certifications"},
    "languages": {"languages", "language skills"},
    "extracurricular": {"extracurricular", "activities", "volunteer experience", "leadership", "awards and activities"},
}
PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+\d{1,3}[\s.-]?)?(?:\(?\d{2,5}\)?[\s.-]?){2,4}(?!\w)")


def _extract_resume_profile(text):
    """Turn extracted resume text into the fields supported by the resume form."""
    lines = [re.sub(r"\s+", " ", line).strip(" \t|") for line in text.splitlines()]
    lines = [line.lstrip("•*- \t").strip() for line in lines if line.strip()]
    profile = {}
    email_match = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text)
    if email_match:
        profile["email"] = email_match.group(0)
    linkedin_match = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/[^\s|,)]+", text, re.IGNORECASE)
    if linkedin_match:
        profile["linkedin"] = linkedin_match.group(0).rstrip(".,;")
    github_match = re.search(r"(?:https?://)?(?:www\.)?github\.com/[^\s|,)]+", text, re.IGNORECASE)
    if github_match:
        profile["github"] = github_match.group(0).rstrip(".,;")
    phone_matches = PHONE_PATTERN.finditer(text)
    phone_match = next((match for match in phone_matches if 10 <= len(re.sub(r"\D", "", match.group(0))) <= 13), None)
    if phone_match:
        profile["phone"] = phone_match.group(0).strip()

    heading_to_field = {
        heading: field
        for field, headings in RESUME_SECTION_HEADINGS.items()
        for heading in headings
    }
    sections = {}
    current_section = None
    name_candidates = []
    for line in lines:
        normalized_heading = re.sub(r"[:\s]+$", "", line.lower())
        normalized_heading = re.sub(r"[^a-z ]", "", normalized_heading)
        if normalized_heading in heading_to_field:
            current_section = heading_to_field[normalized_heading]
            sections.setdefault(current_section, [])
            continue
        if current_section and line.isupper() and len(line) < 50 and re.fullmatch(r"[A-Z &/]+", line):
            current_section = None
            continue
        if current_section:
            sections[current_section].append(line)
        elif len(name_candidates) < 3:
            explicit_name = re.match(r"^name\s*:\s*(.+)$", line, re.IGNORECASE)
            if explicit_name:
                profile["name"] = explicit_name.group(1).strip()
                continue
            candidate = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "", line)
            candidate = re.sub(r"(?:https?://)?(?:www\.)?(?:linkedin|github)\.com/\S+", "", candidate, flags=re.IGNORECASE)
            candidate = PHONE_PATTERN.sub(
                lambda match: "" if 10 <= len(re.sub(r"\D", "", match.group(0))) <= 13 else match.group(0),
                candidate,
            )
            candidate = candidate.strip(" |,;:-")
            if candidate and not re.search(r"\d{5,}", candidate):
                name_candidates.append(candidate)

    if "name" not in profile and name_candidates:
        candidate = name_candidates[0]
        if candidate.lower() not in {"resume", "curriculum vitae", "curriculum vitae (cv)"}:
            profile["name"] = candidate
    for field, values in sections.items():
        value = "\n".join(values).strip()
        if value:
            profile[field] = value
    if not profile.get("name") and not any(profile.get(field) for field in ("skills", "experience", "education", "summary")):
        raise ValueError("No resume details could be extracted. The file may be scanned or contain no selectable text.")
    return profile


def _extract_docx_text(file_bytes):
    with ZipFile(BytesIO(file_bytes)) as archive:
        document_xml = archive.read("word/document.xml")
    root = ElementTree.fromstring(document_xml)
    namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    paragraphs = []
    for paragraph in root.iter(f"{namespace}p"):
        text = "".join(node.text or "" for node in paragraph.iter(f"{namespace}t")).strip()
        if text:
            paragraphs.append(text)
    return "\n".join(paragraphs)


def _plain_resume_text(data):
    personal = data.get("personal", {})
    if not isinstance(personal, dict):
        personal = {}
    # Also accept the form-shaped payload so these exports remain useful to API clients.
    if not personal:
        personal = data
    skills = data.get("skills", [])
    if isinstance(skills, str):
        skills = _parse_text_list(skills)
    lines = [personal.get("name", "Resume").upper()]
    lines.append(" | ".join(str(personal.get(field, "")) for field in ("email", "phone", "linkedin", "github") if personal.get(field)))
    for heading, content in (("PROFESSIONAL SUMMARY", data.get("summary", "")), ("EDUCATION", personal.get("education", "")), ("SKILLS", ", ".join(skills))):
        if content:
            lines.extend(["", heading, str(content)])
    for heading, items, title_key in (("PROJECTS", data.get("projects", []), "title"), ("EXPERIENCE", data.get("experience", []), "role")):
        if items:
            lines.extend(["", heading])
            for item in items:
                if isinstance(item, dict):
                    lines.append(f"• {item.get(title_key, '')}: {item.get('description', '')}")
                else:
                    lines.append(f"• {item}")
    certifications = data.get("certifications", []) or personal.get("certifications", "")
    if isinstance(certifications, str):
        certifications = _parse_text_list(certifications)
    if certifications:
        lines.extend(["", "CERTIFICATIONS", ", ".join(str(cert) for cert in certifications)])
    extracurricular = data.get("extracurricular", []) or personal.get("extracurricular", "")
    if isinstance(extracurricular, list) and extracurricular:
        lines.extend(["", "EXTRACURRICULAR ACTIVITIES"])
        for act in extracurricular:
            lines.append(f"• {act}")
    elif isinstance(extracurricular, str) and extracurricular.strip():
        lines.extend(["", "EXTRACURRICULAR ACTIVITIES", extracurricular.strip()])
    languages = data.get("languages", []) or personal.get("languages", "")
    if isinstance(languages, str):
        languages = _parse_text_list(languages)
    if languages:
        lines.extend(["", "LANGUAGES", ", ".join(str(l) for l in languages)])
    return "\n".join(lines).strip() + "\n"


def _docx_bytes(text):
    paragraphs = "".join(f"<w:p><w:r><w:t xml:space=\"preserve\">{xml_escape(line)}</w:t></w:r></w:p>" for line in text.splitlines())
    document = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>{paragraphs}<w:sectPr/></w:body></w:document>'''
    content_types = '''<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'''
    rels = '''<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'''
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("word/document.xml", document)
    output.seek(0)
    return output


def _safe_pdf_text(value):
    return xml_escape(str(value or ""))


def _stacked_resume_section(label, value, accent_color="#147d78", style=None):
    if value is None or value == "":
        return None

    safe_label = _safe_pdf_text(str(label)).upper()
    safe_value = _safe_pdf_text(str(value))
    color = getattr(accent_color, "hexval", str(accent_color))
    rendered = (
        f'<font name="Helvetica-Bold" size="11" color="{color}">{safe_label}</font><br/>'
        f'<font name="Helvetica" size="9.5">{safe_value}</font>'
    )

    if style is None:
        return rendered

    return Paragraph(rendered, style)


# =========================================================
# HOME PAGE
# =========================================================

@app.route("/")
def home():
    user = _current_user()
    if not user:
        return redirect(url_for("login_page"))
    return render_template("index.html", user=user)


@app.route("/tools")
def resume_tools():
    user = _current_user()
    if not user:
        return redirect(url_for("login_page"))
    return render_template("tools.html", user=user)


@app.route("/login")
def login_page():
    mode = request.args.get("mode", "login")
    if mode not in {"login", "register"}:
        mode = "login"
    return render_template("login.html", mode=mode)


@app.route("/auth/register", methods=["POST"])
def register_user():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", "")).strip()

    if not name or not email or not password:
        return jsonify({"error": "Name, email and password are required."}), 400

    if len(name) > 120 or len(email) > 255 or len(password) > 128:
        return jsonify({"error": "Input values are too long."}), 400

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({"error": "Please enter a valid email address."}), 400

    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long."}), 400

    try:
        with _connect_db() as conn:
            existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if existing:
                return jsonify({"error": "An account with this email already exists."}), 409

            cursor = conn.execute(
                "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (name, email, _hash_password(password), datetime.now(timezone.utc).isoformat()),
            )
            user_id = cursor.lastrowid
            session["user_id"] = user_id
            return jsonify({"id": user_id, "name": name, "email": email}), 201
    except sqlite3.Error as exc:
        return jsonify({"error": f"Registration failed: {exc}"}), 500


@app.route("/auth/login", methods=["POST"])
def login_user():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", "")).strip()

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    if len(email) > 255 or len(password) > 128:
        return jsonify({"error": "Input values are too long."}), 400

    now = time.time()
    attempts = LOGIN_ATTEMPTS.setdefault(email, [])
    attempts[:] = [attempt for attempt in attempts if now - attempt < 300]
    if len(attempts) >= 5:
        return jsonify({"error": "Too many failed login attempts. Please try again later."}), 429

    with _connect_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

    if not user or not _verify_password(password, user["password_hash"]):
        attempts.append(now)
        return jsonify({"error": "Invalid email or password."}), 401

    LOGIN_ATTEMPTS.pop(email, None)
    session["user_id"] = user["id"]
    return jsonify({"id": user["id"], "name": user["name"], "email": user["email"]})


@app.route("/auth/logout", methods=["POST"])
def logout_user():
    session.pop("user_id", None)
    return jsonify({"success": True})


@app.route("/auth/me", methods=["GET"])
def current_user_api():
    user = _current_user()
    if not user:
        return jsonify({"authenticated": False}), 401
    return jsonify({"authenticated": True, "user": {"id": user["id"], "name": user["name"], "email": user["email"]}})


@app.route("/import-resume", methods=["POST"])
def import_resume():
    uploaded_file = request.files.get("resume")
    if uploaded_file:
        extension = os.path.splitext(uploaded_file.filename or "")[1].lower()
        if extension not in {".pdf", ".docx", ".txt", ".md"}:
            return jsonify({"error": "Choose a PDF, DOCX, TXT, or Markdown resume."}), 400
        file_bytes = uploaded_file.read(5 * 1024 * 1024 + 1)
        if len(file_bytes) > 5 * 1024 * 1024:
            return jsonify({"error": "Resume file must be 5 MB or smaller."}), 413

        try:
            if extension == ".pdf":
                reader = PdfReader(BytesIO(file_bytes), strict=False)
                if reader.is_encrypted:
                    return jsonify({"error": "Password-protected PDFs cannot be imported."}), 400
                if len(reader.pages) > 30:
                    return jsonify({"error": "Resume PDFs must have 30 pages or fewer."}), 400
                text = "\n".join(page.extract_text() or "" for page in reader.pages)
            elif extension == ".docx":
                with ZipFile(BytesIO(file_bytes)) as archive:
                    document_info = archive.getinfo("word/document.xml")
                    if document_info.file_size > 10 * 1024 * 1024:
                        return jsonify({"error": "The DOCX document contains too much text to import."}), 413
                text = _extract_docx_text(file_bytes)
            else:
                text = file_bytes.decode("utf-8-sig")
        except Exception as exc:
            app.logger.warning("Resume import failed: %s", exc)
            return jsonify({"error": "Could not read this resume file. Check that it is a valid, unencrypted PDF, DOCX, TXT, or Markdown file."}), 400
    else:
        data = request.get_json(silent=True) or {}
        text = data.get("text", "") if isinstance(data, dict) else ""
        if not isinstance(text, str) or not text.strip():
            return jsonify({"error": "Upload a resume file or provide resume text to import."}), 400
        if len(text) > 100_000:
            return jsonify({"error": "Resume text is too long to import."}), 413

    try:
        profile = _extract_resume_profile(text)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    return jsonify({"profile": profile})


@app.errorhandler(413)
def request_entity_too_large(_error):
    return jsonify({"error": "Resume file must be 5 MB or smaller."}), 413


@app.route("/drafts", methods=["GET", "POST"])
def drafts_api():
    if request.method == "GET":
        return jsonify(DRAFTS)

    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid draft payload."}), 400

    name = str(data.get("name", "")).strip()
    if not name:
        return jsonify({"error": "Please provide a name for the draft."}), 400

    draft = {
        "id": uuid4().hex[:8],
        "name": name,
        "email": str(data.get("email", "")).strip(),
        "target_role": str(data.get("target_role", "")).strip(),
        "summary": str(data.get("summary", "")).strip(),
        "skills": _parse_text_list(data.get("skills", "")),
        "projects": str(data.get("projects", "")).strip(),
        "experience": str(data.get("experience", "")).strip(),
        "job_description": str(data.get("job_description", "")).strip(),
        "template": str(data.get("template", "classic")).strip() or "classic",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    DRAFTS.insert(0, draft)
    return jsonify(draft), 201


@app.route("/api/resumes", methods=["GET", "POST"])
def resume_api():
    user = _require_login()
    if user is None:
        return jsonify({"error": "Authentication required."}), 401

    if request.method == "GET":
        with _connect_db() as conn:
            rows = conn.execute(
                "SELECT * FROM resumes WHERE user_id = ? ORDER BY updated_at DESC",
                (user["id"],),
            ).fetchall()
        resumes = []
        for row in rows:
            with _connect_db() as conn:
                version_count = conn.execute(
                    "SELECT COUNT(*) as total FROM resume_versions WHERE resume_id = ?",
                    (row["id"],),
                ).fetchone()["total"]
            resumes.append({
                "id": row["id"],
                "name": row["name"],
                "template": row["template"],
                "content": json.loads(row["content"]),
                "versions": version_count,
                "updated_at": row["updated_at"],
            })
        return jsonify(resumes)

    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid resume payload."}), 400

    name = str(data.get("name", "")).strip() or "Untitled Resume"
    content = data.get("content") if isinstance(data.get("content"), dict) else {}
    template = str(data.get("template", "classic")).strip() or "classic"
    resume_id = data.get("resume_id")

    if resume_id:
        with _connect_db() as conn:
            existing = conn.execute(
                "SELECT * FROM resumes WHERE id = ? AND user_id = ?",
                (int(resume_id), user["id"]),
            ).fetchone()
            if existing is None:
                return jsonify({"error": "Resume not found."}), 404
            version_no = conn.execute(
                "SELECT COALESCE(MAX(version_no), 0) + 1 FROM resume_versions WHERE resume_id = ?",
                (existing["id"],),
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO resume_versions (resume_id, version_no, snapshot, created_at) VALUES (?, ?, ?, ?)",
                (existing["id"], version_no, json.dumps(content), datetime.now(timezone.utc).isoformat()),
            )
            conn.execute(
                "UPDATE resumes SET name = ?, template = ?, content = ?, updated_at = ? WHERE id = ?",
                (name, template, json.dumps(content), datetime.now(timezone.utc).isoformat(), existing["id"]),
            )
            resume_row = conn.execute("SELECT * FROM resumes WHERE id = ?", (existing["id"],)).fetchone()
    else:
        timestamp = datetime.now(timezone.utc).isoformat()
        with _connect_db() as conn:
            cursor = conn.execute(
                "INSERT INTO resumes (user_id, name, template, content, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (user["id"], name, template, json.dumps(content), timestamp, timestamp),
            )
            resume_id = cursor.lastrowid
            conn.execute(
                "INSERT INTO resume_versions (resume_id, version_no, snapshot, created_at) VALUES (?, ?, ?, ?)",
                (resume_id, 1, json.dumps(content), timestamp),
            )
            resume_row = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()

    version_count = 0
    with _connect_db() as conn:
        version_count = conn.execute(
            "SELECT COUNT(*) AS total FROM resume_versions WHERE resume_id = ?",
            (resume_row["id"],),
        ).fetchone()["total"]

    result = {
        "id": resume_row["id"],
        "name": resume_row["name"],
        "template": resume_row["template"],
        "content": json.loads(resume_row["content"]),
        "versions": version_count,
        "updated_at": resume_row["updated_at"],
    }
    return jsonify(result), 201


@app.route("/api/resumes/<int:resume_id>/versions", methods=["GET"])
def resume_versions_api(resume_id):
    user = _require_login()
    if user is None:
        return jsonify({"error": "Authentication required."}), 401

    with _connect_db() as conn:
        resume = conn.execute(
            "SELECT * FROM resumes WHERE id = ? AND user_id = ?",
            (resume_id, user["id"]),
        ).fetchone()
        if resume is None:
            return jsonify({"error": "Resume not found."}), 404
        rows = conn.execute(
            "SELECT * FROM resume_versions WHERE resume_id = ? ORDER BY version_no DESC",
            (resume_id,),
        ).fetchall()

    return jsonify({
        "resume_id": resume_id,
        "versions": [{
            "id": row["id"],
            "version_no": row["version_no"],
            "snapshot": json.loads(row["snapshot"]),
            "created_at": row["created_at"],
        } for row in rows]
    })


@app.route("/suggest-roles", methods=["POST"])
def suggest_roles():
    data = request.get_json(silent=True) or {}
    skills = data.get("skills", "")
    tokens = {token.lower() for token in _parse_text_list(skills)}

    if not tokens:
        return jsonify({"roles": []})

    scored = []
    for role in ROLE_SUGGESTIONS:
        match_count = sum(1 for keyword in role["keywords"] if keyword in tokens)
        if match_count:
            scored.append({
                "role": role["role"],
                "reason": role["reason"],
                "score": match_count,
            })

    if not scored:
        return jsonify({"roles": [{
            "role": "Generalist Developer",
            "reason": "Your skill mix is broad and can be refined toward a specific role.",
            "score": 1,
        }]})

    scored.sort(key=lambda item: (-item["score"], item["role"]))
    return jsonify({"roles": scored[:5]})


# =========================================================
# GENERATE RESUME
# =========================================================

@app.route("/generate", methods=["POST"])
def generate_resume():

    data = request.get_json(silent=True) or {}
    validation_error = _validate_payload(data)
    if validation_error:
        return jsonify({"error": validation_error}), 400

    name = data.get("name", "")
    target_role = data.get("target_role", "")
    email = data.get("email", "")
    phone = data.get("phone", "")
    linkedin = data.get("linkedin", "")
    github = data.get("github", "")

    education = data.get("education", "")
    skills = data.get("skills", "")
    projects = data.get("projects", "")
    experience = data.get("experience", "")
    certifications = data.get("certifications", "")
    extracurricular = data.get("extracurricular", "")
    languages = data.get("languages", "")
    candidate_summary = data.get("summary", "")
    job_description = data.get("job_description", "")

    if not isinstance(name, str) or not isinstance(job_description, str):
        return jsonify({
            "error": "Invalid resume data. Please submit text values."
        }), 400

    name = name.strip()
    target_role = target_role.strip() if isinstance(target_role, str) else ""
    job_description = job_description.strip()

    if not name:
        return jsonify({
            "error": "Please enter your name."
        }), 400

    if not job_description:
        return jsonify({
            "error": "Please enter or select a job description."
        }), 400

    if model is None:
        fallback_resume = _fallback_resume({
            "name": name,
            "target_role": target_role,
            "summary": candidate_summary,
            "education": education,
            "skills": skills,
            "projects": projects,
            "experience": experience,
            "certifications": certifications,
            "extracurricular": extracurricular,
            "languages": languages,
            "job_description": job_description,
            "template": data.get("template", "classic")
        })
        fallback_resume["personal"] = {
            "name": name,
            "email": email,
            "phone": phone,
            "linkedin": linkedin,
            "github": github,
            "education": education,
            "languages": languages,
            "certifications": certifications,
            "extracurricular": extracurricular,
            "template": data.get("template", "classic")
        }
        return jsonify(fallback_resume)


    # =====================================================
    # AI PROMPT
    # =====================================================

    prompt = f"""
You are an expert professional resume writer and ATS
(Application Tracking System) optimization specialist.

Create an ATS-friendly resume based ONLY on the candidate
information provided below.

Do NOT invent companies, degrees, jobs, achievements,
certifications or technologies that the candidate did not
provide.

CANDIDATE INFORMATION
---------------------

Name:
{name}

Email:
{email}

Phone:
{phone}

LinkedIn:
{linkedin}

GitHub:
{github}

Education:
{education}

Skills:
{skills}

Projects:
{projects}

Experience:
{experience}

Certifications:
{certifications}

Extracurricular activities:
{extracurricular}

Languages:
{languages}

Existing professional summary:
{candidate_summary}


TARGET JOB DESCRIPTION
----------------------

Target role: {target_role or "Not specified"}

{job_description}


TASK
----

1. Write a professional resume summary tailored to the target role. Improve the existing summary when provided.
2. Improve the project descriptions using strong action verbs.
3. Improve experience descriptions if experience is provided.
4. Identify relevant skills from the candidate's information.
5. Compare the candidate's skills with the target job description.
6. Calculate an ATS compatibility score from 0 to 100.
7. Identify important job-description keywords missing from the
   candidate's current profile.

IMPORTANT:
- Never invent information.
- Keep the content suitable for a student/fresher if no
  experience is provided.
- Use concise professional language.
- Optimize for ATS systems.
- Return ONLY valid JSON.

Use exactly this JSON structure:

{{
    "summary": "Professional summary here",

    "skills": [
        "Python",
        "Machine Learning"
    ],

    "projects": [
        {{
            "title": "Project title",
            "description": "Improved project description"
        }}
    ],

    "experience": [
        {{
            "role": "Role",
            "description": "Improved experience description"
        }}
    ],

    "certifications": [
        "Google Data Analytics Certificate - Coursera, 2024"
    ],

    "extracurricular": [
        "President, University Coding Club - organized technical workshops",
        "Volunteer, Community Outreach - mentored high school students"
    ],

    "languages": [
        "English (Fluent)",
        "Hindi (Native)"
    ],

    "ats_score": 75,

    "missing_keywords": [
        "keyword1",
        "keyword2"
        ],

        "ats_breakdown": [
            {{
                "category": "Keyword match",
                "score": 20,
                "max_score": 25,
                "feedback": "Relevant skills found in the profile"
            }}
        ],

        "suggestion": "Add evidence for the most important missing keywords."
}}
"""


    # =====================================================
    # CALL AI
    # =====================================================

    result = ask_ai(prompt)


    # =====================================================
    # HANDLE AI FAILURE
    # =====================================================

    if result is None:

        return jsonify({
            "error": "Gemini could not generate the resume. Verify GEMINI_API_KEY and try again."
        }), 502


    # =====================================================
    # EXTRACT JSON
    # =====================================================

    try:

        result = result.strip()

        # Remove markdown code fences if AI adds them
        result = re.sub(
            r"```json",
            "",
            result,
            flags=re.IGNORECASE
        )

        result = result.replace("```", "").strip()

        # Find JSON object
        start = result.find("{")
        end = result.rfind("}")

        if start == -1 or end == -1:
            raise ValueError("No JSON found")

        json_text = result[start:end + 1]

        resume = json.loads(json_text)
        resume = _normalize_resume_payload(resume, job_description, {
            "name": name,
            "target_role": target_role,
            "summary": candidate_summary,
            "education": education,
            "skills": skills,
            "projects": projects,
            "experience": experience,
            "certifications": certifications,
            "extracurricular": extracurricular,
            "languages": languages,
            "job_description": job_description,
            "template": data.get("template", "classic")
        })

    except Exception as e:

        print("JSON ERROR:", e)
        print("AI RESPONSE:", result)

        return jsonify({
            "error": "AI returned an invalid response. Please try again."
        }), 500


    # =====================================================
    # ADD PERSONAL INFORMATION
    # =====================================================

    if "languages" not in resume and languages:
        resume["languages"] = _parse_text_list(languages)
    if "extracurricular" not in resume and extracurricular:
        if isinstance(extracurricular, list):
            resume["extracurricular"] = extracurricular
        else:
            resume["extracurricular"] = [line.strip().lstrip("•-* ") for line in str(extracurricular).splitlines() if line.strip()] or [str(extracurricular).strip()]

    resume["personal"] = {
        "name": name,
        "email": email,
        "phone": phone,
        "linkedin": linkedin,
        "github": github,
        "education": education,
        "languages": languages,
        "extracurricular": extracurricular,
        "template": data.get("template", "classic")
    }


    return jsonify(resume)


@app.route("/cover-letter", methods=["POST"])
def generate_cover_letter():
    data = request.get_json(silent=True) or {}
    validation_error = _validate_payload(data)
    if validation_error:
        return jsonify({"error": validation_error}), 400

    name = data["name"].strip()
    role = str(data.get("target_role", "the advertised role")).strip()
    company = str(data.get("company", "the hiring team")).strip()
    skills = ", ".join(_parse_text_list(data.get("skills", ""))[:5]) or "relevant technical and collaborative skills"
    projects = str(data.get("projects", "")).strip()
    project_line = f" My work on {projects.splitlines()[0][:180]} has helped me build practical problem-solving experience." if projects else ""
    letter = (f"Dear {company},\n\nI am writing to apply for the {role} position. I bring a thoughtful, hands-on approach and a foundation in {skills}."
              f"{project_line}\n\nI am especially interested in this opportunity because it aligns with my goal of contributing to a team that builds useful, reliable work. I would welcome the chance to discuss how my background and willingness to learn can support your team.\n\nThank you for your time and consideration.\n\nSincerely,\n{name}")
    return jsonify({"cover_letter": letter})


@app.route("/download/text", methods=["POST"])
def download_text():
    data = request.get_json(silent=True) or {}
    return send_file(BytesIO(_plain_resume_text(data).encode("utf-8")), mimetype="text/plain", as_attachment=True, download_name="AI_Resume.txt")


@app.route("/download/docx", methods=["POST"])
def download_docx():
    data = request.get_json(silent=True) or {}
    return send_file(_docx_bytes(_plain_resume_text(data)), mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document", as_attachment=True, download_name="AI_Resume.docx")


# =========================================================
# DOWNLOAD PDF
# =========================================================

@app.route("/download", methods=["POST"])
def download_pdf():

    data = request.get_json()

    temporary_file = tempfile.NamedTemporaryFile(
        suffix=".pdf",
        delete=False
    )
    file_path = temporary_file.name
    temporary_file.close()


    # =====================================================
    # PDF DOCUMENT
    # =====================================================

    document = SimpleDocTemplate(

        file_path,

        pagesize=A4,

        rightMargin=45,

        leftMargin=45,

        topMargin=40,

        bottomMargin=40

    )


    styles = getSampleStyleSheet()


    template = data.get("template", "classic")
    if template not in TEMPLATE_CHOICES:
        template = "classic"

    template_colors = {
        "classic": colors.HexColor("#147d78"),
        "modern": colors.HexColor("#c95d49"),
        "elegant": colors.HexColor("#7c3aed"),
        "minimal": colors.HexColor("#17211f"),
        "minimalist": colors.HexColor("#1f2937"),
        "executive": colors.HexColor("#1b3c6b"),
        "creative": colors.HexColor("#8b3dff"),
        "tech": colors.HexColor("#0f766e"),
        "corporate": colors.HexColor("#0f172a"),
        "dark": colors.HexColor("#111827"),
        "academic": colors.HexColor("#5b3a29")
    }
    accent_color = template_colors.get(template, template_colors["classic"])

    name_style = ParagraphStyle(

        "ResumeName",

        parent=styles["Heading1"],

        alignment=TA_LEFT if template in {"modern", "minimalist"} else TA_CENTER,

        fontSize=24 if template in {"modern", "minimalist"} else 22,
        textColor=accent_color,

        spaceAfter=8

    )


    heading_style = ParagraphStyle(

        "ResumeHeading",

        parent=styles["Heading2"],

        fontSize=13,
            textColor=accent_color,

        spaceBefore=12,

        spaceAfter=6

    )


    body_style = ParagraphStyle(

        "ResumeBody",

        parent=styles["BodyText"],

        fontSize=9.5,

        leading=13

    )


    elements = []


    # =====================================================
    # PERSONAL DETAILS
    # =====================================================

    personal = data.get("personal", {})

    name = personal.get(
        "name",
        "Resume"
    )

    elements.append(
        Paragraph(_safe_pdf_text(name), name_style)
    )


    contact_details = []

    for field in [
        "email",
        "phone",
        "linkedin",
        "github"
    ]:

        value = personal.get(field, "")

        if value:
            contact_details.append(value)


    if contact_details:

        elements.append(
            Paragraph(
                _safe_pdf_text(" | ".join(contact_details)),
                body_style
            )
        )


    elements.append(
        Spacer(1, 10)
    )

    education = personal.get("education", "")


    # =====================================================
    # PROFESSIONAL SUMMARY
    # =====================================================

    elements.append(
        Paragraph(
            "PROFESSIONAL SUMMARY",
            heading_style
        )
    )

    elements.append(
        Paragraph(
            _safe_pdf_text(data.get("summary", "")),
            body_style
        )
    )


    # =====================================================
    # EDUCATION
    # =====================================================

    if education:
        stacked = _stacked_resume_section("EDUCATION", education, accent_color, body_style)
        if stacked:
            elements.append(stacked)


    # =====================================================
    # SKILLS
    # =====================================================

    skills = data.get(
        "skills",
        []
    )


    if skills:
        stacked = _stacked_resume_section("SKILLS", " • ".join(str(skill) for skill in skills), accent_color, body_style)
        if stacked:
            elements.append(stacked)


    # =====================================================
    # PROJECTS
    # =====================================================

    projects = data.get(
        "projects",
        []
    )


    if projects:

        elements.append(
            Paragraph(
                "PROJECTS",
                heading_style
            )
        )


        for project in projects:

            title = project.get(
                "title",
                ""
            )

            description = project.get(
                "description",
                ""
            )


            elements.append(
                Paragraph(
                    f"<b>{_safe_pdf_text(title)}</b>",
                    body_style
                )
            )


            elements.append(
                Paragraph(
                    _safe_pdf_text(description),
                    body_style
                )
            )


            elements.append(
                Spacer(1, 5)
            )


    # =====================================================
    # EXPERIENCE
    # =====================================================

    experience = data.get(
        "experience",
        []
    )


    if experience:

        elements.append(
            Paragraph(
                "EXPERIENCE",
                heading_style
            )
        )


        for exp in experience:

            role = exp.get(
                "role",
                ""
            )

            description = exp.get(
                "description",
                ""
            )


            elements.append(
                Paragraph(
                    f"<b>{_safe_pdf_text(role)}</b>",
                    body_style
                )
            )


            elements.append(
                Paragraph(
                    _safe_pdf_text(description),
                    body_style
                )
            )


            elements.append(
                Spacer(1, 5)
            )


    # =====================================================
    # CERTIFICATIONS
    # =====================================================

    certifications = data.get("certifications") or personal.get("certifications")
    if isinstance(certifications, str):
        certifications = _parse_text_list(certifications)
    if certifications:
        stacked = _stacked_resume_section("CERTIFICATIONS", " • ".join(str(cert) for cert in certifications), accent_color, body_style)
        if stacked:
            elements.append(stacked)
        elements.append(Spacer(1, 5))

    # =====================================================
    # EXTRACURRICULAR ACTIVITIES
    # =====================================================

    extracurricular = data.get("extracurricular") or personal.get("extracurricular")
    if extracurricular:
        elements.append(
            Paragraph(
                "EXTRACURRICULAR ACTIVITIES",
                heading_style
            )
        )
        if isinstance(extracurricular, list):
            for item in extracurricular:
                elements.append(
                    Paragraph(
                        f"• {_safe_pdf_text(item)}",
                        body_style
                    )
                )
        elif isinstance(extracurricular, str):
            for line in extracurricular.splitlines():
                if line.strip():
                    clean_line = line.strip().lstrip("•-* ")
                    elements.append(
                        Paragraph(
                            f"• {_safe_pdf_text(clean_line)}",
                            body_style
                        )
                    )
        elements.append(
            Spacer(1, 5)
        )

    # =====================================================
    # LANGUAGES
    # =====================================================

    languages = data.get("languages") or personal.get("languages")
    if isinstance(languages, str):
        languages = _parse_text_list(languages)
    if languages:
        elements.append(
            Paragraph(
                "LANGUAGES",
                heading_style
            )
        )
        elements.append(
            Paragraph(
                _safe_pdf_text(" • ".join(str(lang) for lang in languages)),
                body_style
            )
        )
        elements.append(
            Spacer(1, 5)
        )

    # =====================================================
    # BUILD PDF
    # =====================================================

    document.build(elements)


    response = send_file(

        file_path,

        as_attachment=True,

        download_name="AI_Resume.pdf"

    )

    response.call_on_close(
        lambda: os.unlink(file_path)
        if os.path.exists(file_path)
        else None
    )

    return response


# =========================================================
# START SERVER
# =========================================================

if __name__ == "__main__":

    app.run(
        debug=os.getenv("FLASK_DEBUG", "").lower() in {"1", "true", "yes"}
    )
