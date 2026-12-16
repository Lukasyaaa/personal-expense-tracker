
$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

$backupDirectory = Join-Path $projectRoot "backups"
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupFile = Join-Path $backupDirectory "expense_tracker_$timestamp.dump"
$containerBackup = "/tmp/expense_tracker_backup.dump"

if (-not (Test-Path $backupDirectory)) {
    New-Item -ItemType Directory -Path $backupDirectory | Out-Null
}

Write-Host "Створення резервної копії PostgreSQL..."

docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f /tmp/expense_tracker_backup.dump'

if ($LASTEXITCODE -ne 0) {
    throw "Не вдалося створити дамп PostgreSQL."
}

docker cp "expense_tracker_db:$containerBackup" $backupFile

if ($LASTEXITCODE -ne 0) {
    throw "Не вдалося скопіювати резервну копію на комп'ютер."
}

docker compose exec -T db rm -f $containerBackup | Out-Null

Write-Host ""
Write-Host "Резервну копію успішно створено:"
Write-Host $backupFile
Write-Host "Розмір: $((Get-Item $backupFile).Length) байт"
