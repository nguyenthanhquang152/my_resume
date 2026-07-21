set shell := ["bash", "-eu", "-o", "pipefail", "-c"]

python := env_var_or_default("PYTHON", "python3")
rendercv := env_var_or_default("RENDERCV", "rendercv")
typst := env_var_or_default("TYPST", "typst")
root := justfile_directory()
master_build := root + "/build/master"
master_source := master_build + "/Quang_Nguyen_Master_CV.yaml"

# List available commands.
default:
    @just --list

# Generate the master RenderCV input.
generate-master:
    {{ python }} scripts/resume.py generate-master --output "{{ master_source }}"

# Generate the selected target's RenderCV input.
generate-tailored:
    #!/usr/bin/env bash
    set -euo pipefail
    current_target_file="${CURRENT_TARGET_FILE:-resume/current-target.txt}"
    target_stem="$({{ python }} scripts/resume.py field --current-target-file "$current_target_file" --name output_stem)"
    target_build="{{ root }}/build/$target_stem"
    {{ python }} scripts/resume.py generate-target --current-target-file "$current_target_file" --output "$target_build/$target_stem.yaml"

# Render the complete master CV.
render-master: generate-master
    #!/usr/bin/env bash
    set -euo pipefail
    current_target_file="${CURRENT_TARGET_FILE:-resume/current-target.txt}"
    target_date="$({{ python }} scripts/resume.py field --current-target-file "$current_target_file" --name target_date)"
    {{ rendercv }} render "{{ master_source }}" --design "{{ root }}/resume/design.yaml" --settings "{{ root }}/resume/settings.yaml" --settings.current_date "$target_date" --output-folder "{{ master_build }}"

# Render the selected target and independently compile its Typst source.
render-tailored: generate-tailored
    #!/usr/bin/env bash
    set -euo pipefail
    current_target_file="${CURRENT_TARGET_FILE:-resume/current-target.txt}"
    target_stem="$({{ python }} scripts/resume.py field --current-target-file "$current_target_file" --name output_stem)"
    target_date="$({{ python }} scripts/resume.py field --current-target-file "$current_target_file" --name target_date)"
    target_build="{{ root }}/build/$target_stem"
    target_source="$target_build/$target_stem.yaml"
    rendercv_typst="$target_build/Quang_Nguyen_CV.typ"
    typst_check_pdf="$target_build/Quang_Nguyen_CV.typst-check.pdf"
    {{ rendercv }} render "$target_source" --design "{{ root }}/resume/design.yaml" --settings "{{ root }}/resume/settings.yaml" --settings.current_date "$target_date" --output-folder "$target_build"
    {{ typst }} compile "$rendercv_typst" "$typst_check_pdf"

# Run application-material and resume regression tests.
test: render-tailored
    {{ python }} -m unittest discover -s tests -v

# Verify public application materials without rendering the resume.
verify-materials:
    #!/usr/bin/env bash
    set -euo pipefail
    materials_root="${MATERIALS_ROOT:-applications/software-architect-healthtech}"
    materials_target="${MATERIALS_TARGET:-resume/targets/software-architect-healthtech-2026-07-21.json}"
    arguments=(verify --root "$materials_root" --target "$materials_target")
    case "${MATERIALS_SUBMISSION:-0}" in
        0) ;;
        1) arguments+=(--submission) ;;
        *) echo "MATERIALS_SUBMISSION must be 0 or 1" >&2; exit 1 ;;
    esac
    {{ python }} scripts/materials.py "${arguments[@]}"

# Verify the rendered PDF without changing a published file.
verify: test verify-materials
    #!/usr/bin/env bash
    set -euo pipefail
    current_target_file="${CURRENT_TARGET_FILE:-resume/current-target.txt}"
    target_stem="$({{ python }} scripts/resume.py field --current-target-file "$current_target_file" --name output_stem)"
    target_build="{{ root }}/build/$target_stem"
    {{ python }} scripts/resume.py verify --current-target-file "$current_target_file" --source "$target_build/$target_stem.yaml" --pdf "$target_build/Quang_Nguyen_CV.pdf" --typst-pdf "$target_build/Quang_Nguyen_CV.typst-check.pdf"

# Verify and publish the selected target.
publish: verify
    #!/usr/bin/env bash
    set -euo pipefail
    current_target_file="${CURRENT_TARGET_FILE:-resume/current-target.txt}"
    target_stem="$({{ python }} scripts/resume.py field --current-target-file "$current_target_file" --name output_stem)"
    target_dir="$({{ python }} scripts/resume.py field --current-target-file "$current_target_file" --name output_dir)"
    target_build="{{ root }}/build/$target_stem"
    target_pdf="$target_dir/$target_stem.pdf"
    rendercv_pdf="$target_build/Quang_Nguyen_CV.pdf"
    mkdir -p "$target_dir"
    if [[ -e "$target_pdf" ]] && ! cmp -s "$rendercv_pdf" "$target_pdf" && [[ "${ALLOW_OVERWRITE:-0}" != "1" ]]; then
        echo "Refusing to overwrite immutable dated PDF: $target_pdf"
        echo "Create a new target manifest, or, for an unsubmitted draft only, rerun with: ALLOW_OVERWRITE=1 just publish"
        exit 1
    fi
    cp "$rendercv_pdf" "$target_pdf"
    cp "$target_pdf" Detailed_Resume.pdf
