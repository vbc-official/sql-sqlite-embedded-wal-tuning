---
name: sql-sqlite-embedded-wal-tuning
description: >-
  Use when: Running a single-node web app, edge service, or desktop/local-first backend backed by SQLite. Configures SQLite for concurrent single-node production web services using WAL mode, busy timeouts, strict tables, and continuous Litestream replication. Produces: Connection initialization script with production PRAGMAs and BEGIN IMMEDIATE pattern. | Kích hoạt khi cần: Tinh chỉnh SQLite Production với WAL Mode, Litestream và Pragmas - Cấu hình SQLite cho dịch vụ web production đơn node đồng thời cao bằng chế độ WAL, busy timeouts, strict tables và sao lưu liên tục với Litestream..
---

# Production SQLite Tuning with WAL Mode, Litestream, and Pragmas (Tinh chỉnh SQLite Production với WAL Mode, Litestream và Pragmas)

> **Language Rule / Quy tắc ngôn ngữ:** Respond in the user's language (English or Vietnamese) or bilingually when requested.
> **Category / Danh mục:** Database & SQL Engineering | **Repository:** `vbc-official/sql-sqlite-embedded-wal-tuning`
> **VI Summary:** Cấu hình SQLite cho dịch vụ web production đơn node đồng thời cao bằng chế độ WAL, busy timeouts, strict tables và sao lưu liên tục với Litestream.

## 1. When to Use / Khi nào kích hoạt
- Running a single-node web app, edge service, or desktop/local-first backend backed by SQLite.
- Encountering SQLITE_BUSY database locked errors under concurrent reads and writes.
- Adding continuous point-in-time backup replication to S3-compatible storage via Litestream.

## 2. Core Principles & Standards / Nguyên tắc & Tiêu chuẩn
- Enable journal_mode = WAL so readers never block writers and writers never block readers.
- Use a single writer connection pool (or serialized write queue) paired with a multi-reader pool and busy_timeout to eliminate SQLITE_BUSY spikes.
- Enable PRAGMA foreign_keys = ON per connection because SQLite disables foreign key enforcement by default.

## 3. Required Inputs / Dữ liệu đầu vào
| Input Field | Requirement & Format |
| :--- | :--- |
| **Runtime & Driver** | Node (better-sqlite3/libsql), Go (modernc/mattn), Python (sqlite3), or Rust (rusqlite/sqlx). |
| **Workload Profile** | Reads/sec, writes/sec, average transaction size, and DB file size. |
| **Durability & Backup Target** | S3/R2/GCS bucket for Litestream replication and acceptable RPO. |
| **Deployment Environment** | Local NVMe volume vs container ephemeral/network storage (avoid NFS for SQLite). |

## 4. Step-by-Step Workflow / Quy trình thực hiện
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

## 5. Rules, Formulas & Guardrails / Quy tắc kiểm soát
- Lock Upgrade Rule: Always start write transactions with BEGIN IMMEDIATE; deferred BEGIN that later writes will fail with SQLITE_BUSY without waiting for busy_timeout.
- WAL Durability: synchronous = NORMAL is crash-safe in WAL mode (only power-loss on last commit can roll back); use FULL for strict power-loss durability.
- Storage Rule: Never place a WAL-mode SQLite database on NFS or multi-writer network filesystems (locking semantics are unsafe).

## 6. Common Pitfalls & Verification Checklist / Lỗi thường gặp & Checklist nghiệm thu
### Common Pitfalls to Avoid
- [!] Forgetting PRAGMA foreign_keys = ON on each new connection, silently allowing orphaned child rows.
- [!] Using deferred BEGIN for read-then-write transactions, causing immediate SQLITE_BUSY errors despite busy_timeout = 5000.
- [!] Running SQLite on a shared network filesystem (NFS/EFS) with multiple containers writing to the same file, leading to database corruption.

### Verification Checklist
- [ ] Connection initialization script with production PRAGMAs and BEGIN IMMEDIATE pattern.
- [ ] Separate reader/writer pool configuration.
- [ ] Litestream YAML config with S3/R2 target and retention policy.
- [ ] Verified restore drill output with PRAGMA integrity_check.
