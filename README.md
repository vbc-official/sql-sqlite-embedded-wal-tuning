# Production SQLite Tuning with WAL Mode, Litestream, and Pragmas (Tinh chỉnh SQLite Production với WAL Mode, Litestream và Pragmas)

> **Category / Danh mục:** Database & SQL Engineering | **Repository:** `vbc-official/sql-sqlite-embedded-wal-tuning` | **License:** MIT

- **EN:** Configures SQLite for concurrent single-node production web services using WAL mode, busy timeouts, strict tables, and continuous Litestream replication.
- **VI:** **Tinh chỉnh SQLite Production với WAL Mode, Litestream và Pragmas** - Cấu hình SQLite cho dịch vụ web production đơn node đồng thời cao bằng chế độ WAL, busy timeouts, strict tables và sao lưu liên tục với Litestream.

---

## 1. Overview & Core Capabilities / Tổng quan & Chức năng

This bilingual SEO skill equips AI agents and practitioners with a complete, repeatable execution workflow for **Production SQLite Tuning with WAL Mode, Litestream, and Pragmas** (**Tinh chỉnh SQLite Production với WAL Mode, Litestream và Pragmas**):
1. **Input Schema Enforcement / Kiểm tra đầu vào:** Validates 4 required input fields before execution begins.
2. **Structured 5-Step Workflow / Quy trình 5 bước chuẩn:** Guides execution from discovery and standards checks through final deliverable generation.
3. **Guardrails & Quality Gate / Kiểm soát chất lượng:** Enforces domain rules, highlights common failure modes, and provides a 4-item verification checklist.

## 2. When to Use & Sample Prompts / Khi nào sử dụng & Câu lệnh mẫu

- Running a single-node web app, edge service, or desktop/local-first backend backed by SQLite.
- Encountering SQLITE_BUSY database locked errors under concurrent reads and writes.
- Adding continuous point-in-time backup replication to S3-compatible storage via Litestream.

**Sample Prompts (EN / VI):**
- *"Use `sql-sqlite-embedded-wal-tuning` to execute Production SQLite Tuning with WAL Mode, Litestream, and Pragmas for my current project."*
- *"Áp dụng skill `sql-sqlite-embedded-wal-tuning` (Tinh chỉnh SQLite Production với WAL Mode, Litestream và Pragmas) cho dự án hiện tại và xuất checklist nghiệm thu."*
- *"Generate the required input template and verification checklist for Production SQLite Tuning with WAL Mode, Litestream, and Pragmas."*

## 3. Core Principles & Standards / Nguyên tắc & Tiêu chuẩn

- Enable journal_mode = WAL so readers never block writers and writers never block readers.
- Use a single writer connection pool (or serialized write queue) paired with a multi-reader pool and busy_timeout to eliminate SQLITE_BUSY spikes.
- Enable PRAGMA foreign_keys = ON per connection because SQLite disables foreign key enforcement by default.

## 4. Required Inputs / Dữ liệu đầu vào

| Input Field | Requirement & Format |
| :--- | :--- |
| **Runtime & Driver** | Node (better-sqlite3/libsql), Go (modernc/mattn), Python (sqlite3), or Rust (rusqlite/sqlx). |
| **Workload Profile** | Reads/sec, writes/sec, average transaction size, and DB file size. |
| **Durability & Backup Target** | S3/R2/GCS bucket for Litestream replication and acceptable RPO. |
| **Deployment Environment** | Local NVMe volume vs container ephemeral/network storage (avoid NFS for SQLite). |

**Sample JSON Payload (`input.json`):**
```json
{
  "Runtime & Driver": "<Node (better-sqlite3/libsql), Go (modernc/mattn)>",
  "Workload Profile": "<Reads/sec, writes/sec, average transaction size,>",
  "Durability & Backup Target": "<S3/R2/GCS bucket for Litestream replication and >",
  "Deployment Environment": "<Local NVMe volume vs container ephemeral/network>"
}
```

## 5. Step-by-Step Workflow / Quy trình thực hiện từng bước

### Step 1: Apply Production Connection Pragmas
  - Set PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL; (safe in WAL mode against app crashes, fast fsync profile).
  - Set PRAGMA busy_timeout = 5000; PRAGMA foreign_keys = ON; PRAGMA temp_store = MEMORY; and negative cache_size (e.g., -64000 for 64 MB) on every connection.

### Step 2: Configure Writer/Reader Concurrency
  - Use BEGIN IMMEDIATE for write transactions so SQLite acquires the write lock upfront instead of upgrading mid-transaction (which bypasses busy_timeout and throws SQLITE_BUSY immediately).
  - Separate a 1-connection writer pool from a N-connection read-only pool in the application.

### Step 3: Enforce Strict Schema Types
  - Use SQLite STRICT tables (SQLite 3.37+) to reject type coercion bugs at insert time.
  - Store timestamps as ISO-8601 UTC strings or Unix epoch integers consistently.

### Step 4: Manage WAL Checkpointing and Maintenance
  - Monitor -wal file growth; long-running read transactions pin the WAL and prevent checkpoint truncation.
  - Run PRAGMA optimize; periodically (e.g., on connection close or daily) and VACUUM only during maintenance windows if needed.

### Step 5: Configure Litestream Continuous Replication
  - Attach Litestream sidecar/process replicating WAL frames to S3/R2 every 1-10 seconds.
  - Test litestream restore to a fresh disk and verify PRAGMA integrity_check; passes.

## 6. Rules, Formulas & Guardrails / Quy tắc & Định mức kiểm soát

- Lock Upgrade Rule: Always start write transactions with BEGIN IMMEDIATE; deferred BEGIN that later writes will fail with SQLITE_BUSY without waiting for busy_timeout.
- WAL Durability: synchronous = NORMAL is crash-safe in WAL mode (only power-loss on last commit can roll back); use FULL for strict power-loss durability.
- Storage Rule: Never place a WAL-mode SQLite database on NFS or multi-writer network filesystems (locking semantics are unsafe).

## 7. Common Pitfalls & Verification Checklist / Lỗi thường gặp & Checklist nghiệm thu

### Common Pitfalls to Avoid
- [!] Forgetting PRAGMA foreign_keys = ON on each new connection, silently allowing orphaned child rows.
- [!] Using deferred BEGIN for read-then-write transactions, causing immediate SQLITE_BUSY errors despite busy_timeout = 5000.
- [!] Running SQLite on a shared network filesystem (NFS/EFS) with multiple containers writing to the same file, leading to database corruption.

### Verification Checklist
- [ ] Connection initialization script with production PRAGMAs and BEGIN IMMEDIATE pattern.
- [ ] Separate reader/writer pool configuration.
- [ ] Litestream YAML config with S3/R2 target and retention policy.
- [ ] Verified restore drill output with PRAGMA integrity_check.

## 8. Installation & Repository Layout / Hướng dẫn Cài đặt & Cấu trúc Kho

### Quick Install / Cài đặt nhanh
```bash
git clone https://github.com/vbc-official/sql-sqlite-embedded-wal-tuning.git
```

- **Antigravity Plugin:** Copy this repository into `%USERPROFILE%\.gemini\config\plugins\sql-sqlite-embedded-wal-tuning` (Windows) or `~/.gemini/config/plugins/sql-sqlite-embedded-wal-tuning` (macOS/Linux).
- **Standalone Skill (Antigravity / Claude Code / Codex / Cursor / Gemini CLI):** Copy `skills/sql-sqlite-embedded-wal-tuning/` into `.agents/skills/sql-sqlite-embedded-wal-tuning` or `.claude/skills/sql-sqlite-embedded-wal-tuning`.

### Repository Layout / Cấu trúc tệp
```text
sql-sqlite-embedded-wal-tuning/
├── SKILL.md                              # Bilingual EN/VI agent instruction specification
├── skills/sql-sqlite-embedded-wal-tuning/SKILL.md         # Plugin-compatible skill path
├── plugin.json                           # Antigravity plugin manifest
├── README.md                             # Bilingual EN/VI user & SEO guide
└── assets/icon.svg
```

## License / Giấy phép

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).
