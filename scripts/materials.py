#!/usr/bin/env python3
"""Verify the public application kit against its fact and style contracts."""

from __future__ import annotations

import argparse
import calendar
import json
import re
import sys
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
CAREER_FILE = REPOSITORY_ROOT / "resume" / "data" / "career.json"
TARGET_FILE = (
    REPOSITORY_ROOT
    / "resume"
    / "targets"
    / "software-architect-healthtech-2026-07-21.json"
)
APPLICATION_ROOT = (
    REPOSITORY_ROOT / "applications" / "software-architect-healthtech"
)
REQUIRED_FILES = {
    "README.md",
    "cover-letter.md",
    "recruiter-outreach.md",
    "application-answers.md",
    "savoy-architecture-case-study.md",
}
ALLOWED_PLACEHOLDERS = {
    "Company Name",
    "Date",
    "Hiring Manager Name",
    "Hiring Manager Name or Company Name Recruiting Team",
    "Hiring Manager Title",
    "Recipient Name",
    "Recruiter Name",
    "Role Title",
    "State your verified remote, relocation, or work-authorization position if it matters for this role.",
    "Write one specific observation from the company website or job description in your own words.",
    "add a verified location or work-arrangement note if relevant",
    "one factual link between the requirement and your background",
    "priority from the job description",
    "product or technical program",
    "role need",
    "specific architecture challenge or first-year priority from the job description",
    "specific architecture priority from the job description",
    "specific company initiative",
    "specific company or product observation",
    "specific connection between that company priority and the role",
    "specific connection to the architecture problem named in the role",
    "specific healthtech product or mission",
    "specific observation from company research",
    "specific product or architecture priority from the job description",
    "specific product or mission",
    "specific requirement from the job description",
    "specific team need",
    "specific team or product",
    "verified architecture challenge from the job description or public materials",
    "verified user or operational outcome",
}
SLOP_PHRASES = {
    "I am writing to apply",
    "I am thrilled",
    "I am excited to apply",
    "cutting-edge",
    "dynamic team",
    "ever-evolving",
    "game-changer",
    "innovative company",
    "passionate about",
    "proven track record",
    "results-driven",
    "testament to",
    "this isn't just",
}
SENSITIVE_PATTERNS = {
    "private filesystem path": re.compile(r"(?:/home/|[A-Za-z]:\\Users\\)"),
    "credential-like assignment": re.compile(
        r"(?i)(?:api[_ -]?key|password|secret|token)\s*[:=]\s*[^\s`]+"
    ),
    "Git commit hash": re.compile(r"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])"),
    "internal endpoint": re.compile(
        r"(?i)(?:https?://(?:localhost|[^\s/]*internal[^\s/]*)|/(?:internal|admin)/[A-Za-z0-9_./{}:-]+)"
    ),
}
WORD_PATTERN = re.compile(r"\b[\w]+(?:[+./'-][\w]+)*\b", re.UNICODE)
PLACEHOLDER_PATTERN = re.compile(r"\[([^\]\n]+)\](?!\()")


class MaterialError(RuntimeError):
    """Raised when public application material violates its contract."""


def load_json(path: Path) -> dict[str, object]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise MaterialError(f"Missing canonical data: {path}") from exc
    except json.JSONDecodeError as exc:
        raise MaterialError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise MaterialError(f"Expected a JSON object in {path}")
    return value


def require_nested_text(container: dict[str, object], *keys: str) -> str:
    current: object = container
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            raise MaterialError(f"Missing canonical field: {'.'.join(keys)}")
        current = current[key]
    if not isinstance(current, str) or not current:
        raise MaterialError(f"Canonical field must be text: {'.'.join(keys)}")
    return current


def word_count(text: str) -> int:
    return len(WORD_PATTERN.findall(text))


def prose(text: str) -> str:
    lines = []
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        if line.lstrip().startswith("<!--"):
            continue
        if line.startswith("**Intended length:**"):
            continue
        lines.append(line)
    return "\n".join(lines)


def section(text: str, heading: str) -> str:
    pattern = re.compile(
        rf"^##\s+{re.escape(heading)}\s*$\n(.*?)(?=^##\s+|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(text)
    if not match:
        raise MaterialError(f"Missing section: {heading}")
    return match.group(1).strip()


def assert_word_range(label: str, text: str, minimum: int, maximum: int) -> None:
    actual = word_count(prose(text))
    if not minimum <= actual <= maximum:
        raise MaterialError(
            f"{label} must contain {minimum}-{maximum} words; found {actual}"
        )


def assert_common_contract(
    path: Path,
    text: str,
    forbidden_terms: list[str],
    allow_placeholders: bool,
) -> None:
    text_without_required_subject = text.replace(
        "Subject: Quick intro — Quang Nguyễn", "Subject: Quick intro, Quang Nguyễn"
    )
    if "—" in text_without_required_subject:
        raise MaterialError(f"{path.name} contains an em dash")
    lowered = text.casefold()
    for phrase in sorted(SLOP_PHRASES):
        if phrase.casefold() in lowered:
            raise MaterialError(f"{path.name} contains generic phrase: {phrase}")
    for term in forbidden_terms:
        if term.casefold() in lowered:
            raise MaterialError(f"{path.name} contains unsupported claim: {term}")
    for label, pattern in SENSITIVE_PATTERNS.items():
        if pattern.search(text):
            raise MaterialError(f"{path.name} contains {label}")

    placeholders = {
        match.group(1) for match in PLACEHOLDER_PATTERN.finditer(text)
    }
    unknown = sorted(placeholders - ALLOWED_PLACEHOLDERS)
    if unknown:
        raise MaterialError(
            f"{path.name} contains unknown placeholders: {', '.join(unknown)}"
        )
    known_placeholders = {
        placeholder
        for placeholder in ALLOWED_PLACEHOLDERS
        if f"[{placeholder}]" in text
    }
    unresolved_placeholders = placeholders | known_placeholders
    if unresolved_placeholders and not allow_placeholders:
        raise MaterialError(
            f"{path.name} contains unresolved placeholders: "
            + ", ".join(sorted(unresolved_placeholders))
        )


def assert_required_text(path: Path, text: str, phrases: set[str]) -> None:
    missing = sorted(phrase for phrase in phrases if phrase not in text)
    if missing:
        raise MaterialError(
            f"{path.name} is missing required text: {', '.join(missing)}"
        )


def assert_canonical_claims(
    career: dict[str, object], texts: dict[str, str]
) -> None:
    public_text = "\n".join(texts.values())
    summary = require_nested_text(
        career, "summaries", "architect-hands-on-14-years", "text"
    )
    years_match = re.search(r"\b(\d+\+) years\b", summary)
    if not years_match:
        raise MaterialError("Could not derive canonical experience duration")
    expected_years = years_match.group(1)
    for match in re.finditer(r"\b(\d+\+?) years\b", public_text):
        if match.group(1) != expected_years:
            raise MaterialError(
                f"Non-canonical experience duration: {match.group(1)} years"
            )

    search_fact = require_nested_text(
        career,
        "experiences",
        "dicamon",
        "achievements",
        "dicamon-search-scale",
        "text",
    )
    canonical_volume_match = re.search(
        r"\b(\d+(?:\.\d+)?)M\+ searches per day\b", search_fact
    )
    if not canonical_volume_match:
        raise MaterialError("Could not derive canonical search volume")
    expected_search_volume = float(canonical_volume_match.group(1))
    search_volume_pattern = re.compile(
        r"\b(?:(\d+(?:\.\d+)?)\s*M\+?|(?:more than\s+)?(\d+(?:\.\d+)?)\s+million)\s+searches per day\b",
        re.IGNORECASE,
    )
    for match in search_volume_pattern.finditer(public_text):
        actual = float(match.group(1) or match.group(2))
        if actual != expected_search_volume:
            raise MaterialError(f"Non-canonical search volume: {match.group(0)}")

    canonical_percentages = {
        match.group(1)
        for match in re.finditer(
            r"\b(\d+(?:\.\d+)?)%", json.dumps(career, ensure_ascii=False)
        )
    }
    for match in re.finditer(r"\b(\d+(?:\.\d+)?)%", public_text):
        if match.group(1) not in canonical_percentages:
            raise MaterialError(f"Non-canonical percentage: {match.group(0)}")

    contextual_metrics = (
        (
            "uptime",
            re.compile(r"\b(\d+(?:\.\d+)?)% uptime\b", re.IGNORECASE),
            re.compile(r"\b(\d+(?:\.\d+)?)% uptime\b", re.IGNORECASE),
        ),
        (
            "latency improvement",
            re.compile(r"\blatency by (\d+(?:\.\d+)?)%", re.IGNORECASE),
            re.compile(
                r"\b(?:cut|reduc(?:e|ed|es|ing)|improv(?:e|ed|es|ing)) latency by (\d+(?:\.\d+)?)%",
                re.IGNORECASE,
            ),
        ),
        (
            "retrieval accuracy improvement",
            re.compile(
                r"\bretrieval accuracy by (\d+(?:\.\d+)?)%",
                re.IGNORECASE,
            ),
            re.compile(
                r"\bimprov(?:e|ed|es|ing) retrieval accuracy by (\d+(?:\.\d+)?)%",
                re.IGNORECASE,
            ),
        ),
    )
    for label, source_pattern, public_pattern in contextual_metrics:
        source_match = source_pattern.search(search_fact)
        if not source_match:
            raise MaterialError(f"Could not derive canonical {label}")
        expected_value = source_match.group(1)
        for match in public_pattern.finditer(public_text):
            if match.group(1) != expected_value:
                raise MaterialError(
                    f"Non-canonical {label}: {match.group(1)}%"
                )

    savoy_start = require_nested_text(
        career, "experiences", "savoy", "start_date"
    )
    start_match = re.fullmatch(r"(\d{4})-(\d{2})", savoy_start)
    if not start_match:
        raise MaterialError("Canonical Savoy start date must use YYYY-MM")
    expected_start = (
        f"{calendar.month_name[int(start_match.group(2))]} {start_match.group(1)}"
    )
    for pattern in (
        re.compile(r"\bSince ([A-Z][a-z]+ \d{4}),[^.\n]*\bSavoy\b"),
        re.compile(r"\*\*Timeline:\*\* ([A-Z][a-z]+ \d{4}) to present"),
    ):
        for match in pattern.finditer(public_text):
            if match.group(1) != expected_start:
                raise MaterialError(f"Non-canonical Savoy start date: {match.group(1)}")

    dicamon_title = require_nested_text(
        career, "experiences", "dicamon", "position"
    )
    for match in re.finditer(r"\bAs ([^,\n]+) at Dicamon\b", public_text):
        if match.group(1) != dicamon_title:
            raise MaterialError(f"Non-canonical Dicamon title: {match.group(1)}")

    savoy_title = require_nested_text(career, "experiences", "savoy", "position")
    role_match = re.search(r"\*\*Role:\*\* ([^,\n]+)", texts["savoy-architecture-case-study.md"])
    if not role_match or role_match.group(1) != savoy_title:
        actual = role_match.group(1) if role_match else "missing"
        raise MaterialError(f"Non-canonical Savoy title: {actual}")


def verify_application_kit(
    root: Path = APPLICATION_ROOT,
    target_file: Path = TARGET_FILE,
    allow_placeholders: bool = True,
) -> dict[str, int]:
    career = load_json(CAREER_FILE)
    target = load_json(target_file)
    forbidden_raw = target.get("forbidden_terms", [])
    if not isinstance(forbidden_raw, list) or not all(
        isinstance(term, str) for term in forbidden_raw
    ):
        raise MaterialError("Target forbidden_terms must be a list of text values")
    forbidden_terms = list(forbidden_raw)

    if not root.is_dir():
        raise MaterialError(f"Missing application-kit directory: {root}")
    missing_files = sorted(
        name
        for name in REQUIRED_FILES
        if not (root / name).is_file() or (root / name).is_symlink()
    )
    if missing_files:
        raise MaterialError(f"Missing application materials: {', '.join(missing_files)}")
    unexpected_entries = sorted(
        path.name for path in root.iterdir() if path.name not in REQUIRED_FILES
    )
    if unexpected_entries:
        raise MaterialError(
            "Unexpected public application-kit entries: "
            + ", ".join(unexpected_entries)
        )

    texts = {
        name: (root / name).read_text(encoding="utf-8")
        for name in sorted(REQUIRED_FILES)
    }
    for name, text in texts.items():
        assert_common_contract(
            root / name, text, forbidden_terms, allow_placeholders
        )
    assert_canonical_claims(career, texts)

    identity = career.get("identity")
    if not isinstance(identity, dict) or identity.get("name") != "Quang Nguyễn":
        raise MaterialError("Canonical candidate identity is missing or unexpected")

    cover = texts["cover-letter.md"]
    assert_required_text(
        root / "cover-letter.md",
        cover,
        {
            "14+ years",
            "June 2025",
            "Savoy",
            "Trading",
            "Custody",
            "Payment",
            "Java",
            "Spring Boot",
            "NestJS",
            "Dicamon",
            "3M+",
            "99.9%",
            "25%",
            "20%",
            "healthtech",
        }
        | ({"[Company Name]"} if allow_placeholders else set()),
    )
    assert_word_range("Cover letter", cover, 250, 400)

    outreach = texts["recruiter-outreach.md"]
    assert_required_text(
        root / "recruiter-outreach.md",
        outreach,
        {
            "Quick intro",
            "14+ years",
            "Ho Chi Minh City, Vietnam",
            "Savoy",
            "Trading",
            "Custody",
            "Payment",
            "Java",
            "Spring Boot",
            "NestJS",
            "healthtech",
            "LinkedIn",
            "Follow-up",
        }
        | ({"[Company Name]"} if allow_placeholders else set()),
    )
    email = section(outreach, "Email")
    linkedin = section(outreach, "LinkedIn Message")
    follow_up = section(outreach, "Follow-up")
    assert_word_range("Recruiter email", email, 180, 300)
    if not 100 <= len(linkedin) <= 600:
        raise MaterialError(
            f"LinkedIn message must contain 100-600 characters; found {len(linkedin)}"
        )
    assert_word_range("Recruiter follow-up", follow_up, 35, 120)

    answers = texts["application-answers.md"]
    answer_limits = {
        "Tell us about yourself": (100, 200),
        "Why are you interested in this Software Architect role?": (60, 149),
        "Why healthtech?": (60, 149),
        "Why do you want to join the company?": (50, 149),
        "Describe your relevant architecture experience": (150, 220),
        "Describe a complex technical problem you solved": (150, 250),
        "How do you collaborate across teams?": (100, 180),
        "How do you use AI-assisted development?": (100, 160),
        "You do not have direct healthcare experience. How would you address that gap?": (80, 140),
        "50-word professional bio": (45, 55),
        "100-word professional bio": (90, 110),
    }
    for heading, (minimum, maximum) in answer_limits.items():
        assert_word_range(
            heading, section(answers, heading), minimum, maximum
        )
    assert_required_text(
        root / "application-answers.md",
        answers,
        {
            "Facts to supply before submission",
            "14+ years",
            "Savoy",
            "Trading",
            "Custody",
            "Payment",
            "Java",
            "Spring Boot",
            "NestJS",
            "3 million searches per day",
            "99.9%",
            "25%",
            "20%",
            "healthtech",
        },
    )

    case_study = texts["savoy-architecture-case-study.md"]
    assert_required_text(
        root / "savoy-architecture-case-study.md",
        case_study,
        {
            "Public-safe",
            "June 2025",
            "present",
            "Trading",
            "Custody",
            "Payment",
            "Not disclosed",
            "Team Lead / Software Engineer",
            "Java",
            "Spring Boot",
            "TypeScript",
            "NestJS",
            "scale",
            "SLA",
        },
    )
    for heading in (
        "Quick Facts",
        "Overview",
        "Problem",
        "Constraints",
        "Process and Decisions",
        "Solution",
        "Outcomes",
        "Learnings",
        "Discussion Prompts",
    ):
        section(case_study, heading)
    if not re.search(r"(?is)led.{0,160}Trading", case_study):
        raise MaterialError("Case study must attribute Trading leadership explicitly")
    if not re.search(r"(?is)contributed.{0,220}Custody.{0,80}Payment", case_study):
        raise MaterialError(
            "Case study must distinguish Custody and Payment contributions"
        )

    return {name: word_count(prose(text)) for name, text in texts.items()}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("verify",))
    parser.add_argument("--root", type=Path, default=APPLICATION_ROOT)
    parser.add_argument("--target", type=Path, default=TARGET_FILE)
    parser.add_argument(
        "--submission",
        action="store_true",
        help="Reject every unresolved square-bracket placeholder.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        counts = verify_application_kit(
            args.root, args.target, allow_placeholders=not args.submission
        )
    except MaterialError as exc:
        print(f"materials.py: error: {exc}", file=sys.stderr)
        return 1
    summary = ", ".join(f"{name}={count}" for name, count in counts.items())
    print(f"Verified public application kit: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
