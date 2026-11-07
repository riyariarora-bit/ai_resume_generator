from io import BytesIO
import sys
import types
from zipfile import ZIP_DEFLATED, ZipFile

from reportlab.pdfgen.canvas import Canvas

fake_genai = types.ModuleType("google.generativeai")
fake_genai.configure = lambda *args, **kwargs: None
fake_genai.GenerativeModel = lambda *args, **kwargs: None
sys.modules.setdefault("google.generativeai", fake_genai)

import app


def _pdf_resume():
    output = BytesIO()
    canvas = Canvas(output)
    text = canvas.beginText(50, 780)
    for line in (
        "Asha Patel | asha@example.com | +91 98765 43210",
        "PROFESSIONAL SUMMARY",
        "Python developer with backend experience.",
        "SKILLS",
        "Python, Flask, SQL",
        "EDUCATION",
        "B.Tech Computer Science",
    ):
        text.textLine(line)
    canvas.drawText(text)
    canvas.save()
    return output.getvalue()


def _docx_resume():
    document = b"""<?xml version="1.0" encoding="UTF-8"?>
    <w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
      <w:body>
        <w:p><w:r><w:t>Riya Sharma</w:t></w:r></w:p>
        <w:p><w:r><w:t>SKILLS</w:t></w:r></w:p>
        <w:p><w:r><w:t>Python, SQL</w:t></w:r></w:p>
      </w:body>
    </w:document>"""
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", document)
    return output.getvalue()


def test_import_resume_extracts_pdf_fields():
    response = app.app.test_client().post(
        "/import-resume",
        data={"resume": (BytesIO(_pdf_resume()), "resume.pdf")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    profile = response.get_json()["profile"]
    assert profile["name"] == "Asha Patel"
    assert profile["email"] == "asha@example.com"
    assert profile["phone"] == "+91 98765 43210"
    assert "Python, Flask, SQL" in profile["skills"]
    assert "B.Tech Computer Science" in profile["education"]


def test_import_resume_extracts_docx_fields():
    response = app.app.test_client().post(
        "/import-resume",
        data={"resume": (BytesIO(_docx_resume()), "resume.docx")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    profile = response.get_json()["profile"]
    assert profile["name"] == "Riya Sharma"
    assert profile["skills"] == "Python, SQL"


def test_import_resume_accepts_pasted_resume_text():
    response = app.app.test_client().post(
        "/import-resume",
        json={"text": "Mina Shah\nSKILLS\nPython, Flask"},
    )

    assert response.status_code == 200
    assert response.get_json()["profile"]["name"] == "Mina Shah"


def test_import_resume_rejects_unsupported_file():
    response = app.app.test_client().post(
        "/import-resume",
        data={"resume": (BytesIO(b"data"), "resume.exe")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
