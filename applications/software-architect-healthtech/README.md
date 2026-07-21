# Software Architect, Healthtech Application Kit

This is a reusable, public-safe packet for Software Architect roles in healthtech. It is not ready to submit unchanged because no company or job description has been supplied. Keep this tracked packet generic. Copy it to `.local/applications/<company>/<role>/<date>/`, then replace every square-bracket placeholder in that private copy with verified employer-specific context.

## Materials

- [Cover letter](cover-letter.md): a role-focused letter with explicit fields for the hiring manager, company, product, mission, and architecture priorities.
- [Recruiter outreach](recruiter-outreach.md): an email, a LinkedIn message, and a short follow-up.
- [Application answers](application-answers.md): long-form answers, short biographies, and a list of facts that still need the applicant's input.
- [Savoy architecture case study](savoy-architecture-case-study.md): a public-safe example of hands-on architecture leadership in a regulated platform.
- [Tailored resume](../../resume/tailored/software-architect-healthtech/Quang_Nguyen_Software_Architect_Healthtech_2026-07-21.pdf): the matching dated resume.

## Agent-Skill Workflow

Use these repository skills in order for each real application:

1. `job-description-analyzer` to extract responsibilities, keywords, gaps, and evidence from the job description.
2. `resume-tailor` to create a new dated target manifest without changing canonical facts.
3. `cover-letter-generator`, `application-form-filler`, and `cold-email-writer` to replace the packet's employer-specific fields.
4. `portfolio-case-study-writer` only when the role or application asks for supporting work samples.
5. `stop-slop` to remove generic phrasing while preserving facts and the applicant's voice.

Store the job description, recruiter notes, company research, compensation details, and submitted-form records under `.local/`. That directory is intentionally ignored by Git.

## Submission Checklist

1. Copy this directory to `.local/applications/<company>/<role>/<date>/`. Edit only that private copy for the application.
2. Confirm the role title, company, hiring manager or recruiter, product or mission, and one architecture priority from the current job description.
3. Replace all placeholders. Do not infer healthcare standards, certifications, work authorization, availability, compensation, team size, or performance metrics.
4. Keep the distinction between leading Savoy's Trading architecture and contributing to Custody and Payment.
5. Run `MATERIALS_ROOT=.local/applications/<company>/<role>/<date> MATERIALS_SUBMISSION=1 just verify-materials` for public-safety, unresolved-placeholder, claim, style, and length checks.
6. Run `just verify` for the resume workflow, then inspect the final PDF and every pasted application answer.
7. Keep the dated private copy as the record of what was submitted.
