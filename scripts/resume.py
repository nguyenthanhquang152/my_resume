#!/usr/bin/env python3
"""Generate and verify RenderCV inputs from canonical career facts."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
CAREER_FILE = REPOSITORY_ROOT / "resume" / "data" / "career.json"
TARGETS_ROOT = (REPOSITORY_ROOT / "resume" / "targets").resolve()
TAILORED_ROOT = (REPOSITORY_ROOT / "resume" / "tailored").resolve()
CANONICAL_CURRENT_TARGET_FILE = (
    REPOSITORY_ROOT / "resume" / "current-target.txt"
).resolve()
SAFE_OUTPUT_STEM = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
DISPLAY_MONTHS = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "May",
    6: "June",
    7: "July",
    8: "Aug",
    9: "Sept",
    10: "Oct",
    11: "Nov",
    12: "Dec",
}


class ResumeError(RuntimeError):
    """Raised when resume source data or a rendered artifact is invalid."""


def load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ResumeError(f"Missing file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ResumeError(f"Invalid JSON in {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ResumeError(f"Expected a JSON object in {path}")
    return data


def require_mapping(container: dict[str, Any], key: str) -> dict[str, Any]:
    value = container.get(key)
    if not isinstance(value, dict):
        raise ResumeError(f"Expected '{key}' to be an object")
    return value


def require_list(container: dict[str, Any], key: str) -> list[Any]:
    value = container.get(key)
    if not isinstance(value, list):
        raise ResumeError(f"Expected '{key}' to be a list")
    return value


def resolve_ids(
    source: dict[str, Any], identifiers: list[Any], label: str
) -> list[dict[str, Any]]:
    resolved: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw_identifier in identifiers:
        if not isinstance(raw_identifier, str) or not raw_identifier:
            raise ResumeError(f"Invalid {label} ID: {raw_identifier!r}")
        if raw_identifier in seen:
            raise ResumeError(f"Duplicate {label} ID: {raw_identifier}")
        seen.add(raw_identifier)
        try:
            item = source[raw_identifier]
        except KeyError as exc:
            raise ResumeError(f"Unknown {label} ID: {raw_identifier}") from exc
        if not isinstance(item, dict):
            raise ResumeError(f"Expected {label} '{raw_identifier}' to be an object")
        resolved.append(item)
    return resolved


def build_experience(
    experiences: dict[str, Any], selection: dict[str, Any]
) -> dict[str, Any]:
    experience_id = selection.get("experience_id")
    if not isinstance(experience_id, str) or experience_id not in experiences:
        raise ResumeError(f"Unknown experience ID: {experience_id!r}")

    experience = experiences[experience_id]
    if not isinstance(experience, dict):
        raise ResumeError(f"Expected experience '{experience_id}' to be an object")
    achievements = require_mapping(experience, "achievements")
    selected_ids = require_list(selection, "achievement_ids")
    selected_achievements = resolve_ids(achievements, selected_ids, "achievement")

    required_fields = ("company", "position", "start_date", "end_date")
    missing = [field for field in required_fields if not experience.get(field)]
    if missing:
        raise ResumeError(
            f"Experience '{experience_id}' is missing: {', '.join(missing)}"
        )

    return {
        "company": experience["company"],
        "position": experience["position"],
        "start_date": experience["start_date"],
        "end_date": experience["end_date"],
        "highlights": [achievement["text"] for achievement in selected_achievements],
    }


def build_cv(career: dict[str, Any], plan: dict[str, Any]) -> dict[str, Any]:
    identity = require_mapping(career, "identity")
    headlines = require_mapping(career, "headlines")
    summaries = require_mapping(career, "summaries")
    experiences = require_mapping(career, "experiences")
    skills = require_mapping(career, "skills")
    education = require_mapping(career, "education")

    headline_id = plan.get("headline_id")
    if not isinstance(headline_id, str) or headline_id not in headlines:
        raise ResumeError(f"Unknown headline ID: {headline_id!r}")
    headline = headlines[headline_id]
    if not isinstance(headline, str):
        raise ResumeError(f"Headline '{headline_id}' must be text")

    summary_ids = require_list(plan, "summary_ids")
    summary_entries = resolve_ids(summaries, summary_ids, "summary")

    experience_sections: dict[str, list[dict[str, Any]]] = {}
    for section in require_list(plan, "experience_sections"):
        if not isinstance(section, dict):
            raise ResumeError("Experience sections must be objects")
        name = section.get("name")
        if not isinstance(name, str) or not name:
            raise ResumeError("Every experience section needs a name")
        if name in experience_sections:
            raise ResumeError(f"Duplicate experience section: {name}")
        entries = require_list(section, "entries")
        experience_sections[name] = [
            build_experience(experiences, entry)
            for entry in entries
            if isinstance(entry, dict)
        ]
        if len(experience_sections[name]) != len(entries):
            raise ResumeError(f"Invalid entry in experience section '{name}'")

    skill_ids = require_list(plan, "skill_ids")
    skill_entries = resolve_ids(skills, skill_ids, "skill")
    education_ids = require_list(plan, "education_ids")
    education_entries = resolve_ids(education, education_ids, "education")

    sections: dict[str, Any] = {}
    for section_name in require_list(plan, "section_order"):
        if section_name == "Professional Summary":
            sections[section_name] = [entry["text"] for entry in summary_entries]
        elif section_name == "Skills":
            sections[section_name] = [
                {"label": entry["label"], "details": entry["details"]}
                for entry in skill_entries
            ]
        elif section_name == "Education":
            sections[section_name] = education_entries
        elif section_name in experience_sections:
            sections[section_name] = experience_sections[section_name]
        else:
            raise ResumeError(f"Unknown section in section_order: {section_name}")

    required_sections = {
        "Professional Summary",
        "Skills",
        "Education",
        *experience_sections.keys(),
    }
    if set(sections) != required_sections:
        missing = sorted(required_sections - set(sections))
        raise ResumeError(f"section_order is incomplete: {', '.join(missing)}")

    cv = dict(identity)
    cv["headline"] = headline
    cv["sections"] = sections
    return {"cv": cv, "locale": {"language": "english"}}


def validate_target(target: dict[str, Any]) -> None:
    for field in ("id", "target_date", "output_dir", "output_stem"):
        if not isinstance(target.get(field), str) or not target[field]:
            raise ResumeError(f"Target field '{field}' must be non-empty text")

    target_date = target["target_date"]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", target_date):
        raise ResumeError("target_date must use YYYY-MM-DD")
    try:
        date.fromisoformat(target_date)
    except ValueError as exc:
        raise ResumeError("target_date must be a valid calendar date") from exc
    if not target["output_stem"].endswith(target_date):
        raise ResumeError("output_stem must end with target_date")

    output_stem = target["output_stem"]
    if Path(output_stem).name != output_stem or not SAFE_OUTPUT_STEM.fullmatch(
        output_stem
    ):
        raise ResumeError(
            "output_stem must be a safe basename containing only letters, "
            "numbers, dots, underscores, and hyphens"
        )

    output_dir = Path(target["output_dir"])
    if output_dir.is_absolute() or ".." in output_dir.parts:
        raise ResumeError("output_dir must be a repository-relative path")
    resolved_output_dir = (REPOSITORY_ROOT / output_dir).resolve()
    if not resolved_output_dir.is_relative_to(TAILORED_ROOT):
        raise ResumeError("output_dir must stay under resume/tailored")
    relative_output_dir = resolved_output_dir.relative_to(TAILORED_ROOT)
    if not relative_output_dir.parts or any(
        not SAFE_OUTPUT_STEM.fullmatch(part) for part in relative_output_dir.parts
    ):
        raise ResumeError("output_dir must contain only safe path components")

    expected_pages = target.get("expected_pages")
    if (
        not isinstance(expected_pages, int)
        or isinstance(expected_pages, bool)
        or expected_pages < 1
    ):
        raise ResumeError("expected_pages must be a positive integer")

    forbidden_terms = target.get("forbidden_terms", [])
    if not isinstance(forbidden_terms, list) or not all(
        isinstance(term, str) and term for term in forbidden_terms
    ):
        raise ResumeError("forbidden_terms must be a list of non-empty strings")


def load_target(path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    resolved_path = path.resolve()
    if resolved_path.parent != TARGETS_ROOT or resolved_path.suffix != ".json":
        raise ResumeError("Target manifest must be a JSON file in resume/targets")
    career = load_json(CAREER_FILE)
    target = load_json(resolved_path)
    validate_target(target)
    build_cv(career, target)
    return career, target


def target_from_current_file(path: Path) -> Path:
    resolved_path = path.resolve()
    if resolved_path != CANONICAL_CURRENT_TARGET_FILE:
        raise ResumeError("Only resume/current-target.txt may select the current target")
    try:
        lines = resolved_path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError as exc:
        raise ResumeError(f"Missing file: {resolved_path}") from exc
    if len(lines) != 1 or not lines[0].strip():
        raise ResumeError("resume/current-target.txt must contain exactly one path")
    selected_path = Path(lines[0].strip())
    if selected_path.is_absolute():
        raise ResumeError("resume/current-target.txt must use a repository-relative path")
    return REPOSITORY_ROOT / selected_path


def selected_target_path(args: argparse.Namespace) -> Path:
    if args.current_target_file is not None:
        return target_from_current_file(args.current_target_file)
    return args.target


def write_generated(output: Path, document: dict[str, Any]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def run_tool(arguments: list[str]) -> str:
    try:
        result = subprocess.run(
            arguments,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except FileNotFoundError as exc:
        raise ResumeError(f"Required tool is not installed: {arguments[0]}") from exc
    except subprocess.CalledProcessError as exc:
        details = (exc.stderr or exc.stdout or "unknown error").strip()
        raise ResumeError(f"{' '.join(arguments)} failed: {details}") from exc
    return result.stdout


def normalize_text(value: str) -> str:
    normalized = value.translate(
        str.maketrans({"’": "'", "‘": "'", "–": "-", "—": "-"})
    )
    normalized = re.sub(r"-\s+", "-", normalized)
    return re.sub(r"\s+", " ", normalized).strip().casefold()


def display_date(value: str) -> str:
    if value == "present":
        return value
    match = re.fullmatch(r"(\d{4})-(\d{2})", value)
    if not match:
        raise ResumeError(f"Unsupported resume date format: {value}")
    year, month = map(int, match.groups())
    try:
        month_name = DISPLAY_MONTHS[month]
    except KeyError as exc:
        raise ResumeError(f"Unsupported resume month: {value}") from exc
    return f"{month_name} {year}"


def display_date_range(entry: dict[str, Any]) -> str:
    start_date = entry.get("start_date")
    end_date = entry.get("end_date")
    if not isinstance(start_date, str) or not isinstance(end_date, str):
        raise ResumeError("Every dated entry needs text start_date and end_date")
    return f"{display_date(start_date)} - {display_date(end_date)}"


def assert_pdf_metadata(pdf: Path, expected_pages: int) -> None:
    metadata = run_tool(["pdfinfo", str(pdf)])

    pages_match = re.search(r"^Pages:\s+(\d+)$", metadata, re.MULTILINE)
    if not pages_match or int(pages_match.group(1)) != expected_pages:
        actual = pages_match.group(1) if pages_match else "unknown"
        raise ResumeError(
            f"Expected {expected_pages} PDF pages, found {actual}"
        )

    size_match = re.search(
        r"^Page size:\s+([\d.]+) x ([\d.]+) pts", metadata, re.MULTILINE
    )
    if not size_match:
        raise ResumeError("Could not read PDF page size")
    width, height = map(float, size_match.groups())
    if abs(width - 595.276) > 0.5 or abs(height - 841.89) > 0.5:
        raise ResumeError(f"Expected A4 PDF, found {width} x {height} points")

    if not re.search(r"^Encrypted:\s+no$", metadata, re.MULTILINE):
        raise ResumeError("Published PDF must not be encrypted")
    if not re.search(r"^Tagged:\s+yes$", metadata, re.MULTILINE):
        raise ResumeError("Published PDF must be tagged")


def assert_embedded_fonts(pdf: Path) -> None:
    font_report = run_tool(["pdffonts", str(pdf)])
    rows = [line.split() for line in font_report.splitlines()[2:] if line.strip()]
    if not rows:
        raise ResumeError("No fonts were reported in the PDF")
    for row in rows:
        if len(row) < 7 or row[-5].casefold() != "yes" or row[-3].casefold() != "yes":
            raise ResumeError("Every PDF font must be embedded with a Unicode map")


def assert_ordered_rendered_content(document: dict[str, Any], extracted: str) -> None:
    cv = require_mapping(document, "cv")
    sections = require_mapping(cv, "sections")
    normalized = normalize_text(extracted)
    ordered_phrases: list[str] = []

    for field in ("name", "headline", "location", "email"):
        value = cv.get(field)
        if not isinstance(value, str) or not value:
            raise ResumeError(f"CV identity field '{field}' must be non-empty text")
        ordered_phrases.append(value)

    social_networks = cv.get("social_networks", [])
    if not isinstance(social_networks, list):
        raise ResumeError("social_networks must be a list")
    for social_network in social_networks:
        if not isinstance(social_network, dict):
            raise ResumeError("Every social network must be an object")
        username = social_network.get("username")
        if not isinstance(username, str) or not username:
            raise ResumeError("Every social network needs a username")
        ordered_phrases.append(username)

    for section_name, entries in sections.items():
        ordered_phrases.append(section_name)
        if not isinstance(entries, list):
            raise ResumeError(f"Section '{section_name}' must be a list")
        for entry in entries:
            if isinstance(entry, str):
                ordered_phrases.append(entry)
            elif isinstance(entry, dict):
                if "company" in entry:
                    ordered_phrases.extend(
                        [
                            str(entry["position"]),
                            str(entry["company"]),
                            display_date_range(entry),
                        ]
                    )
                    highlights = require_list(entry, "highlights")
                    ordered_phrases.extend(str(item) for item in highlights)
                elif "label" in entry:
                    ordered_phrases.extend(
                        [str(entry["label"]), str(entry["details"])]
                    )
                elif "institution" in entry:
                    ordered_phrases.extend(
                        [
                            str(entry["institution"]),
                            str(entry["degree"]),
                            str(entry["area"]),
                            display_date_range(entry),
                        ]
                    )
                else:
                    raise ResumeError(
                        f"Unsupported rendered entry in section '{section_name}'"
                    )
            else:
                raise ResumeError(f"Unsupported entry in section '{section_name}'")

    cursor = 0
    for phrase in ordered_phrases:
        needle = normalize_text(phrase)
        index = normalized.find(needle, cursor)
        if index < 0:
            raise ResumeError(f"Missing or out-of-order rendered content: {phrase}")
        cursor = index + len(needle)

    phone = cv.get("phone")
    if not isinstance(phone, str) or not phone:
        raise ResumeError("CV identity field 'phone' must be non-empty text")
    expected_phone_digits = re.sub(r"\D", "", phone)
    extracted_digits = re.sub(r"\D", "", extracted)
    if expected_phone_digits not in extracted_digits:
        raise ResumeError("Missing rendered phone number")


def assert_contact_links(document: dict[str, Any], pdf: Path) -> None:
    cv = require_mapping(document, "cv")
    link_report = run_tool(["pdfinfo", "-url", str(pdf)])
    urls = set(re.findall(r"(?:mailto:|tel:|https?://)\S+", link_report))

    email = cv.get("email")
    if not isinstance(email, str) or f"mailto:{email}" not in urls:
        raise ResumeError("PDF email hyperlink does not match canonical identity")

    phone = cv.get("phone")
    if not isinstance(phone, str) or not phone:
        raise ResumeError("CV identity field 'phone' must be non-empty text")
    expected_phone_digits = re.sub(r"\D", "", str(phone))
    telephone_urls = [url for url in urls if url.startswith("tel:")]
    if not any(
        re.sub(r"\D", "", telephone_url) == expected_phone_digits
        for telephone_url in telephone_urls
    ):
        raise ResumeError("PDF telephone hyperlink does not match canonical identity")

    social_networks = cv.get("social_networks", [])
    if not isinstance(social_networks, list):
        raise ResumeError("social_networks must be a list")
    for social_network in social_networks:
        if not isinstance(social_network, dict):
            raise ResumeError("Every social network must be an object")
        network = social_network.get("network")
        username = social_network.get("username")
        if network == "GitHub":
            expected_url = f"https://github.com/{username}"
        else:
            raise ResumeError(f"Unsupported social network URL check: {network}")
        if expected_url not in urls:
            raise ResumeError(
                f"PDF {network} hyperlink does not match canonical identity"
            )


def verify_render(
    target_path: Path,
    generated_source: Path,
    pdf: Path,
    typst_pdf: Path,
) -> None:
    career, target = load_target(target_path)
    expected_document = build_cv(career, target)
    actual_document = load_json(generated_source)
    if actual_document != expected_document:
        raise ResumeError("Generated RenderCV input does not match canonical facts")

    for artifact in (pdf, typst_pdf):
        if not artifact.is_file() or artifact.stat().st_size == 0:
            raise ResumeError(f"Missing rendered artifact: {artifact}")

    assert_pdf_metadata(pdf, target["expected_pages"])
    assert_embedded_fonts(pdf)

    extracted = run_tool(["pdftotext", "-layout", str(pdf), "-"])
    typst_extracted = run_tool(["pdftotext", "-layout", str(typst_pdf), "-"])
    if "�" in extracted:
        raise ResumeError("PDF text contains a Unicode replacement character")
    if normalize_text(extracted) != normalize_text(typst_extracted):
        raise ResumeError("RenderCV and independent Typst outputs differ in text")

    assert_ordered_rendered_content(expected_document, extracted)
    assert_contact_links(expected_document, pdf)

    normalized = normalize_text(extracted)
    for forbidden_term in target.get("forbidden_terms", []):
        if normalize_text(str(forbidden_term)) in normalized:
            raise ResumeError(f"Forbidden unsupported claim found: {forbidden_term}")

    print(
        f"Verified {pdf}: {target['expected_pages']} A4 pages, tagged, "
        "embedded Unicode fonts, canonical identity and dates, full content, "
        "and ATS reading order."
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    master_parser = subparsers.add_parser("generate-master")
    master_parser.add_argument("--output", type=Path, required=True)

    target_parser = subparsers.add_parser("generate-target")
    target_selection = target_parser.add_mutually_exclusive_group(required=True)
    target_selection.add_argument("--target", type=Path)
    target_selection.add_argument("--current-target-file", type=Path)
    target_parser.add_argument("--output", type=Path, required=True)

    field_parser = subparsers.add_parser("field")
    field_selection = field_parser.add_mutually_exclusive_group(required=True)
    field_selection.add_argument("--target", type=Path)
    field_selection.add_argument("--current-target-file", type=Path)
    field_parser.add_argument(
        "--name",
        required=True,
        choices=("id", "target_date", "output_dir", "output_stem"),
    )

    verify_parser = subparsers.add_parser("verify")
    verify_selection = verify_parser.add_mutually_exclusive_group(required=True)
    verify_selection.add_argument("--target", type=Path)
    verify_selection.add_argument("--current-target-file", type=Path)
    verify_parser.add_argument("--source", type=Path, required=True)
    verify_parser.add_argument("--pdf", type=Path, required=True)
    verify_parser.add_argument("--typst-pdf", type=Path, required=True)

    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        career = load_json(CAREER_FILE)
        if args.command == "generate-master":
            master_plan = require_mapping(career, "master")
            write_generated(args.output, build_cv(career, master_plan))
        elif args.command == "generate-target":
            career, target = load_target(selected_target_path(args))
            write_generated(args.output, build_cv(career, target))
        elif args.command == "field":
            _, target = load_target(selected_target_path(args))
            print(target[args.name])
        elif args.command == "verify":
            verify_render(
                selected_target_path(args), args.source, args.pdf, args.typst_pdf
            )
        else:
            raise ResumeError(f"Unknown command: {args.command}")
    except ResumeError as exc:
        print(f"resume.py: error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
