# Authentication and Access Control

This guide describes the KilimoSmart authentication changes, role permissions, and commands for starting the application and provisioning accounts.

## What changed

- Public signup creates farmer accounts only. A signup request cannot grant `admin` or `loan_officer` privileges or attach the account to an arbitrary farmer record.
- API role checks protect write operations. Hiding controls in the client is only a usability measure; the API enforces the permissions.
- Farmer accounts have read-only access to their linked farmer, plot, telemetry, credit score, and advisory records. Requests for another farmer's records return not found.
- Loan officers can create and update farmer and plot records, ingest telemetry, and evaluate credit scores and advisories. They cannot delete farmer or plot records, run simulations, or edit the knowledge base.
- Administrators can perform all operational actions, delete farmer and plot records, manage the advisory knowledge base, and run simulations.
- A farmer account must be linked to a farmer record before it can see farm data. This account-to-record link is assigned through the trusted terminal command below.
- JWT signing now requires a configured secret of at least 32 bytes. Docker Compose passes `SECRET_KEY` to the API and consumer. The repository `.env.example` leaves it blank so a deployment must configure its own value.
- The telemetry consumer's Python syntax error was fixed by escaping the topic prefix before building the subscription pattern.

## Initial setup and start

Run these commands in PowerShell from the repository root. Create a local environment file once, then set `SECRET_KEY` to a unique random value of at least 32 bytes. Keep `.env` private and do not commit it.

```powershell
Copy-Item .env.example .env
```

You can generate a secret and insert it into `.env` without printing the value:

```powershell
$secret = python -c "import secrets; print(secrets.token_urlsafe(48))"
$path = (Resolve-Path -LiteralPath '.env').Path
$lines = [System.IO.File]::ReadAllLines($path)
$updated = $lines | ForEach-Object { if ($_ -match '^SECRET_KEY=') { "SECRET_KEY=$secret" } else { $_ } }
[System.IO.File]::WriteAllLines($path, $updated, [System.Text.UTF8Encoding]::new($false))
```

Start or rebuild the app services:

```powershell
docker compose up -d --build
```

To rebuild only the API, consumer, and web client after code changes:

```powershell
docker compose up -d --build server consumer client
```

The app is available at `http://localhost:3000`; the API docs are at `http://localhost:8000/docs`.

## Trusted account commands

Run each command in a terminal after the Compose services are up. Passwords are prompted for without echoing.

Create the first administrator:

```powershell
docker compose exec server python -m app.cli create-admin
```

Create a loan officer:

```powershell
docker compose exec server python -m app.cli create-loan-officer
```

Link a farmer's signup account to an existing farmer record. The command prompts for the account email and farmer record ID:

```powershell
docker compose exec server python -m app.cli link-farmer
```

The shared account provisioning service is ready to be used by a future admin invitation flow. Email invitations are not implemented yet; until then, create administrator accounts from a trusted terminal.

## Operations and troubleshooting

Follow API and consumer logs:

```powershell
docker compose logs -f server consumer
```

Stop the containers while keeping the database volume:

```powershell
docker compose down
```

If `SECRET_KEY` is missing or too short, the API and consumer fail to start. Configure the key in `.env`, then run the build command again. Changing `SECRET_KEY` invalidates existing access tokens, so users must sign in again.

The PostgreSQL collation-version messages are database maintenance warnings and are separate from the fixed consumer syntax error. Do not run `ALTER DATABASE ... REFRESH COLLATION VERSION` until affected indexes and other collation-dependent objects have been assessed and rebuilt as needed.

