# Skills del proyecto

Skills de Claude Code del proyecto en `.claude/skills/` (movidas desde `.opencode/` el 05-12-2026; mismo formato).

## Firecrawl

- **Origen:** <https://github.com/firecrawl/skills>
- **Commit instalado:** `1d4b0728d0f448cafef2eb8370c907fde7cb6f42` (rama `main`)
- **Fecha de instalación:** 2026-11-27
- **Licencia:** ISC (Copyright (c) Firecrawl)
- **Modo:** copia estática, sin submódulo ni script de actualización. Para actualizar, volver a copiar desde el origen y actualizar el commit de esta nota.

Instaladas (8 de las 38 del catálogo). El 05-12-2026 se quitaron `firecrawl`, `firecrawl-scrape`, `firecrawl-search`, `firecrawl-agent`, `firecrawl-monitor`, `firecrawl-research-index` y `firecrawl-developer-index`, porque ya están instaladas de forma global:

| Origen | Skill |
| --- | --- |
| `skills/core` | `firecrawl-map`, `firecrawl-crawl`, `firecrawl-download`, `firecrawl-parse`, `firecrawl-interact`, `firecrawl-alexandria` |
| `skills/workflows` | `firecrawl-deep-research`, `firecrawl-research-papers` |

No instaladas: `skills/build/*` (integración de la API en código) y el resto de `skills/workflows/*` (recetas de lead-gen, SEO, e-commerce, etc.), por no ser relevantes para la fase actual del proyecto.

## Requisitos de uso

Las skills invocan la CLI de Firecrawl (`firecrawl` o `npx firecrawl-cli`), que necesita instalación y credenciales (`FIRECRAWL_API_KEY`, o la capa gratuita sin clave). La guía de instalación está en la skill global `firecrawl`.

Instalar una skill **no autoriza** su uso: según `AGENTS.md`, el uso de APIs externas y la descarga masiva de datos requieren aprobación explícita. Las salidas de la CLI se escriben en `.firecrawl/` (ignorado por git).

## Estructura

```text
.claude/skills/
└── <id>/
    └── SKILL.md   # el ID de la skill es el nombre del directorio
```
