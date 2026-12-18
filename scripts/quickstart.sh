#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="063"
SKILL_SLUG="sql-sqlite-embedded-wal-tuning"
REPO_URL="https://github.com/vbc-official/sql-sqlite-embedded-wal-tuning.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Runtime & Driver" "Node (better-sqlite3/libsql), Go (modernc/mattn), Python (sqlite3), or Rust (rusqlite/sqlx)."
  printf '  - %s: %s\n' "Workload Profile" "Reads/sec, writes/sec, average transaction size, and DB file size."
  printf '  - %s: %s\n' "Durability & Backup Target" "S3/R2/GCS bucket for Litestream replication and acceptable RPO."
  printf '  - %s: %s\n' "Deployment Environment" "Local NVMe volume vs container ephemeral/network storage (avoid NFS for SQLite)."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Connection initialization script with production PRAGMAs and BEGIN IMMEDIATE pattern."
  printf '%s\n' "2. [ ] Separate reader/writer pool configuration."
  printf '%s\n' "3. [ ] Litestream YAML config with S3/R2 target and retention policy."
  printf '%s\n' "4. [ ] Verified restore drill output with PRAGMA integrity_check."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
