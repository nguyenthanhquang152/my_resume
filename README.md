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
scripts/resume.py                         # RenderCV input generator and PDF verifier
build/                                    # Generated sources and QA artifacts, ignored
Detailed_Resume.pdf                       # Current published résumé
```

Career facts live once in `resume/data/career.json`. A target manifest references headline, summary, experience, achievement, skill, and education IDs; the build generates RenderCV input from those selections. This prevents a tailored version from silently changing employer details, dates, or achievement wording.

## Toolchain

- Python 3.11+
- GNU Make
- RenderCV 2.8
- Typst 0.15
- Poppler (`pdfinfo`, `pdffonts`, `pdftotext`, and `pdftoppm`)

## Commands

```bash
make render-master
make render-tailored
make test
make verify
make publish
```

`make test` exercises the identity, date, ordering, and path-containment regression guards. `make verify` renders only under `build/` and asserts every selected fact, identity and contact links, employment and education dates, two-page A4 layout, PDF tagging, embedded Unicode fonts, full ATS reading order, and independent Typst text parity. It does not modify a published file.

`make publish` runs verification first, writes the dated PDF under `resume/tailored/`, and updates `Detailed_Resume.pdf`. It refuses to replace a different dated PDF. Create a new target for a new application; `ALLOW_OVERWRITE=1` is reserved for correcting an unsubmitted draft.

Agents in an RTK-managed workspace may prefix the outer command, for example `rtk make verify`; the public Make recipes use standard tools directly.

## Update Workflow

1. Add or correct verified facts in `resume/data/career.json` under stable IDs.
2. Create a dated manifest under `resume/targets/` that selects relevant IDs.
3. Point `resume/current-target.txt` at that manifest.
4. Run `make verify`, then inspect the generated PDF and page images in `build/`.
5. Run `make publish` only after verification and visual review.
6. Keep each submitted dated PDF unchanged; create a new target for later applications.
7. Check staged files for private data before committing or pushing.
