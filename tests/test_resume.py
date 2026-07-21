from __future__ import annotations

import copy
import re
import unittest

from scripts import resume


class ResumeWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        current_target = (
            resume.REPOSITORY_ROOT / "resume" / "current-target.txt"
        ).read_text(encoding="utf-8").strip()
        cls.target_path = resume.REPOSITORY_ROOT / current_target
        cls.career, cls.target = resume.load_target(cls.target_path)
        cls.document = resume.build_cv(cls.career, cls.target)
        cls.pdf = (
            resume.REPOSITORY_ROOT
            / "build"
            / cls.target["output_stem"]
            / "Quang_Nguyen_CV.pdf"
        )
        cls.extracted = resume.run_tool(
            ["pdftotext", "-layout", str(cls.pdf), "-"]
        )

    def test_current_pdf_has_canonical_order_identity_dates_and_links(self) -> None:
        resume.assert_ordered_rendered_content(self.document, self.extracted)
        resume.assert_contact_links(self.document, self.pdf)

    def test_content_guard_rejects_wrong_identity(self) -> None:
        tampered, replacements = re.subn(
            "Quang Nguyễn", "Wrong Candidate", self.extracted, count=1
        )
        self.assertEqual(replacements, 1)
        with self.assertRaises(resume.ResumeError):
            resume.assert_ordered_rendered_content(self.document, tampered)

    def test_content_guard_rejects_missing_phone(self) -> None:
        tampered, replacements = re.subn(
            r"\+84\s+901\s+633\s+643", "", self.extracted, count=1
        )
        self.assertEqual(replacements, 1)
        with self.assertRaisesRegex(resume.ResumeError, "phone"):
            resume.assert_ordered_rendered_content(self.document, tampered)

    def test_content_guard_rejects_wrong_employment_date(self) -> None:
        tampered, replacements = re.subn(
            r"July 2024\s+–\s+May 2025",
            "July 2024 – present",
            self.extracted,
            count=1,
        )
        self.assertEqual(replacements, 1)
        with self.assertRaisesRegex(resume.ResumeError, "July 2024 - May 2025"):
            resume.assert_ordered_rendered_content(self.document, tampered)

    def test_target_rejects_traversal_stem(self) -> None:
        unsafe_target = copy.deepcopy(self.target)
        unsafe_target["output_stem"] = "../../tmp/resume-escape-2026-07-21"
        with self.assertRaisesRegex(resume.ResumeError, "safe basename"):
            resume.validate_target(unsafe_target)

    def test_target_rejects_output_outside_tailored_root(self) -> None:
        unsafe_target = copy.deepcopy(self.target)
        unsafe_target["output_dir"] = ".git/hooks"
        with self.assertRaisesRegex(resume.ResumeError, "resume/tailored"):
            resume.validate_target(unsafe_target)

    def test_target_rejects_unsafe_output_directory_component(self) -> None:
        unsafe_target = copy.deepcopy(self.target)
        unsafe_target["output_dir"] = "resume/tailored/unsafe\";touch-pwned"
        with self.assertRaisesRegex(resume.ResumeError, "safe path components"):
            resume.validate_target(unsafe_target)

    def test_target_manifest_is_confined_to_targets_directory(self) -> None:
        with self.assertRaisesRegex(resume.ResumeError, "resume/targets"):
            resume.load_target(resume.CAREER_FILE)

    def test_current_target_selector_uses_canonical_file(self) -> None:
        self.assertEqual(
            resume.target_from_current_file(resume.CANONICAL_CURRENT_TARGET_FILE),
            self.target_path,
        )
        with self.assertRaisesRegex(resume.ResumeError, "current-target.txt"):
            resume.target_from_current_file(resume.CAREER_FILE)


if __name__ == "__main__":
    unittest.main()
