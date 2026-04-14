# Changelog

Todos los cambios relevantes de este repositorio se documentan en este archivo.
El formato sigue la convención [Keep a Changelog](https://keepachangelog.com/es/1.1.0/).

---

## [Unreleased]

### Added
- **`dotnet-upgrade-versions`** — Nueva skill de migración por fases hacia .NET 10 para soluciones en .NET 6/7/8/9: upgrade de TFM, paquetes NuGet, Dockerfiles, migración de `Newtonsoft.Json` a `System.Text.Json`, reemplazo de MediatR por WolverineFx y eliminación de AutoMapper en favor de proyecciones LINQ y mapping manual.
- **`dotnet-testing`** — Agregados `evals/evals.json` con 3 test cases (unit, integration y worker) con assertions objetivamente verificables como baseline de calidad.
- **`dotnet-upgrade-versions`** — Agregados `evals/evals.json` con 8 test cases cubriendo: migración Fase 1 (incluyendo multi-targeting y respeto de scope del usuario), diagnóstico read-only Fase 0, migración MediatR→Wolverine Fase 4, fase bloqueada con breaking change, dependencias transitivas y behaviors complejos.
- **`dotnet-upgrade-versions`** — `references/phase-4-mediatr-to-wolverine.md`: nueva sección "Behaviors MediatR — Inventario y Análisis" con tabla de tipos de behavior, orden INVERSO de ejecución (crítico para evitar race conditions), ejemplos compilables de migración para `ValidationBehavior`, `LoggingBehavior` y `TransactionBehavior`, y listado de 5 riesgos específicos del `TransactionBehavior`.
- **`dotnet-upgrade-versions`** — `references/phase-5-automapper-to-linq.md`: nueva clasificación de `ReverseMap` en 5 tiers por complejidad, criterio de inviabilidad matemática de ReverseMap (campos computados irreversibles), patrón Domain Service para Tier 4, estrategia de refactorización de custom resolvers y plan secuencial Fase 5a/5b/5c por nivel de riesgo.

### Changed
- **`dotnet-testing`** — Se actualizó la skill para separar comandos y referencias por tipo de prueba: `/unit-testing`, `/integration-test` y `/worker-test`; además se incorporó guía específica para pruebas de workers/handlers con Wolverine e `IHost`.
- **`dotnet-testing`** — Se ajustó la guía de integración para que dependencias HTTP externas usen exclusivamente `WireMock.Net`, evitando recomendar stubs HTTP manuales o clientes fake.
- **`dotnet-testing`** — Corregida inconsistencia en tabla de paquetes NuGet: `/worker-test` no requiere `Microsoft.AspNetCore.Mvc.Testing` (ahora alineado con el `.csproj` de la referencia).
- **`dotnet-testing`** — Corregido template genérico de clase de test en `references/unit-testing.md`: el SUT ahora se instancia por constructor con mocks inyectados en lugar de una llamada estática.
- **`dotnet-testing`** — Expandido el checklist de calidad en `SKILL.md` con una línea de razonamiento por cada ítem; reescrita la sección WireMock para explicar por qué es el mecanismo exclusivo para dependencias HTTP.
- **`dotnet-testing`** — Agregados TOC al inicio de `references/integration-test.md` (440 líneas) y `references/worker-test.md` (359 líneas).
- **`dotnet-upgrade-versions`** — Eliminadas las secciones `## Fase 1/2/3` del `SKILL.md` que duplicaban los checklists operativos ya definidos en las referencias; el mapa de fases pasa a ser el punto de entrada lean hacia cada referencia.
- **`dotnet-upgrade-versions`** — Reescritas las reglas de seguridad con la consecuencia explícita de violar cada una (Send vs PublishAsync, pipelines MediatR, materialización en memoria, etc.).
- **`dotnet-upgrade-versions`** — Mejorada la `description` del frontmatter: lenguaje asertivo con `SIEMPRE`, estructura clara qué-hace / cuándo-activar, cubre el modo diagnóstico como trigger explícito.
- **`dotnet-upgrade-versions`** — Eliminado artefacto `# ` vacío al final del `SKILL.md`.
- **`dotnet-upgrade-versions`** — `references/phase-4-mediatr-to-wolverine.md`: índice de contenidos actualizado para incluir la nueva sección de behaviors; paso 5 del checklist operativo ahora referencia explícitamente la sección de behaviors del mismo archivo en lugar de una instrucción genérica.
- **`dotnet-upgrade-versions`** — `references/phase-5-automapper-to-linq.md`: índice de contenidos actualizado para incluir las nuevas subsecciones 1.1–1.4 y el plan 5a/5b/5c; "Riesgos a vigilar" extendido con el riesgo de ejecutar Fase 5c antes de validar Fase 5b.
- `README.md` — Se amplió la descripción de `dotnet-testing` para reflejar los tres flujos de pruebas y sus stacks principales.
- `README.md` — Se agregó `dotnet-upgrade-versions` a la estructura del repositorio y a la tabla de skills disponibles.

---

## [0.2.0] — 2026-03-26

### Added
- **`mermaid-diagrams`** — Skill de diagramación profesional con Mermaid: guía de selección de tipo de diagrama (C4 Context/Container/Component, architecture-beta, flowchart, sequenceDiagram, classDiagram, erDiagram, stateDiagram-v2, gitGraph, gantt), presupuesto de tamaño por tipo, estrategias de layout (dagre vs. ELK con `BRANDES_KOEPF` / `NETWORK_SIMPLEX` / `LINEAR_SEGMENTS`), ejemplos de inicio rápido y referencias detalladas en `references/` para cada tipo de diagrama.

---

## [0.1.0] — 2026-03-08

### Added
- Repositorio inicial con estructura base `skills/` y `agents/` (próximamente).
- **`dotnet-api-standards`** — Estándares para ASP.NET Core Web API: controladores CQRS, manejo global de errores, validación de modelos, Swagger/OpenAPI, versionado de API, CORS, autenticación y middleware pipeline.
- **`dotnet-architecture`** — Arquitectura DDD y CQRS con WolverineFx/MediatR: modelado de dominio (entidades, agregados, value objects), boundaries de capas y composición de infraestructura.
- **`dotnet-azure-blob-storage`** — Integración Azure Blob Storage: cliente con DI, autenticación por connection string o access key, operaciones de upload/download y generación de SAS URLs.
- **`dotnet-azure-keyvault`** — Azure Key Vault con Managed Identity (`DefaultAzureCredential`), extensión `AddAzureKeyVault`, `KeyVaultSecretManager` personalizado y convenciones de nomenclatura de secretos.
- **`dotnet-code-quality`** — Estándares de calidad: complejidad ciclomática, optimizaciones EF Core, estrategias de caché (Memory/Redis), reglas SonarQube/SonarCloud y principios SOLID.
- **`dotnet-csharp-standards`** — Estándares de código C# 14 / .NET 10: sintaxis moderna, records, pattern matching, inmutabilidad y DI patterns.
- **`dotnet-elastic-apm`** — Observabilidad: Serilog con Elasticsearch sink, Elastic APM con data streams, enriquecimiento de logs y configuración por entorno.
- **`dotnet-menu-principal-integration`** — Skill de integración con el Menú Principal del Gestor de Seguridad de Agaval.
- **`dotnet-nuget-packages`** — Política de gestión de dependencias NuGet: paquetes de arquitectura base, política de versiones estables y resolución de conflictos.
- **`dotnet-testing`** — Estándares de pruebas: patrón AAA, builders de datos de prueba, `WebApplicationFactory`, in-memory DB, WireMock.Net y cobertura mínima del 80 %.
- `README.md` con descripción del repositorio, tabla de skills, estructura de carpetas e instrucciones de contribución.
- `CHANGELOG.md` (este archivo).
