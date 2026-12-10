---
name: smartview-protheus-diagnostics
description: >-
  Diagnoses TOTVS Smart View (TReports) errors integrated with Protheus 12,
  analyzes AppServer REST 2.0 and WebApp logs (handling 50MB cp1252/NUL-padded
  files), audits appserver_rest_sv.ini against TDN, triages report failures
  (0 Unknown Error, 400 schema mismatch, 500 SQL/TLPP errors, malformed JSON,
  missing PDFs, Portuguese/English language issues, multi-user access), and
  drafts ready-to-submit TOTVS Central do Cliente tickets. Use whenever a user
  asks to troubleshoot Smart View reports, inspect Protheus REST/Smart View
  logs, validate Smart View across modules for another client, review a
  Smart View REST INI, or open TOTVS support tickets for Smart View bugs.
---

# TOTVS Smart View + Protheus Diagnostics Runbook

Standardized, client-agnostic troubleshooting workflow for **TOTVS Smart View (`TReports`)** integrated with **TOTVS Protheus 12** (all localizations, with focus on Mercado Internacional / LATAM).

> When verifying module-specific TDN pages listed in [tdn-and-error-catalog.md](./references/tdn-and-error-catalog.md), open `https://tdn.totvs.com/pages/viewpage.action?pageId=<ID>` (or use `tdn-explorer` if installed).

---

## 1. Quick Symptom Triage Matrix

Map the symptom reported by the user before guessing or restarting services:

| Symptom in Smart View / Protheus | Most Likely Root Cause | First Action |
| :--- | :--- | :--- |
| **`El servidor no está respondiendo — 0 Unknown Error`** or **`ERR_HTTP2_PROTOCOL_ERROR`** | Usually **NOT a server crash**. A single REST thread aborted with an unhandled `THREAD ERROR` (`.tlpp` bug or invalid char encode) and cut the HTTP stream. | Run [analyze_sv_logs.py](./scripts/analyze_sv_logs.py) on `rest_sv` log; check if another report works before restarting anything. |
| **`400 BadRequest - El esquema no es compatible con el esquema actual del objeto comercial`** | Desynchronized `.trp` vs `.tlpp` Business Object schema (very common when a Backoffice patch is applied to WebApp RPO but not `rest_sv` RPO, or old `.trp` cached in Smart View DB). | Verify both WebApp and `rest_sv` RPOs share the same patch/date; see TDN `881560666`. |
| **`HTTP 500 connectors.native.internal-server-error`** | Runtime `THREAD ERROR` inside Protheus REST (e.g., SQL Error 208 hardcoded company table, nil array in `VALIDAPARAM`, missing field). | Extract exact `THREAD ERROR` + stack trace via [analyze_sv_logs.py](./scripts/analyze_sv_logs.py). |
| **`El contenido devuelto por ERP TOTVS no coincidió con el patrón esperado` (JSON invalid at byte N)** | Invalid/control character or `type mismatch` during JSON serialization (`SERIALIZECHUNKED`). | Check `rest_sv` log for `SERIALIZECHUNKED` + verify if `LIB >= 20261123` (`DFRM3-7255`, TDN `1143029394`) is applied. |
| **`Recurso no encontrado o usuario no tiene acceso al recurso`** | Menu item (`Tipo = Smart View`) points to a custom GUID (`TREPORTS_<uuid>`) from another environment's DB, or missing menu/share permissions. | Check item in `SIGACFG > Menús`; export/import `.trp` from origin Smart View DB or remove obsolete menu entry. |
| **Report has no PDF (`NO tiene formato Informe`)** | Often **standard TOTVS design** (`Relatório = Não`, only `Visão de Dados` / `Tabela Dinâmica`). | Verify against official TDN module index before calling it a bug (see [tdn-and-error-catalog.md](./references/tdn-and-error-catalog.md)). |
| **Smart View UI is in English while Protheus is in Spanish** | Standalone portal (`https://<host>:<sv_port>`) uses browser `Accept-Language`, not Protheus language. | Set browser language to Spanish first, then in Smart View click **`(i)` -> `Redefinir el idioma del navegador`**. |
| **UI is in Spanish, but standard report title/layout is in Portuguese** | Standard `.TRP` lacks Spanish localization (or only ships `es`/`es-ES`, not `es-BO`), falling back to `Padrão` (PT). | Test `es-ES` vs regional tag (`es-BO`); if still PT, log as TOTVS language translation ticket. |
| **Other users don't see standard reports in Smart View portal** | Since **`LIB 20261016`** (`DFRM3-2392`, TDN `1112500328`), standard resources are shared **on demand**. | Each user must open the report **once from Protheus menu** (with menu permission in `SIGACFG`); then it appears in their portal. |
| **Login/JWT auth fails intermittently** | `MV_HVERAO = .T.`, clock skew, multiple Native Connectors, or untrusted SSL cert/SAN. | Verify `MV_HVERAO = .F.` in all companies, **exactly 1 Native Connector**, and valid SAN on cert. |

---

## 2. Step-by-Step Diagnostic Workflow

### Step 1 — Analyze Logs First (Automated)
Always run the bundled helper script on the client's `rest_sv` and WebApp (`rs1`) console logs before proposing restarts or INI edits:

```bash
python scripts/analyze_sv_logs.py "<path/to/console_rest_sv.log>" "<path/to/console_rs1.log>"
```

*(Run from the skill directory, or prefix `scripts/analyze_sv_logs.py` with this skill's folder path.)*

What the script checks automatically (safely stripping `\x00` NUL padding from 50 MB AppServer 24.3 logs and decoding `cp1252`):
- Exact **`THREAD ERROR`** blocks: timestamp, user (`CUSERNAME`), routine/source `.tlpp` + compile date + line number, full call stack, environment, LIB/AppServer/DBAccess versions.
- **`[TLPPREST][ERROR]`**, **SQL Server/Oracle errors**, **`tConnnErrorException`**, and **`APPMON` port `10048`** collisions.
- **OS & AppServer memory health** (proves whether there was real OOM/instability vs an isolated single-thread `.tlpp` bug).
- Add `--json` when feeding results into automated Excel/Word generators.

### Step 2 — Audit `appserver_rest_sv.ini`
When the client shares their REST INI, verify every key against official TDN rules (full reference in [tdn-and-error-catalog.md](./references/tdn-and-error-catalog.md)):
- **`[GENERAL]`:** `MaxStringSize=500` (mandatory `>= 10`, TDN `185747842`). Do **NOT** place `FWLOGMSG_DEBUG` here.
- **`[<ENVIRONMENT>]`:** `Fwtracelog=0` and `FWLOGMSG_DEBUG=0` in production (`1` only while capturing a TOTVS ticket log; TDN `715837025`).
- **`[HTTPV11]`:** `Enable=1`, `TimeOut=300` (prevents premature HTTP drops on heavy reports).
- **`[HTTPREST]`:** `SECURITY=1` (required for auto-discovery, TDN `665287989`), `TLS1_2=1` (accepts TLS 1.2 + 1.3, TDN `185747842`), `VERBOSE=0` in production.
- **`[HTTPURI]`:** `Preparein=ALL`, `Stateless=1` (on-demand licensing, TDN `527852596`), `Instances=4,20,2,2` (TDN `6064822`), `ACCEPT_TIMEOUT=60000`, `INACTIVE_TIMEOUT=900000`, `ACTIVE_TIMEOUT=2700000` (`ACTIVE >= INACTIVE * 3`, TDN `697263324`).
- Check for trailing spaces/tabs on `MAIN=HTTP_START` and `ConsoleLogDate=0`.
- Remind the user to always preserve each environment's own ports, service name, paths, and DB alias when replicating between `DEV`/`TEST`/`PROD`.

### Step 3 — Cross-Check TDN & Backoffice Changelogs
- Use the official module index IDs in [tdn-and-error-catalog.md](./references/tdn-and-error-catalog.md) (`https://tdn.totvs.com/pages/viewpage.action?pageId=<ID>`) to verify:
  1. Whether the report applies to the client's country (`Todos` / `Localizaciones` vs `Solo Brasil`).
  2. Whether `Relatório` (PDF), `Visão de Dados` (VD), and/or `Tabela Dinâmica` (TD) exist by standard design.
  3. Whether the failing `.tlpp` or LIB encode bug already has a published fix (e.g., `LIB 20261123` `DFRM3-7255`).
- If the client provides a patch `chamados.html`, parse it in `cp1252` and cross-reference failing routines/functions before opening tickets.

### Step 4 — Live Browser Validation Rules (When Testing in WebApp + Smart View)
- **Never press `Ctrl+A`** inside Protheus WebApp inputs (types literal `"a"`).
- **Cross-origin iframe workaround:** Smart View iframes embedded in Protheus WebApp render blank/dark-navy in headless/webview browsers; extract the iframe URL and test it directly in the Smart View tab.
- Always record for each report: **PDF works?**, **Excel works?**, **Applies to country (TDN)?**, **Language (`ES`/`PT`/`EN`/`Mixto`)**, **HTTP status**, and **exact error**.

### Step 5 — Draft Clean TOTVS Support Tickets
Follow [totvs-ticket-templates.md](./references/totvs-ticket-templates.md) to route each bug to the right **Product (`Backoffice` vs `Manufatura`) + Module + Agrupador** (1 incident/module per ticket so TOTVS does not bounce it) with exact stack trace, environment header, and screenshots.

---

## 3. Non-Negotiable Safety Guardrails
1. **NEVER insert/edit `SX1` directly via SQL.** Only audit `SX1` read-only via SQL or `SIGACFG`.
2. **NEVER rename or apply another country's `SDF`** (e.g., `sdfbra.txt`, `sdfarg.txt`) onto a different country database (e.g., `BOL`).
3. **NEVER delete menu items in `SIGACFG`** without explicit user confirmation (and verify automatic `#BKP_*` backup).
4. **NEVER wipe/recreate an existing Smart View database** without exporting custom `.trp` resources first.
5. **ALWAYS apply Backoffice/LIB patches to ALL RPOs** of the environment (WebApp RPO **and** dedicated `rest_sv` RPO) to avoid `400 BadRequest` schema mismatches.

---

## References
- [TDN Index & Error Catalog](./references/tdn-and-error-catalog.md)
- [TOTVS Ticket Routing & Templates](./references/totvs-ticket-templates.md)
- [Log Analyzer Script](./scripts/analyze_sv_logs.py)
