from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts import materials


class ApplicationMaterialTests(unittest.TestCase):
    def copy_kit(self, destination: Path) -> None:
        destination.mkdir()
        for name in materials.REQUIRED_FILES:
            source = materials.APPLICATION_ROOT / name
            (destination / name).write_text(
                source.read_text(encoding="utf-8"), encoding="utf-8"
            )

    def test_current_application_kit_passes(self) -> None:
        counts = materials.verify_application_kit()
        self.assertEqual(set(counts), materials.REQUIRED_FILES)

    def test_rejects_unsupported_healthcare_claim(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory) / "kit"
            self.copy_kit(root)
            cover = root / "cover-letter.md"
            cover.write_text(
                cover.read_text(encoding="utf-8") + "\nFHIR\n", encoding="utf-8"
            )
            with self.assertRaisesRegex(materials.MaterialError, "unsupported claim"):
                materials.verify_application_kit(root)

    def test_rejects_unknown_placeholder(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory) / "kit"
            self.copy_kit(root)
            outreach = root / "recruiter-outreach.md"
            outreach.write_text(
                outreach.read_text(encoding="utf-8") + "\n[Unknown Metric]\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(materials.MaterialError, "unknown placeholders"):
                materials.verify_application_kit(root)

    def test_rejects_unexpected_public_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory) / "kit"
            self.copy_kit(root)
            (root / "recruiter-notes.md").write_text(
                "api_key=leaked-value\nCompensation: private\n", encoding="utf-8"
            )
            with self.assertRaisesRegex(materials.MaterialError, "Unexpected"):
                materials.verify_application_kit(root)

    def test_rejects_noncanonical_experience_duration(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory) / "kit"
            self.copy_kit(root)
            cover = root / "cover-letter.md"
            cover.write_text(
                cover.read_text(encoding="utf-8").replace("14+ years", "24+ years"),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(materials.MaterialError, "experience duration"):
                materials.verify_application_kit(root)

    def test_rejects_noncanonical_percentage(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory) / "kit"
            self.copy_kit(root)
            cover = root / "cover-letter.md"
            cover.write_text(
                cover.read_text(encoding="utf-8").replace("99.9%", "100%"),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(materials.MaterialError, "percentage"):
                materials.verify_application_kit(root)

    def test_rejects_transposed_canonical_metrics(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory) / "kit"
            self.copy_kit(root)
            cover = root / "cover-letter.md"
            text = cover.read_text(encoding="utf-8")
            text = text.replace("latency by 25%", "latency by 20%")
            text = text.replace("retrieval accuracy by 20%", "retrieval accuracy by 25%")
            cover.write_text(text, encoding="utf-8")
            with self.assertRaisesRegex(materials.MaterialError, "latency"):
                materials.verify_application_kit(root)

    def test_rejects_em_dash(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory) / "kit"
            self.copy_kit(root)
            case_study = root / "savoy-architecture-case-study.md"
            case_study.write_text(
                case_study.read_text(encoding="utf-8") + "\nAvoid this—style.\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(materials.MaterialError, "em dash"):
                materials.verify_application_kit(root)

    def test_submission_mode_rejects_unresolved_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory) / "kit"
            self.copy_kit(root)
            with self.assertRaisesRegex(materials.MaterialError, "unresolved"):
                materials.verify_application_kit(root, allow_placeholders=False)

    def test_customized_copy_passes_submission_mode(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory) / "kit"
            self.copy_kit(root)
            replacement = "verified company context for this application"
            for name in materials.REQUIRED_FILES:
                path = root / name
                text = path.read_text(encoding="utf-8")
                for placeholder in materials.ALLOWED_PLACEHOLDERS:
                    text = text.replace(f"[{placeholder}]", replacement)
                path.write_text(text, encoding="utf-8")
            materials.verify_application_kit(root, allow_placeholders=False)

    def test_submission_mode_rejects_linked_known_placeholder(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory) / "kit"
            self.copy_kit(root)
            replacement = "verified company context for this application"
            for name in materials.REQUIRED_FILES:
                path = root / name
                text = path.read_text(encoding="utf-8")
                for placeholder in materials.ALLOWED_PLACEHOLDERS:
                    text = text.replace(f"[{placeholder}]", replacement)
                path.write_text(text, encoding="utf-8")
            cover = root / "cover-letter.md"
            cover.write_text(
                cover.read_text(encoding="utf-8")
                + "\n[Company Name](https://example.com)\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(materials.MaterialError, "unresolved"):
                materials.verify_application_kit(root, allow_placeholders=False)


if __name__ == "__main__":
    unittest.main()
