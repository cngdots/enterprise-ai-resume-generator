# Enterprise AI Resume Generator Agent

An enterprise-oriented multi-agent Generative AI application
that analyzes candidate profiles, retrieves relevant job
requirements, optimizes resumes for ATS compatibility,
and generates professional Microsoft Word documents.

## Project Objective

Demonstrate the practical implementation of multi-agent
AI architecture, Retrieval-Augmented Generation (RAG),
secure API development, logging, monitoring, and
production engineering principles.

## Key Features

- Multi-agent AI architecture
- Google Gemini integration
- Retrieval-Augmented Generation
- Word-based job description knowledge base
- Semantic similarity search
- Candidate profile analysis
- ATS keyword matching and scoring
- AI-powered resume generation
- Existing Word resume upload
- Professional Word resume export
- Employment and project history preservation
- API key authentication
- Structured application logging
- Prometheus metrics
- Automated regression testing

## Technology Stack

- Python
- Google Gemini
- Google GenAI SDK
- FastAPI
- Uvicorn
- Pydantic
- NumPy
- Python-docx
- Prometheus
- Pytest
- GitHub

## Multi-Agent Architecture

1. Profile Analyzer Agent
2. ATS Optimization Agent
3. Resume Writer Agent
4. Reviewer Agent

The orchestrator coordinates all four agents and
retrieves relevant job description context from
the RAG knowledge base.

## RAG Implementation

Job descriptions are loaded from Word documents,
converted into text, divided into overlapping chunks,
and transformed into vector embeddings.

Relevant chunks are retrieved using cosine similarity
and supplied to the AI agents.

## Local Installation

Clone the repository:

    git clone https://github.com/YOUR_USERNAME/enterprise-ai-resume-generator.git

Navigate to the project:

    cd enterprise-ai-resume-generator

Create a Python virtual environment:

    python -m venv .venv

Activate the environment on Windows:

    .\.venv\Scripts\Activate.ps1

Install dependencies:

    python -m pip install -r requirements.txt

Create the environment configuration:

    Copy-Item .env.example .env

Update the .env file with your Gemini API key,
application API key, and supported model names.

## Start the Application

    python -m uvicorn app.main:app

Swagger UI:

    http://127.0.0.1:8000/docs

Health Check:

    http://127.0.0.1:8000/health

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /health | Application health |
| GET | /api/v1/documents | Available job descriptions |
| POST | /api/v1/resume/generate | Generate resume from JSON |
| POST | /api/v1/resume/upload | Upload and optimize resume |
| POST | /api/v1/resume/download | Download Word resume |
| GET | /metrics | Prometheus monitoring |

## Resume Optimization Workflow

1. Upload an existing Word resume.
2. Select a target job description.
3. Extract candidate profile information.
4. Retrieve relevant job requirements using RAG.
5. Execute the four AI agents.
6. Generate structured resume output.
7. Review ATS keyword coverage and recommendations.
8. Download the professional Word resume.

The Word export preserves extracted employment history,
projects, education, and certifications.

## Security

- API key-based authentication
- Environment-based secret management
- Input validation
- File type and file size validation
- Constant-time API key comparison
- Generic client-facing error messages
- Credentials excluded from source control
- In-memory Word document generation

## Logging and Observability

- Structured JSON application logs
- API request identifiers
- HTTP response status metrics
- API execution duration
- Agent execution duration and status

## Automated Testing

Run:

    python -m pytest tests/test_core.py -v

Tests cover API authentication, input validation,
document selection, Word export, RAG chunking,
and employment and project preservation.

## Limitations

- Gemini API availability and quota restrictions
- In-memory vector storage
- Job description indexing at application startup
- Word document upload only
- ATS score is a custom keyword coverage estimate
- AI-generated content requires human verification
- Final Word export is not independently AI-reviewed

## Privacy

Use synthetic or appropriately anonymized candidate
profiles when testing with external AI services.

Do not publish private resumes, credentials,
or confidential job descriptions.

## Future Enhancements

- Docker containerization
- Persistent vector database
- Web-based user interface
- PDF resume support
- Gemini retry and fallback mechanisms
- Structured employment history optimization
- Multiple job description processing
- CI/CD automation
- Cloud deployment

## Project Status

Functional local capstone application.

Containerization and production deployment are
planned as future enhancements.

## Author

LLM Axis Capstone Project

Enterprise AI Resume Generator Agent