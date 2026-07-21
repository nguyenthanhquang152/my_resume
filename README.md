# Career Materials

This repository maintains Quang Nguyễn's public CV variants. The root [`Detailed_Resume.pdf`](Detailed_Resume.pdf) is the current published résumé.

Private application records, recruiter notes, compensation details, and company-specific research belong under `.local/`, which Git ignores.

## Structure

```text
resume/
  data/career.json                        # Canonical facts with stable IDs
  targets/                                # Job-specific fact selections and ordering
  current-target.txt                      # Explicit target selected by the build
  design.yaml                             # Shared ATS-friendly RenderCV design
  settings.yaml                           # Shared deterministic output settings
  tailored/                               # Immutable dated application PDFs
  archive/                                # Superseded public résumé versions
applications/
  software-architect-healthtech/          # Public-safe application packet
scripts/resume.py                         # RenderCV input generator and PDF verifier
scripts/materials.py                      # Application-material contract verifier
Justfile                                  # Discoverable render, test, verify, and publish recipes
build/                                    # Generated sources and QA artifacts, ignored
Detailed_Resume.pdf                       # Current published résumé
```

Career facts live once in `resume/data/career.json`. A target manifest references headline, summary, experience, achievement, skill, and education IDs; the build generates RenderCV input from those selections. This prevents a tailored version from silently changing employer details, dates, or achievement wording.

## Toolchain

- Python 3.11+
- just 1.47+
- RenderCV 2.8
- Typst 0.15
- Poppler (`pdfinfo`, `pdffonts`, `pdftotext`, and `pdftoppm`)

## Commands

```bash
just render-master
just render-tailored
just test
just verify-materials
just verify
just publish
```

Run `just` or `just --list` to discover the available recipes. `just verify-materials` checks the public application kit for required sections, explicit placeholders, unsupported claims, sensitive implementation details, generic prose, and length limits. `just test` exercises both the material contracts and the resume's identity, date, ordering, and path-containment guards. `just verify` runs those checks, renders only under `build/`, and asserts every selected resume fact, identity and contact link, employment and education dates, two-page A4 layout, PDF tagging, embedded Unicode fonts, full ATS reading order, and independent Typst text parity. It does not modify a published file.

`just publish` runs verification first, writes the dated PDF under `resume/tailored/`, and updates `Detailed_Resume.pdf`. It refuses to replace a different dated PDF. Create a new target for a new application; `ALLOW_OVERWRITE=1 just publish` is reserved for correcting an unsubmitted draft.

Agents in an RTK-managed workspace may prefix the outer command, for example `rtk just verify`; the public recipes use standard tools directly.

## Update Workflow

1. Add or correct verified facts in `resume/data/career.json` under stable IDs.
2. Create a dated manifest under `resume/targets/` that selects relevant IDs.
3. Point `resume/current-target.txt` at that manifest.
4. Run `just verify`, then inspect the generated PDF and page images in `build/`.
5. Run `just publish` only after verification and visual review.
6. Keep each submitted dated PDF unchanged; create a new target for later applications.
7. Check staged files for private data before committing or pushing.

## Application Workflow

The current [Software Architect, healthtech application kit](applications/software-architect-healthtech/README.md) includes a cover letter, recruiter outreach, reusable application answers, a public-safe Savoy architecture case study, and the matching tailored resume. The prose is intentionally role-level until a company and job description are provided.

Keep company research and submitted answers under `.local/`. For each application, copy the generic kit to `.local/applications/<company>/<role>/<date>/`, use the skills and checklist in the kit, replace every placeholder in that private copy with verified context, and create a new dated resume target when needed. Run `MATERIALS_ROOT=.local/applications/<company>/<role>/<date> MATERIALS_SUBMISSION=1 just verify-materials` before copying content into an application form.
