# site_grading_earthwork_v1

Site grading and earthwork analysis workspace for cut/fill calculations, terrain validation, and baseline deliverables.

## Overview
- Status: Baseline v1.0.0 migrated to GitHub (Danielb7159)
- Primary goal: Keep grading inputs, validation scripts, and earthwork summaries reproducible and auditable.

## Repository Structure
- src/ - Earthwork calculation scripts, helpers, or source files
- output/ - Exported volumes, tables, and review summaries
- README.md - Project documentation
- .gitignore - Excludes temporary files, local caches, and unwanted artifacts

## Key Inputs & Assumptions
- Coordinate/datum conventions, elevation units, and cut/fill shrinkage or swell factors.
- Boundary checks and QA/QC rules applied before volume reporting.

## How to Run / Inspect
1. Open the project in Windows PowerShell and run git status.
2. Run scripts inside src/ and review generated deliverables in output/.

## Updating This Repo
git status
git add .
git commit -m "Update site_grading_earthwork_v1 volumes and documentation"
git push
