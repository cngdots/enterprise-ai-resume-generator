import os
import secrets
import logging
import time
import uuid

from contextlib import asynccontextmanager

from dotenv import load_dotenv
from google import genai

from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    Request,
    Response,
    File,
    Form,
    UploadFile
)

from fastapi.security import APIKeyHeader
from fastapi.responses import RedirectResponse

from prometheus_client import (
    generate_latest,
    CONTENT_TYPE_LATEST
)

# Application modules
from app.rag import RAGEngine
from app.orchestrator import generate_resume

from app.schemas import (
    CandidateProfile,
    ResumeResponse
)

from app.monitoring import (
    REQUEST_COUNT,
    REQUEST_DURATION,
    log_event
)

from app.resume_upload import (
    extract_resume_text,
    extract_candidate_profile,
    UploadResumeResponse,
    MAX_FILE_SIZE
)

from app.resume_export import (
    WordExportRequest,
    create_word_resume
)


# ==================================================
# 1. ENVIRONMENT CONFIGURATION
# ==================================================

load_dotenv()

logger = logging.getLogger("uvicorn.error")

APP_API_KEY = os.getenv("APP_API_KEY", "")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")


# ==================================================
# 2. APPLICATION STARTUP AND RAG INITIALIZATION
# ==================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    if not GEMINI_API_KEY or not APP_API_KEY:

        raise RuntimeError(
            "Required API keys are missing in .env"
        )

    log_event("application_starting")

    print("Initializing Resume Generator...")

    app.state.client = genai.Client(
        api_key=GEMINI_API_KEY
    )

    # Initialize RAG engine
    app.state.rag = RAGEngine()

    # Build vector index
    count = app.state.rag.build_index()

    log_event(
        "rag_index_created",
        indexed_chunks=count
    )

    print("Total chunks indexed:", count)
    print("Application ready!")

    try:

        yield

    finally:

        log_event("application_stopped")


# ==================================================
# 3. FASTAPI APPLICATION
# ==================================================

app = FastAPI(
    title="Enterprise AI Resume Generator",
    description=(
        "Enterprise Multi-Agent AI Resume Generator "
        "and Optimizer using Gemini, RAG and FastAPI"
    ),
    version="1.0.0",
    lifespan=lifespan
)


# ==================================================
# 4. API KEY AUTHENTICATION
# ==================================================

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


def verify_api_key(
    api_key: str | None = Depends(api_key_header)
):

    if not APP_API_KEY:

        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured"
        )

    if not api_key or not secrets.compare_digest(
        api_key.encode(),
        APP_API_KEY.encode()
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key"
        )

    return True


# ==================================================
# 5. REQUEST LOGGING AND MONITORING
# ==================================================

@app.middleware("http")
async def monitor_requests(
    request: Request,
    call_next
):

    request_id = str(uuid.uuid4())

    request.state.request_id = request_id

    start = time.perf_counter()

    status = 500

    try:

        response = await call_next(request)

        status = response.status_code

        response.headers["X-Request-ID"] = request_id

        # Avoid caching resume-related responses
        if request.url.path.startswith(
            "/api/v1/resume/"
        ):
            response.headers["Cache-Control"] = "no-store"

        return response

    finally:

        duration = time.perf_counter() - start

        REQUEST_COUNT.labels(
            method=request.method,
            status=str(status)
        ).inc()

        REQUEST_DURATION.observe(duration)

        log_event(
            "api_request",
            request_id=request_id,
            method=request.method,
            status=status,
            duration_seconds=round(duration, 3)
        )


# ==================================================
# 6. COMMON DOCUMENT FUNCTIONS
# ==================================================

def get_documents():

    return sorted({
        item["source"]
        for item in app.state.rag.vector_store
    })


def find_document(job_document):

    return next(
        (
            name for name in get_documents()

            if name.strip().casefold()
            == job_document.strip().casefold()
        ),
        None
    )


# ==================================================
# 7. HOME PAGE - REDIRECT TO SWAGGER
# ==================================================

@app.get("/", include_in_schema=False)
def home():

    return RedirectResponse(url="/docs")


# ==================================================
# 8. HEALTH CHECK ENDPOINT
# ==================================================

@app.get(
    "/health",
    tags=["System"]
)
def health():

    return {
        "status": "healthy",
        "application": "AI Resume Generator",
        "version": "1.0.0"
    }


# ==================================================
# 9. LIST AVAILABLE JOB DESCRIPTIONS
# ==================================================

@app.get(
    "/api/v1/documents",
    tags=["Knowledge Base"],
    dependencies=[Depends(verify_api_key)]
)
def documents():

    return {
        "documents": get_documents()
    }


# ==================================================
# 10. GENERATE RESUME FROM CANDIDATE JSON
# ==================================================

@app.post(
    "/api/v1/resume/generate",
    tags=["Resume Generator"],
    response_model=ResumeResponse,
    dependencies=[Depends(verify_api_key)]
)
def resume_endpoint(
    profile: CandidateProfile
):

    data = profile.model_dump()

    # Validate profile size
    if len(profile.model_dump_json()) > 50000:

        raise HTTPException(
            status_code=413,
            detail="Candidate profile too large"
        )

    # Validate selected JD
    selected = find_document(
        profile.job_document
    )

    if selected is None:

        raise HTTPException(
            status_code=404,
            detail="Selected job document not found"
        )

    data["job_document"] = selected

    try:

        log_event("resume_generation_started")

        result = generate_resume(
            app.state.client,
            app.state.rag,
            data
        )

        return result

    except Exception as error:

        logger.error(
            "Resume generation failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=502,
            detail="Resume generation failed"
        ) from None


# ==================================================
# 11. UPLOAD AND OPTIMIZE EXISTING WORD RESUME
# ==================================================

@app.post(
    "/api/v1/resume/upload",
    tags=["Resume Generator"],
    response_model=UploadResumeResponse,
    dependencies=[Depends(verify_api_key)]
)
def upload_resume(

    file: UploadFile = File(...),

    target_role: str = Form(
        ...,
        min_length=2,
        max_length=200
    ),

    job_document: str = Form(
        ...,
        max_length=200
    ),

    years_experience: int = Form(
        ...,
        ge=0,
        le=70
    )

):

    try:

        # Validate file extension
        if not (
            file.filename or ""
        ).lower().endswith(".docx"):

            raise HTTPException(
                status_code=400,
                detail="Only .docx files are supported"
            )

        # Validate selected job description
        selected = find_document(
            job_document
        )

        if selected is None:

            raise HTTPException(
                status_code=404,
                detail="Job document not found"
            )

        # Read uploaded resume
        file_bytes = file.file.read(
            MAX_FILE_SIZE + 1
        )

        # Validate file size
        if len(file_bytes) > MAX_FILE_SIZE:

            raise HTTPException(
                status_code=413,
                detail="Resume exceeds 2 MB limit"
            )

        # Extract text from Word document
        resume_text = extract_resume_text(
            file_bytes
        )

        log_event("resume_text_extracted")

    except HTTPException:

        raise

    except Exception:

        raise HTTPException(
            status_code=400,
            detail="Invalid or unreadable Word resume"
        ) from None

    finally:

        file.file.close()

    # Extract candidate profile and optimize resume
    try:

        log_event(
            "candidate_profile_extraction_started"
        )

        profile = extract_candidate_profile(
            app.state.client,
            resume_text,
            target_role,
            selected,
            years_experience
        )

        log_event(
            "candidate_profile_extraction_completed"
        )

        # Execute existing four-agent workflow
        result = generate_resume(
            app.state.client,
            app.state.rag,
            profile
        )

        # Include extracted candidate information
        result["extracted_profile"] = profile

        log_event(
            "resume_optimization_completed"
        )

        return result

    except Exception as error:

        logger.error(
            "Resume optimization failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=502,
            detail="Resume optimization failed"
        ) from None


# ==================================================
# 12. DOWNLOAD GENERATED WORD RESUME
# ==================================================

@app.post(
    "/api/v1/resume/download",
    tags=["Resume Generator"],
    dependencies=[Depends(verify_api_key)],
    response_class=Response,

    responses={
        200: {
            "description": "Download generated Word resume",
            "content": {
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document": {
                    "schema": {
                        "type": "string",
                        "format": "binary"
                    }
                }
            }
        }
    }
)
def download_resume(
    data: WordExportRequest
):

    try:

        # Generate Word document in memory
        word_file = create_word_resume(data)

        log_event(
            "word_resume_generated"
        )

        return Response(

            content=word_file,

            media_type=(
                "application/vnd.openxmlformats-"
                "officedocument.wordprocessingml.document"
            ),

            headers={
                "Content-Disposition":
                    "attachment; filename=optimized_resume.docx",

                "Cache-Control":
                    "no-store"
            }
        )

    except Exception as error:

        logger.error(
            "Word resume generation failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Word resume generation failed"
        ) from None


# ==================================================
# 13. PROMETHEUS MONITORING ENDPOINT
# ==================================================

@app.get(
    "/metrics",
    tags=["Monitoring"],
    dependencies=[Depends(verify_api_key)]
)
def metrics():

    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )