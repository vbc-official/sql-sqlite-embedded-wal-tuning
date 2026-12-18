import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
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
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
