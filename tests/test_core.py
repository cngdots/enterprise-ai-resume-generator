from io import BytesIO

import pytest

from docx import Document
from fastapi.testclient import TestClient

from app import main
from app.rag import chunk_text


# ==================================================
# TEST CONFIGURATION
# ==================================================

TEST_API_KEY = "test-secret-key"

HEADERS = {
    "X-API-Key": TEST_API_KEY
}

DOCUMENTS = [
    "network automation engineer.docx",
    "Forword deployment engineer.docx"
]


@pytest.fixture
def client(monkeypatch):

    monkeypatch.setattr(
        main,
        "APP_API_KEY",
        TEST_API_KEY
    )

    monkeypatch.setattr(
        main,
        "get_documents",
        lambda: DOCUMENTS
    )

    # Skip live startup and Gemini initialization
    test_client = TestClient(main.app)

    yield test_client

    test_client.close()


def candidate_profile():

    return {
        "target_role": "Senior Network AI Engineer",
        "job_document": DOCUMENTS[0],
        "years_experience": 15,
        "skills": ["Python", "Ansible"],
        "experience": [
            "Company A | Senior Engineer | 2020-Present",
            "Company B | Network Engineer | 2015-2020",
            "Company C | Network Analyst | 2011-2015"
        ],
        "education": [
            "Bachelor of Engineering"
        ],
        "certifications": ["CCNA"],
        "projects": [
            "Network Automation Project",
            "SD-WAN Migration Project",
            "AI Troubleshooting Project"
        ]
    }


def export_payload():

    return {
        "candidate_name": "Test Candidate",
        "contact_line": "",
        "resume": {
            "professional_summary":
                "Experienced network engineer.",
            "experience_bullets": [
                "Developed network automation solutions."
            ],
            "skills": ["Python", "Ansible"],
            "education": [
                "Bachelor of Engineering"
            ],
            "certifications": ["CCNA"],
            "projects": [
                "Network Automation Project"
            ]
        },
        "review": {
            "approved": True,
            "issues": [],
            "suggestions": []
        }
    }


# ==================================================
# TEST 1: RAG CHUNKING
# ==================================================

def test_chunking():

    text = " ".join(
        f"word{i}" for i in range(300)
    )

    chunks = chunk_text(
        text,
        chunk_size=150,
        overlap=30
    )

    assert len(chunks) == 3

    assert len(chunks[0].split()) == 150

    assert (
        chunks[0].split()[-30:]
        == chunks[1].split()[:30]
    )


# ==================================================
# TEST 2: HEALTH CHECK
# ==================================================

def test_health(client):

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"


# ==================================================
# TEST 3: UNAUTHORIZED ACCESS
# ==================================================

def test_unauthorized(client):

    response = client.get(
        "/api/v1/documents"
    )

    assert response.status_code == 401


# ==================================================
# TEST 4: AUTHORIZED DOCUMENT LIST
# ==================================================

def test_documents(client):

    response = client.get(
        "/api/v1/documents",
        headers=HEADERS
    )

    assert response.status_code == 200

    assert len(
        response.json()["documents"]
    ) == 2


# ==================================================
# TEST 5: INVALID EXPERIENCE INPUT
# ==================================================

def test_invalid_experience(client):

    payload = candidate_profile()

    payload["years_experience"] = -5

    response = client.post(
        "/api/v1/resume/generate",
        headers=HEADERS,
        json=payload
    )

    assert response.status_code == 422


# ==================================================
# TEST 6: UNKNOWN JOB DOCUMENT
# ==================================================

def test_unknown_document(client):

    payload = candidate_profile()

    payload["job_document"] = "unknown.docx"

    response = client.post(
        "/api/v1/resume/generate",
        headers=HEADERS,
        json=payload
    )

    assert response.status_code == 404


# ==================================================
# TEST 7: INVALID RESUME FILE TYPE
# ==================================================

def test_invalid_upload(client):

    response = client.post(
        "/api/v1/resume/upload",
        headers=HEADERS,
        files={
            "file": (
                "resume.pdf",
                b"test content",
                "application/pdf"
            )
        },
        data={
            "target_role": "Network Engineer",
            "job_document": DOCUMENTS[0],
            "years_experience": 15
        }
    )

    assert response.status_code == 400


# ==================================================
# TEST 8: WORD RESUME DOWNLOAD
# ==================================================

def test_word_download(client):

    response = client.post(
        "/api/v1/resume/download",
        headers=HEADERS,
        json=export_payload()
    )

    assert response.status_code == 200

    assert "optimized_resume.docx" in (
        response.headers["content-disposition"]
    )

    document = Document(
        BytesIO(response.content)
    )

    text = "\n".join(
        p.text for p in document.paragraphs
    )

    assert "Test Candidate" in text

    assert "Python" in text


# ==================================================
# TEST 9: PRESERVE ALL EMPLOYERS AND PROJECTS
# ==================================================

def test_complete_employment_and_projects(client):

    payload = export_payload()

    # Original profile contains more jobs and projects
    # than the AI-generated resume
    original = candidate_profile()

    payload["extracted_profile"] = original

    response = client.post(
        "/api/v1/resume/download",
        headers=HEADERS,
        json=payload
    )

    assert response.status_code == 200

    document = Document(
        BytesIO(response.content)
    )

    text = "\n".join(
        p.text for p in document.paragraphs
    )

    for experience in original["experience"]:

        assert experience in text

    for project in original["projects"]:

        assert project in text

    assert "Experienced network engineer." in text
