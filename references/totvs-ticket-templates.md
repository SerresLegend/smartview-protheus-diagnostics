# TOTVS Central do Cliente Ticket Routing & Templates

## 1. Routing Rules (Avoid Ticket Bounces)
- **Never combine multiple modules or distinct bugs into 1 ticket.** TOTVS routes by Product + Module queue and enforces 1 incident/routine per ticket.
- **Technical bugs:** Open 1 ticket per routine/root cause (exception: two routines in the exact same module failing with the exact same log stack can be grouped).
- **Language translation requests (PT in Spanish env):** Group **1 ticket per module** attaching a clean table of affected standard routines (confirm browser/Smart View `(i)` is in Spanish and test `es-ES` first).

### Exact Central do Cliente Dropdown Mapping
| Failing Routine Module | `PRODUCTO *` | `MÓDULO *` | `AGRUPADOR DE RUTINA *` |
| :--- | :--- | :--- | :--- |
| `SIGAFIN` (`FINSV*`) | `TOTVS Backoffice (Linea Protheus)` | `Financiero (SIGAFIN)` | `Smart View` (or `Relatórios`) |
| `SIGAEST` (`ESTSV*`) | `TOTVS Backoffice (Linea Protheus)` | `Stock y Costos (SIGAEST)` / `Estoque e Custos` | `Smart View` |
| `SIGACOM` (`COMSV*`) | `TOTVS Backoffice (Linea Protheus)` | `Compras (SIGACOM)` | `Smart View` |
| `SIGAFAT` (`FATSV*`) | `TOTVS Backoffice (Linea Protheus)` | `Facturación (SIGAFAT)` | `Smart View` |
| `SIGAATF` (`ATFSV*`) | `TOTVS Backoffice (Linea Protheus)` | `Ativo Fixo (SIGAATF)` | `Smart View` |
| `SIGACTB` (`CTBSV*`) | `TOTVS Backoffice (Linea Protheus)` | `Contabilidade Gerencial (SIGACTB)` | `Smart View` |
| `SIGAPCP` (`PCPR*`) | **`TOTVS Manufatura (Linea Protheus)`** *(switch Product!)* | `Planejamento e Controle da Produção (SIGAPCP)` | `Smart View` *(fallback if Manufatura not in contract: `TOTVS Backoffice` -> `T Report (TOTVS_REPORT)`)* |

---

## 2. Ready-to-Paste Ticket Template

```text
ASUNTO:
Smart View - <RUTINA> (<Nombre en menú>) - <Error resumido> (<FUENTE.TLPP> línea <N>)

DESCRIPCIÓN:
Al ejecutar el recurso estándar de Smart View <RUTINA> (<Nombre>, tipo: <Informe/VD/TD>)
desde <MÓDULO> > Consultas > Smart View en ambiente Protheus <RELEASE> (<PAÍS>),
el sistema falla con:
- Error visible en pantalla: "<mensaje exacto>"
- HTTP observado: <400 / 500 / 0 Unknown Error / JSON byte N>

Datos del ambiente:
- Release Protheus: <12.1.XXXX> | Localización: <RegionalLanguage=XXX> | BD: <MSSQL/Oracle/Postgres>
- AppServer: <versión> | LIB: <versión/fecha> | DBAccess: <versión>
- Smart View Core/UI: <versión> | Agent: <versión> | License Server: <versión>

Traza exacta en console_rest_sv.log:
<pegar bloque THREAD ERROR + Called from + encabezado TOTVS Environment>

Pasos para reproducir:
1. Ingresar a <MÓDULO> (Grupo <XX> / Sucursal <XXXX>).
2. Abrir Consultas > Smart View > <ruta exacta>.
3. Informar parámetros: <valores usados> y ejecutar.
4. Se reproduce el error adjunto en captura y log.

Solicitamos análisis y corrección en el fuente estándar.
```

---

## 3. Recommended Validation Excel Schema (Multi-Client Deliverable)
When delivering a client validation matrix, include live `COUNTIF` KPIs on Sheet 1 and these executive columns on Sheet 2 so non-technical stakeholders immediately understand what works:
1. `MÓDULO` / `SUBMENÚ` / `NOMBRE EN MENÚ` / `RUTINA`
2. `ESTATUS ACTUAL` (`OK - FUNCIONA`, `OK - ESTÁNDAR SIN INFORME`, `OK - SIN DATOS`, `PENDIENTE MENÚ`, `NO APLICA (SOLO BRASIL)`, `ERROR - TICKET TOTVS`, `ERROR - CUSTOM HEREDADO`)
3. `¿TICKET TÉCNICO TOTVS?` (`SÍ` / `NO`)
4. `¿SACA PDF?` (`SÍ (PDF OK)` / `NO (ERROR)` / `NO (DE FÁBRICA SIN PDF)` / `N/A`)
5. `¿SACA EXCEL?` (`SÍ (EXCEL OK)` / `SÍ (OK SIN DATOS)` / `NO (ERROR)` / `N/A`)
6. `¿TICKET POR IDIOMA?` (`SÍ - PORTUGUÉS / MIXTO` / `NO (ESPAÑOL)` / `N/A`)
7. `N.º TICKET TOTVS` (for tracking opened tickets)
8. `CAUSA TÉCNICA EXACTA (LOG / TDN)`
