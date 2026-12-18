<#
.SYNOPSIS
PowerShell runner for standalone skill repository sql-sqlite-embedded-wal-tuning.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/sql-sqlite-embedded-wal-tuning'
)

$ErrorActionPreference = 'Stop'
$SkillId = '063'
$SkillSlug = 'sql-sqlite-embedded-wal-tuning'
$RepoUrl = 'https://github.com/vbc-official/sql-sqlite-embedded-wal-tuning.git'

$RequiredInputs = @(
    @{ Field = 'Runtime & Driver'; Detail = 'Node (better-sqlite3/libsql), Go (modernc/mattn), Python (sqlite3), or Rust (rusqlite/sqlx).' },
    @{ Field = 'Workload Profile'; Detail = 'Reads/sec, writes/sec, average transaction size, and DB file size.' },
    @{ Field = 'Durability & Backup Target'; Detail = 'S3/R2/GCS bucket for Litestream replication and acceptable RPO.' },
    @{ Field = 'Deployment Environment'; Detail = 'Local NVMe volume vs container ephemeral/network storage (avoid NFS for SQLite).' }
)
$Checklist = @(
    'Connection initialization script with production PRAGMAs and BEGIN IMMEDIATE pattern.',
    'Separate reader/writer pool configuration.',
    'Litestream YAML config with S3/R2 target and retention policy.',
    'Verified restore drill output with PRAGMA integrity_check.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Production SQLite Tuning with WAL Mode, Litestream, and Pragmas'
            Category = 'Database & SQL Engineering'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
