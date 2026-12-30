from io import BytesIO

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from pydantic import BaseModel, Field

from app.agents import ResumeContent, ReviewResult
from app.schemas import CandidateProfile


# ==================================================
# 1. WORD EXPORT REQUEST SCHEMA
# ==================================================

class WordExportRequest(BaseModel):

    resume: ResumeContent
    review: ReviewResult

    # Preserve complete original candidate information
    extracted_profile: CandidateProfile | None = None

    candidate_name: str = Field(
        default="Professional Resume",
        max_length=100
    )

    contact_line: str = Field(
        default="",
        max_length=200
    )


# ==================================================
# 2. REMOVE DUPLICATE SKILLS
# ==================================================

def merge_unique(items):

    result = []
    seen = set()

    for item in items:

        cleaned = item.strip()
        key = cleaned.casefold()

        if cleaned and key not in seen:

            result.append(cleaned)
            seen.add(key)

    return result


# ==================================================
# 3. CREATE WORD RESUME
# ==================================================

def create_word_resume(data: WordExportRequest):

    document = Document()

    resume = data.resume
    original = data.extracted_profile


    # ==================================================
    # 4. PRESERVE COMPLETE ORIGINAL INFORMATION
    # ==================================================

    if original is not None:

        # Preserve ALL extracted employment records
        experience_entries = original.experience

        # Preserve ALL extracted projects
        project_entries = original.projects

        # Preserve ALL extracted education
        education_entries = original.education

        # Preserve ALL extracted certifications
        certification_entries = original.certifications

        # Preserve all original skills
        original_skill_keys = {
            skill.strip().casefold()
            for skill in original.skills
        }

        # Prioritize AI-selected skills only when
        # supported by the original candidate profile
        optimized_skills = [
            skill for skill in resume.skills
            if skill.strip().casefold()
            in original_skill_keys
        ]

        skills = merge_unique(
            optimized_skills + original.skills
        )

        target_role = original.target_role

    else:

        # Support resume generation from manual JSON
        experience_entries = resume.experience_bullets

        project_entries = resume.projects

        education_entries = resume.education

        certification_entries = resume.certifications

        skills = merge_unique(resume.skills)

        target_role = ""


    # ==================================================
    # 5. PAGE CONFIGURATION
    # ==================================================

    section = document.sections[0]

    section.page_width = Inches(8.5)
    section.page_height = Inches(11)

    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)

    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)


    # ==================================================
    # 6. NORMAL FONT CONFIGURATION
    # ==================================================

    normal_style = document.styles["Normal"]

    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(11)

    normal_style.paragraph_format.space_after = Pt(5)

    normal_style.paragraph_format.line_spacing = 1.05


    # ==================================================
    # 7. SECTION HEADING CONFIGURATION
    # ==================================================

    heading_style = document.styles["Heading 1"]

    heading_style.font.name = "Calibri"
    heading_style.font.size = Pt(13)
    heading_style.font.bold = True

    heading_style.font.color.rgb = RGBColor(
        31, 58, 95
    )

    heading_style.paragraph_format.space_before = Pt(12)

    heading_style.paragraph_format.space_after = Pt(5)

    heading_style.paragraph_format.keep_with_next = True


    # ==================================================
    # 8. BULLET STYLE CONFIGURATION
    # ==================================================

    bullet_style = document.styles["List Bullet"]

    bullet_style.font.name = "Calibri"
    bullet_style.font.size = Pt(11)

    bullet_style.paragraph_format.space_after = Pt(4)

    bullet_style.paragraph_format.line_spacing = 1.05


    # ==================================================
    # 9. CANDIDATE NAME
    # ==================================================

    title = document.add_paragraph()

    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    name_run = title.add_run(data.candidate_name)

    name_run.bold = True

    name_run.font.size = Pt(22)

    name_run.font.color.rgb = RGBColor(
        31, 58, 95
    )


    # ==================================================
    # 10. TARGET JOB ROLE
    # ==================================================

    if target_role:

        role = document.add_paragraph()

        role.alignment = WD_ALIGN_PARAGRAPH.CENTER

        role_run = role.add_run(target_role)

        role_run.bold = True

        role_run.font.size = Pt(13)


    # ==================================================
    # 11. CONTACT INFORMATION
    # ==================================================

    if data.contact_line:

        contact = document.add_paragraph(
            data.contact_line
        )

        contact.alignment = WD_ALIGN_PARAGRAPH.CENTER


    # ==================================================
    # 12. REVIEW STATUS
    # ==================================================

    if not data.review.approved:

        warning = document.add_paragraph()

        warning.alignment = WD_ALIGN_PARAGRAPH.CENTER

        warning_run = warning.add_run(
            "DRAFT - REQUIRES REVIEW"
        )

        warning_run.bold = True

        warning_run.font.color.rgb = RGBColor(
            192, 0, 0
        )


    # ==================================================
    # 13. COMMON FORMATTING FUNCTIONS
    # ==================================================

    def add_heading(title):

        document.add_heading(
            title,
            level=1
        )


    def add_bullet(text):

        cleaned = text.strip().lstrip("-• ").strip()

        if cleaned:

            document.add_paragraph(
                cleaned,
                style="List Bullet"
            )


    def add_record(text):

        lines = [
            line.strip()
            for line in text.splitlines()
            if line.strip()
        ]

        if not lines:

            return

        # Format grouped employment and project records
        if len(lines) > 1:

            record_heading = document.add_paragraph()

            record_heading.paragraph_format.space_before = Pt(8)

            record_heading.paragraph_format.space_after = Pt(4)

            record_heading.paragraph_format.keep_with_next = True

            record_heading.add_run(
                lines[0]
            ).bold = True

            # Preserve every remaining line
            for line in lines[1:]:

                add_bullet(line)

        else:

            # Handle single-line employment records
            if "|" in lines[0]:

                paragraph = document.add_paragraph()

                paragraph.add_run(
                    lines[0]
                ).bold = True

            else:

                add_bullet(lines[0])


    def add_section(title, items):

        if not items:

            return

        add_heading(title)

        # Process EVERY entry without truncation
        for item in items:

            add_record(item)


    # ==================================================
    # 14. AI OPTIMIZED PROFESSIONAL SUMMARY
    # ==================================================

    if resume.professional_summary:

        add_heading("Professional Summary")

        document.add_paragraph(
            resume.professional_summary
        )


    # ==================================================
    # 15. COMPLETE TECHNICAL SKILLS
    # ==================================================

    if skills:

        add_heading("Technical Skills")

        document.add_paragraph(
            ", ".join(skills)
        )


    # ==================================================
    # 16. COMPLETE PROFESSIONAL EXPERIENCE
    # ==================================================

    add_section(
        "Professional Experience",
        experience_entries
    )


    # ==================================================
    # 17. COMPLETE PROJECT HISTORY
    # ==================================================

    add_section(
        "Projects",
        project_entries
    )


    # ==================================================
    # 18. COMPLETE EDUCATION
    # ==================================================

    add_section(
        "Education",
        education_entries
    )


    # ==================================================
    # 19. COMPLETE CERTIFICATIONS
    # ==================================================

    add_section(
        "Certifications",
        certification_entries
    )


    # ==================================================
    # 20. DOCUMENT METADATA
    # ==================================================

    document.core_properties.title = (
        data.candidate_name + " - Resume"
    )

    document.core_properties.subject = (
        "AI Optimized Professional Resume"
    )

    document.core_properties.author = (
        data.candidate_name
    )


    # ==================================================
    # 21. GENERATE WORD DOCUMENT IN MEMORY
    # ==================================================

    buffer = BytesIO()

    document.save(buffer)

    buffer.seek(0)


    # ==================================================
    # 22. RETURN GENERATED WORD DOCUMENT
    # ==================================================

    return buffer.getvalue()
