
param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFile
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

$testDatabase = "personal_expense_tracker_restore_test"
$containerBackup = "/tmp/expense_tracker_restore_test.dump"
$containerName = "expense_tracker_db"

$testDatabaseCreated = $false

try {
    $resolvedBackup = (Resolve-Path $BackupFile).Path

    if ((Get-Item $resolvedBackup).Length -eq 0) {
        throw "The backup file is empty."
    }

    $dbUser = docker compose exec -T db printenv POSTGRES_USER

    if ($LASTEXITCODE -ne 0 -or -not $dbUser) {
        throw "Could not determine the PostgreSQL user."
    }

    $dbUser = "$dbUser".Trim()

    Write-Host "Copying backup to the database container..."

    docker cp $resolvedBackup "${containerName}:$containerBackup"

    if ($LASTEXITCODE -ne 0) {
        throw "Could not copy the backup."
    }

    Write-Host "Preparing the temporary database..."

    docker compose exec -T db dropdb --if-exists -U $dbUser $testDatabase

    if ($LASTEXITCODE -ne 0) {
        throw "Could not remove the previous test database."
    }

    docker compose exec -T db createdb -U $dbUser -O $dbUser $testDatabase

    if ($LASTEXITCODE -ne 0) {
        throw "Could not create the test database."
    }

    $testDatabaseCreated = $true

    Write-Host "Restoring the backup..."

    docker compose exec -T db pg_restore --exit-on-error --no-owner --no-privileges -U $dbUser -d $testDatabase $containerBackup

    if ($LASTEXITCODE -ne 0) {
        throw "Database restoration failed."
    }

    Write-Host "Checking restored tables..."

    $tableCount = docker compose exec -T db psql -U $dbUser -d $testDatabase -t -A -c "SELECT count(*) FROM pg_tables WHERE schemaname = 'public';"

    if ($LASTEXITCODE -ne 0) {
        throw "Could not check the restored tables."
    }

    $tableCount = [int]("$tableCount".Trim())

    if ($tableCount -le 0) {
        throw "No tables were found in the restored database."
    }

    $migrationVersion = docker compose exec -T db psql -U $dbUser -d $testDatabase -t -A -c "SELECT version_num FROM alembic_version;"

    if ($LASTEXITCODE -ne 0) {
        throw "Could not check the Alembic migration version."
    }

    $migrationVersion = "$migrationVersion".Trim()

    if (-not $migrationVersion) {
        throw "The Alembic migration version is missing."
    }

    Write-Host ""
    Write-Host "Backup restoration completed successfully."
    Write-Host "Restored tables: $tableCount"
    Write-Host "Alembic version: $migrationVersion"
}
finally {
    if ($testDatabaseCreated) {
        Write-Host "Removing the temporary database..."

        docker compose exec -T db dropdb --if-exists -U $dbUser $testDatabase

        if ($LASTEXITCODE -ne 0) {
            Write-Warning "Could not remove the temporary database."
        }
    }

    docker compose exec -T db rm -f $containerBackup | Out-Null
}
