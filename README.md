# smartview-protheus-diagnostics

Skill multiplataforma compatible con **Claude Code**, **Claude.ai / Claude Desktop** y **Antigravity** (siguiendo el estándar abierto *Agent Skills*), más un script utilitario en Python para diagnosticar errores de **TOTVS Smart View (`TReports`)** integrado con **TOTVS Protheus 12**, auditar `appserver_rest_sv.ini`, analizar logs de AppServer REST 2.0 / WebApp y redactar tickets listos para la **Central do Cliente TOTVS**.

## Qué incluye

- **`SKILL.md`** — Flujo de diagnóstico paso a paso, matriz rápida de síntomas (`0 Unknown Error`, `400 BadRequest` esquema incompatible, `HTTP 500`, JSON malformado en `SERIALIZECHUNKED`, idioma inglés/portugués vs español, visibilidad multi-usuario `LIB 20261016`, diseño estándar sin PDF) y reglas de seguridad (`SX1`, `SDF`, RPOs).
- **`scripts/analyze_sv_logs.py`** — Analizador rápido en Python (sin dependencias externas, solo librería estándar) que procesa logs de 50 MB+ en `cp1252` limpiando bytes nulos (`\x00`), extrae y deduplica `THREAD ERROR` (usuario, fuente `.tlpp`, fecha, línea y stack completo), errores `[TLPPREST]`, colisiones de puerto `10048`, desconexiones `tConnnErrorException` y resumen de memoria RAM.
- **`references/tdn-and-error-catalog.md`** — Catálogo de IDs oficiales de TDN (índices Smart View por módulo, configuración REST 2.0, `Instances`, timeouts, `Stateless`, `LIB 20261016` / `20261123`, `RpoCustom` y resolución de idiomas).
- **`references/totvs-ticket-templates.md`** — Mapa de ruteo (`PRODUCTO` / `MÓDULO` / `AGRUPADOR`) en Central do Cliente TOTVS, plantilla lista para copiar/pegar y esquema recomendado de Excel de validación (`¿SACA PDF?`, `¿SACA EXCEL?`, `¿TICKET TÉCNICO?`, `¿TICKET IDIOMA?`).

---

## Instalación en Claude Code

### Global (todos tus proyectos)

**Windows (PowerShell):**
```powershell
git clone https://github.com/SerresLegend/smartview-protheus-diagnostics.git "$HOME\.claude\skills\smartview-protheus-diagnostics"
```

**macOS / Linux:**
```bash
git clone https://github.com/SerresLegend/smartview-protheus-diagnostics.git ~/.claude/skills/smartview-protheus-diagnostics
```

### Solo en un proyecto
```bash
git clone https://github.com/SerresLegend/smartview-protheus-diagnostics.git .claude/skills/smartview-protheus-diagnostics
```

Uso en Claude Code: se activa automáticamente al pedir diagnóstico de Smart View / logs de Protheus, o manualmente con `/smartview-protheus-diagnostics`.

---

## Instalación en Claude.ai / Claude Desktop

1. Descargá el repositorio como ZIP (o generá un ZIP con la carpeta `smartview-protheus-diagnostics/` conteniendo `SKILL.md`, `scripts/` y `references/`).
2. En **Claude.ai** o **Claude Desktop**, ir a **Settings → Capabilities → Skills → Upload skill** y subir el `.zip`.

---

## Instalación en Antigravity

### Global (todos tus proyectos)

**Windows (PowerShell):**
```powershell
git clone https://github.com/SerresLegend/smartview-protheus-diagnostics.git "$HOME\.gemini\config\skills\smartview-protheus-diagnostics"
```

**macOS / Linux:**
```bash
git clone https://github.com/SerresLegend/smartview-protheus-diagnostics.git ~/.gemini/config/skills/smartview-protheus-diagnostics
```

### Solo en un proyecto
```bash
git clone https://github.com/SerresLegend/smartview-protheus-diagnostics.git .agents/skills/smartview-protheus-diagnostics
```

---

## Uso directo del analizador de logs (sin agente)

Requiere Python 3.8+ (sin instalar paquetes adicionales):

```powershell
python scripts/analyze_sv_logs.py "C:\ruta\console_rest_sv.log" "C:\ruta\console_rs1.log"
```

Salida en JSON estructurado:

```powershell
python scripts/analyze_sv_logs.py "C:\ruta\console_rest_sv.log" --json
```
