# Source Code Appendix — AI Resume Generator

This appendix contains selected excerpts from the implementation in this repository. The excerpts are shortened for readability; consult the linked source files for complete implementations.

Repository: https://github.com/riyariarora-bit/ai_resume_generator

## 1. Flask application initialization
**Source:** `app.py` (around lines 39–44)

```python
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "resume-generator-dev-secret")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024 + 64 * 1024

DB_PATH = os.path.join(os.path.dirname(__file__), "resume_generator.db")
API_KEY = os.getenv("GEMINI_API_KEY")
```

**Explanation:** The Flask application is initialized, a session secret is configured, the maximum request size is restricted, and the SQLite database location and Gemini API key are read from the environment.

## 2. User registration and login
**Source:** `app.py` (around lines 662–723)

```python
@app.route("/auth/register", methods=["POST"])
def register_user():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", "")).strip()

    if not name or not email or not password:
        return jsonify({"error": "Name, email and password are required."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long."}), 400

    # Check whether the account already exists, then store a password hash.
    ...
```

**Explanation:** The registration endpoint accepts JSON data, validates required fields and password length, checks for an existing account and stores a hashed password in the SQLite database. The corresponding `/auth/login` endpoint verifies the supplied password, applies a failed-login attempt limit and establishes a Flask session.

## 3. Frontend authentication request
**Source:** `static/script.js` (around lines 67–96)

```javascript
const endpoint = authMode === "register" ? "/auth/register" : "/auth/login";
const payload = authMode === "register"
    ? { name, email, password }
    : { email, password };

const response = await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
});
const result = await response.json();
if (!response.ok) throw new Error(result.error || "Authentication failed.");
```

**Explanation:** JavaScript sends the registration or login details to the relevant Flask endpoint using the Fetch API. The response is parsed as JSON and error messages are handled by the interface.

## 4. AI-assisted resume generation endpoint
**Source:** `app.py` (around lines 976 onwards)

```python
@app.route("/generate", methods=["POST"])
def generate_resume():
    data = request.get_json(silent=True) or {}
    validation_error = _validate_payload(data)
    if validation_error:
        return jsonify({"error": validation_error}), 400

    name = data.get("name", "")
    target_role = data.get("target_role", "")
    education = data.get("education", "")
    skills = data.get("skills", "")
    projects = data.get("projects", "")
    job_description = data.get("job_description", "")

    # The remaining function prepares the prompt, requests AI output,
    # normalizes the response and returns the generated resume as JSON.
    ...
```

**Explanation:** The endpoint receives resume information and a target job description, validates the payload, prepares the generation workflow and returns structured resume data. The application includes a fallback resume-generation path when AI generation is unavailable.

## 5. Gemini request helper
**Source:** `app.py` (around lines 214–225)

```python
def ask_ai(prompt):
    if model is None:
        return None

    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        print("AI ERROR:", e)
        return None
```

**Explanation:** This helper sends a prompt to the configured Gemini model. It returns the generated text when successful and returns `None` when the model is unavailable or an error occurs, allowing the calling workflow to use its fallback logic.

## 6. Resume export to Word and PDF
**Source:** `app.py` (around lines 1318–1335)

```python
@app.route("/download/docx", methods=["POST"])
def download_docx():
    data = request.get_json(silent=True) or {}
    return send_file(
        _docx_bytes(_plain_resume_text(data)),
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        as_attachment=True,
        download_name="AI_Resume.docx"
    )

@app.route("/download", methods=["POST"])
def download_pdf():
    data = request.get_json()
    # Creates a PDF file and returns it as a downloadable attachment.
    ...
```

**Explanation:** The Word endpoint converts the resume content into DOCX bytes and returns it as a downloadable file. The PDF endpoint builds a formatted PDF and sends it as an attachment.

## 7. Frontend live preview and resume form
**Source:** `templates/index.html` and `static/script.js`

The builder page contains structured fields for personal details, education, skills, projects, experience, certifications, activities, languages, summary, target role and job description. Its preview area contains corresponding elements such as `previewName`, `previewContact`, `previewSummary`, `previewSkills` and `previewEducation`. JavaScript collects the form values and updates the preview as the user edits the form.

**Explanation:** The HTML defines the input form and preview structure, while the JavaScript handles form collection, template selection, preview refresh and communication with Flask.

## 8. Resume import and saved resume management
**Source:** `app.py` (`/import-resume`, `/drafts`, `/api/resumes` routes), `static/script.js`

The backend supports importing text-based PDF, DOCX, TXT and Markdown resume files, with file-type and size checks. The application also provides endpoints for saving drafts and creating/updating named resume records and versions in SQLite.

**Explanation:** These functions allow a user to bring existing resume information into the builder and preserve resume drafts or successive versions for later editing.

## Source file references
- Backend: [app.py](https://github.com/riyariarora-bit/ai_resume_generator/blob/main/app.py)
- Frontend logic: [static/script.js](https://github.com/riyariarora-bit/ai_resume_generator/blob/main/static/script.js)
- Resume builder interface: [templates/index.html](https://github.com/riyariarora-bit/ai_resume_generator/blob/main/templates/index.html)
- Login interface: [templates/login.html](https://github.com/riyariarora-bit/ai_resume_generator/blob/main/templates/login.html)
- Resume tools interface: [templates/tools.html](https://github.com/riyariarora-bit/ai_resume_generator/blob/main/templates/tools.html)

**Note for the report:** These are selected excerpts, not the complete source code. Replace each ellipsis with a short exact block from the referenced source if the submission rubric requires complete executable snippets. Do not describe an unverified test as passed.
