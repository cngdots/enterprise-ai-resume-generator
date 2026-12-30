from pydantic import BaseModel, Field

from app.agents import (
    ProfileAnalysis,
    ResumeContent,
    ReviewResult
)


class CandidateProfile(BaseModel):

    target_role: str = Field(min_length=2)
    job_document: str = Field(min_length=1)
    years_experience: int = Field(ge=0, le=70)

    skills: list[str]
    experience: list[str]
    education: list[str]
    certifications: list[str]
    projects: list[str]


class ATSAnalysis(BaseModel):

    matched_keywords: list[str]
    missing_keywords: list[str]
    ats_score: int | None
    formatting_suggestions: list[str]


class Source(BaseModel):

    source: str
    chunk_id: int
    text: str
    score: float


class ResumeResponse(BaseModel):

    profile_analysis: ProfileAnalysis
    ats_analysis: ATSAnalysis
    resume: ResumeContent
    review: ReviewResult
    sources: list[Source]