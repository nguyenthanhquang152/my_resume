PYTHON ?= python3
RENDERCV ?= rendercv
TYPST ?= typst

CURRENT_TARGET_FILE := resume/current-target.txt
TARGET_STEM := $(shell $(PYTHON) scripts/resume.py field --current-target-file "$(CURRENT_TARGET_FILE)" --name output_stem)
TARGET_DIR := $(shell $(PYTHON) scripts/resume.py field --current-target-file "$(CURRENT_TARGET_FILE)" --name output_dir)
TARGET_DATE := $(shell $(PYTHON) scripts/resume.py field --current-target-file "$(CURRENT_TARGET_FILE)" --name target_date)

MASTER_BUILD := $(CURDIR)/build/master
MASTER_SOURCE := $(MASTER_BUILD)/Quang_Nguyen_Master_CV.yaml

TARGET_BUILD := $(CURDIR)/build/$(TARGET_STEM)
TARGET_SOURCE := $(TARGET_BUILD)/$(TARGET_STEM).yaml
TARGET_PDF := $(TARGET_DIR)/$(TARGET_STEM).pdf
RENDERCV_PDF := $(TARGET_BUILD)/Quang_Nguyen_CV.pdf
RENDERCV_TYPST := $(TARGET_BUILD)/Quang_Nguyen_CV.typ
TYPST_CHECK_PDF := $(TARGET_BUILD)/Quang_Nguyen_CV.typst-check.pdf

.PHONY: generate-master generate-tailored render-master render-tailored test verify publish

generate-master:
	$(PYTHON) scripts/resume.py generate-master --output "$(MASTER_SOURCE)"

generate-tailored:
	$(PYTHON) scripts/resume.py generate-target --current-target-file "$(CURRENT_TARGET_FILE)" --output "$(TARGET_SOURCE)"

render-master: generate-master
	$(RENDERCV) render "$(MASTER_SOURCE)" --design "$(CURDIR)/resume/design.yaml" --settings "$(CURDIR)/resume/settings.yaml" --settings.current_date "$(TARGET_DATE)" --output-folder "$(MASTER_BUILD)"

render-tailored: generate-tailored
	$(RENDERCV) render "$(TARGET_SOURCE)" --design "$(CURDIR)/resume/design.yaml" --settings "$(CURDIR)/resume/settings.yaml" --settings.current_date "$(TARGET_DATE)" --output-folder "$(TARGET_BUILD)"
	$(TYPST) compile "$(RENDERCV_TYPST)" "$(TYPST_CHECK_PDF)"

test: render-tailored
	$(PYTHON) -m unittest discover -s tests -v

verify: test
	$(PYTHON) scripts/resume.py verify --current-target-file "$(CURRENT_TARGET_FILE)" --source "$(TARGET_SOURCE)" --pdf "$(RENDERCV_PDF)" --typst-pdf "$(TYPST_CHECK_PDF)"

publish: verify
	@mkdir -p "$(TARGET_DIR)"
	@if test -e "$(TARGET_PDF)" && ! cmp -s "$(RENDERCV_PDF)" "$(TARGET_PDF)" && test "$(ALLOW_OVERWRITE)" != "1"; then \
		echo "Refusing to overwrite immutable dated PDF: $(TARGET_PDF)"; \
		echo "Create a new target manifest, or use ALLOW_OVERWRITE=1 only for an unsubmitted draft."; \
		exit 1; \
	fi
	cp "$(RENDERCV_PDF)" "$(TARGET_PDF)"
	cp "$(TARGET_PDF)" Detailed_Resume.pdf
