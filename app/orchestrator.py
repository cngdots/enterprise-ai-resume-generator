from app.agents import (
    profile_analyzer,
    ats_optimizer,
    resume_writer,
    reviewer
)


def generate_resume(client, rag, profile):

    # Retrieve relevant job description
    context = rag.retrieve(
        query=profile["target_role"]
        + " required skills and qualifications",
        top_k=3,
        document=profile["job_document"]
    )

    if not context:
        raise ValueError("Job document not found")

    # Agent 1: Profile Analyzer
    print("Running Profile Analyzer Agent...")
    analysis = profile_analyzer(client, profile)

    # Agent 2: ATS Optimization
    print("Running ATS Optimization Agent...")
    ats = ats_optimizer(client, profile, context)

    # Agent 3: Resume Writer
    print("Running Resume Writer Agent...")
    resume = resume_writer(
        client, profile, analysis, ats, context
    )

    # Agent 4: Reviewer
    print("Running Reviewer Agent...")
    review = reviewer(client, profile, resume)

    # Combine all outputs
    return {
        "profile_analysis": analysis,
        "ats_analysis": ats,
        "resume": resume,
        "review": review,
        "sources": context
    }