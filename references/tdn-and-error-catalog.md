# TDN Reference Catalog & Smart View Error Patterns

Verified TOTVS TDN page IDs (use `tdn-explorer` `get <id>` to re-verify latest dates when auditing a new client).

---

## 1. Core Smart View & REST Architecture TDN Pages

| TDN ID | Topic | Key Takeaway |
| :--- | :--- | :--- |
| **`665287989`** | *Configuração do produto Protheus integrado ao Smart View* | Requires REST 2.0 with `SECURITY=1`, **only 1 Native Connector**, `MV_HVERAO = .F.` in all company groups, dedicated Smart View DB apart from Protheus. |
| **`881560666`** | *FAQ - Protheus/Smart View* | Covers `400 BadRequest - El esquema no es compatible` (mismatch between `.TRP` and Business Object schema), JWT auth, and common setup errors. |
| **`852318694`** | *Configurações do Sistema (Smart View)* | Dedicated SQL Server/PostgreSQL/Oracle storage provider + distributed cache setup. |
| **`657226512`** | *Autenticação Token Protheus* | Configuring Smart View URL + Token Protheus in `SIGACFG`. |
| **`185747842`** | *01. Configuração REST* | Mandatory `[GENERAL] MaxStringSize >= 10`, `SECURITY=1` mandatory from 12.1.2410+, declaring only `TLS1_2=1` accepts both TLS 1.2 and TLS 1.3. |
| **`6064822`** | *Instances* | Format `min, max, min_free, increment` (recommended for Smart View: `Instances=4,20,2,2`). |
| **`697263324`** | *Mudança dos timeouts nas requisições REST 2.0* | `ACTIVE_TIMEOUT >= INACTIVE_TIMEOUT * 3` (min `120000` ms inactive), `ACCEPT_TIMEOUT` default `20000` ms (recommend `60000`). |
| **`527852596`** | *Consumo de Licença por demanda no REST* | `Stateless=1` in `[HTTPURI]` avoids holding Protheus licenses on idle REST threads (~50–80ms per request overhead). |
| **`715837025`** | *Chaves para controle de logs* | `FWLOGMSG_DEBUG` and `Fwtracelog` MUST be declared in the **`[ENVIRONMENT]`** section, NOT `[GENERAL]`. Disable (`0`) in production. |
| **`1112500328`** & **`1112502084`** | *Compartilhamento de Recursos Padrões* (`DFRM3-2392`) | Starting with **`LIB 20261016`**, standard resources are shared **on demand**: each user must execute the report once via Protheus menu to see it in the Smart View portal. |
| **`1049391803`** | *Versão LIB 20261016_P12* | Requires **License Server `>= 3.7.2`** on all releases; includes `DFRM3-2392`, `DFRM3-6446` (perf), `DFRM3-6832` (CSV line breaks). |
| **`1123485354`** & **`1143029394`** | *Versão LIB 20261123_P12* (`DFRM3-7255`) | Fixes invalid DB characters corrupting JSON encode in Smart View Business Objects (`SERIALIZECHUNKED` / malformed JSON) + accented parameter encoding (`DFRM3-6793`). |
| **`628115808`** & **`627726987`** | *RpoCustom / RPOs Segregados* | Custom routines live in `RpoCustom`, separate from `SourcePath` standard RPO; standard patches do not overwrite `RpoCustom` (still test PEs/`ExecAuto` and watch for name collisions). |

---

## 2. Official TDN Module Indices (Check `Todos` vs `Solo Brasil` & `Rel/VD/TD`)

| Module | TDN Index ID | Notes |
| :--- | :---: | :--- |
| **`SIGAFIN`** (Financeiro) | **`754246527`** (+ **`777941899`** Localizaciones) | Lists exact `Relatório / Visão de Dados / Tabela Dinâmica` flags and `Todos` vs `Brasil`. Many FIN reports have `Relatório = Não` by design. |
| **`SIGAEST`** (Estoque e Custos) | **`753648179`** | Standard inventory, Kardex (`ESTSV023`/`041`), stock position (`ESTSV020`), products (`ESTSV022`/`035`/`038`). |
| **`SIGACOM`** (Compras) | **`754247367`** | Purchase orders (`COMSV009`), quotes (`COMSV015`/`020`/`027`). Watch Brazil-only NF reports (`COMSV012`). |
| **`SIGAFAT`** (Faturamento) | **`753633818`** | Several reports (`FATSV005`/`009`/`015`/`027`) became generic for all countries (in 12.1.2510 add via `SIGACFG` if absent). |
| **`SIGAATF`** (Ativo Fixo) | **`793192583`** | Asset register (`ATFSV008`), valued position (`ATFSV003`), inventory (`ATFSV006`), summary by account. |
| **`SIGACTB`** (Contabilidade Gerencial) | **`793192603`** | Trial balances, ledgers, cost center statements (`CTBSV*`). |

---

## 3. Language Resolution Layers (Why UI/Reports Mix EN / ES / PT)

1. **Smart View Standalone Portal (`https://<host>:<port>`):** Reads browser **`Accept-Language`** (`TDN 953013414`, `TDN 789991748`). Check **`(i)` icon (top-right)** -> `Idioma definido por el usuario` / `Redefinir el idioma del navegador`. If a PC's Chrome/Edge is in English, Smart View UI appears in English even if Protheus is in Spanish.
2. **Smart View Opened from Protheus WebApp:** Protheus passes the `language` query parameter (e.g., `es-BO`, `es-AR`, `es-MX`) to the external viewer (`TDN 831829750`, `TDN 969130189`).
3. **Report `.TRP` Content & Titles:** Each `.TRP` has a **Padrão** (default, usually Portuguese for Brazil-authored standard reports) plus optional culture localizations (`TDN 953013414`). If a standard `.TRP` lacks Spanish localization (or only ships `es`/`es-ES` and misses `es-BO`), Smart View falls back to Portuguese while Protheus `SX1` parameters stay in Spanish. Always test `es-ES` briefly before opening a language ticket.

---

## 4. Common Standard-Code Bug Patterns Confirmed in the Wild

1. **JSON Serialization Crash (`SERIALIZECHUNKED`):** `THREAD ERROR: type mismatch on +` in `INTEGRATEDPROVIDER.DATA:SERIALIZECHUNKED` -> malformed JSON (`Path $[1] Byte N`) on Informe or `ERR_HTTP2_PROTOCOL_ERROR` / `0 Unknown Error` on Visión de Datos. Check **`LIB >= 20261123` (`DFRM3-7255`)** or open ticket.
2. **Hardcoded Table Name in Standard SQL:** `SQL Server Error 208: Invalid object name 'SA2T10'` (or `SEKT10`) in `.tlpp` -> developer hardcoded company `T1` instead of `RetSqlName()`. Immediate TOTVS ticket.
3. **Unhandled Empty Array on User Filter (`array out of bounds [1] of [0]`):** Aborts REST thread mid-request -> Smart View shows misleading **`El servidor no está respondiendo — 0 Unknown Error`**. Confirm REST service is still alive in logs; do NOT restart unnecessarily; open TOTVS ticket for the module's `.tlpp`.
4. **RPO Schema Desync (`400 BadRequest`):** Occurs after applying a Backoffice patch that alters a Business Object schema (`.tlpp` + `.trp`, e.g., `DMINA-29166`) to only one RPO or leaving an outdated `.trp` cached. Verify both WebApp and `rest_sv` RPOs match before opening ticket.
5. **`/startup/finish` Blue `!` Warning on Readiness:** Often a false positive during initial 25–30s startup or IPv6 link-local resolution. Always verify `GET https://<host>:<port>/_/health/readiness` (`200 Healthy`) and `/diagnostic` green before troubleshooting.
