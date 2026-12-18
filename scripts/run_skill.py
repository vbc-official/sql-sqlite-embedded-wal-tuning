#!/usr/bin/env python3
"""Python runner and input validator for sql-sqlite-embedded-wal-tuning."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "063",
  "slug": "sql-sqlite-embedded-wal-tuning",
  "title": "Production SQLite Tuning with WAL Mode, Litestream, and Pragmas",
  "description": "Configures SQLite for concurrent single-node production web services using WAL mode, busy timeouts, strict tables, and continuous Litestream replication.",
  "category": "Database & SQL Engineering",
  "language": "en",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Runtime & Driver",
      "detail": "Node (better-sqlite3/libsql), Go (modernc/mattn), Python (sqlite3), or Rust (rusqlite/sqlx)."
    },
    {
      "field": "Workload Profile",
      "detail": "Reads/sec, writes/sec, average transaction size, and DB file size."
    },
    {
      "field": "Durability & Backup Target",
      "detail": "S3/R2/GCS bucket for Litestream replication and acceptable RPO."
    },
    {
      "field": "Deployment Environment",
      "detail": "Local NVMe volume vs container ephemeral/network storage (avoid NFS for SQLite)."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Apply Production Connection Pragmas",
      "actions": [
        "Set PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL; (safe in WAL mode against app crashes, fast fsync profile).",
        "Set PRAGMA busy_timeout = 5000; PRAGMA foreign_keys = ON; PRAGMA temp_store = MEMORY; and negative cache_size (e.g., -64000 for 64 MB) on every connection."
      ]
    },
    {
      "stepTitle": "Configure Writer/Reader Concurrency",
      "actions": [
        "Use BEGIN IMMEDIATE for write transactions so SQLite acquires the write lock upfront instead of upgrading mid-transaction (which bypasses busy_timeout and throws SQLITE_BUSY immediately).",
        "Separate a 1-connection writer pool from a N-connection read-only pool in the application."
      ]
    },
    {
      "stepTitle": "Enforce Strict Schema Types",
      "actions": [
        "Use SQLite STRICT tables (SQLite 3.37+) to reject type coercion bugs at insert time.",
        "Store timestamps as ISO-8601 UTC strings or Unix epoch integers consistently."
      ]
    },
    {
      "stepTitle": "Manage WAL Checkpointing and Maintenance",
      "actions": [
        "Monitor -wal file growth; long-running read transactions pin the WAL and prevent checkpoint truncation.",
        "Run PRAGMA optimize; periodically (e.g., on connection close or daily) and VACUUM only during maintenance windows if needed."
      ]
    },
    {
      "stepTitle": "Configure Litestream Continuous Replication",
      "actions": [
        "Attach Litestream sidecar/process replicating WAL frames to S3/R2 every 1-10 seconds.",
        "Test litestream restore to a fresh disk and verify PRAGMA integrity_check; passes."
      ]
    }
  ],
  "rules": [
    "Lock Upgrade Rule: Always start write transactions with BEGIN IMMEDIATE; deferred BEGIN that later writes will fail with SQLITE_BUSY without waiting for busy_timeout.",
    "WAL Durability: synchronous = NORMAL is crash-safe in WAL mode (only power-loss on last commit can roll back); use FULL for strict power-loss durability.",
    "Storage Rule: Never place a WAL-mode SQLite database on NFS or multi-writer network filesystems (locking semantics are unsafe)."
  ],
  "pitfalls": [
    "Forgetting PRAGMA foreign_keys = ON on each new connection, silently allowing orphaned child rows.",
    "Using deferred BEGIN for read-then-write transactions, causing immediate SQLITE_BUSY errors despite busy_timeout = 5000.",
    "Running SQLite on a shared network filesystem (NFS/EFS) with multiple containers writing to the same file, leading to database corruption."
  ],
  "checklist": [
    "Connection initialization script with production PRAGMAs and BEGIN IMMEDIATE pattern.",
    "Separate reader/writer pool configuration.",
    "Litestream YAML config with S3/R2 target and retention policy.",
    "Verified restore drill output with PRAGMA integrity_check."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
