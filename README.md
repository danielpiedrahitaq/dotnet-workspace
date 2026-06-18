# dotnet-workspace

Repositorio centralizado de **skills** y **agentes** reutilizables para el ecosistema .NET, diseñados para integrarse con Claude Code y el Claude Agent SDK. Proporciona estándares, patrones y guías especializadas que potencian el desarrollo de software con inteligencia agentica.

---

## Propósito

Este workspace actúa como fuente única de verdad para:

- **Skills**: instrucciones reutilizables que Claude Code carga bajo demanda para aplicar estándares y patrones .NET consistentes en cualquier proyecto.
- **Agentes** *(próximamente)*: agentes especializados que automatizan flujos de trabajo complejos dentro del ecosistema .NET.

---

## Estructura del repositorio

```
dotnet-workspace/
├── skills/                          # Skills instalables para Claude Code
│   ├── dotnet-api-standards/        # Estándares ASP.NET Core Web API
│   ├── dotnet-architecture/         # DDD y CQRS con WolverineFx/MediatR
│   ├── dotnet-azure-blob-storage/   # Integración Azure Blob Storage
│   ├── dotnet-azure-keyvault/       # Azure Key Vault + Managed Identity
│   ├── dotnet-code-quality/         # Calidad de código y SonarQube
│   ├── design-aplicativos-icons/    # Iconos SVG corporativos de módulos
│   ├── dotnet-elastic-apm/          # Serilog + Elasticsearch + Elastic APM
│   ├── dotnet-menu-principal-integration/ # Integración Menú Principal Agaval
│   ├── dotnet-nuget-packages/       # Gestión de dependencias NuGet
│   ├── dotnet-testing/              # Pruebas unitarias e integración
│   ├── dotnet-upgrade-versions/     # Migraciones por fases hacia .NET 10
│   └── mermaid-diagrams/            # Diagramas profesionales con Mermaid
├── agents/                          # Agentes especializados (próximamente)
├── CHANGELOG.md                     # Historial de cambios del repositorio
└── README.md
```

---

## Skills disponibles

| Skill | Descripción |
|-------|-------------|
| `dotnet-api-standards` | Controladores limpios con CQRS, manejo global de errores, validación, Swagger/OpenAPI, versionado, seguridad (CORS, auth) y middleware. |
| `dotnet-architecture` | Arquitectura DDD y CQRS con WolverineFx (`IMessageBus`): modelado de dominio (entidades, agregados, value objects), capas (Domain / Application / Infrastructure / Presentation) y composición de DI. |
| `dotnet-azure-blob-storage` | Consumo de Azure Blob Storage con autenticación por connection string o access key, upload/download y generación de SAS URLs. |
| `dotnet-azure-keyvault` | Azure Key Vault con Managed Identity (`DefaultAzureCredential`), extensión `AddAzureKeyVault`, `KeyVaultSecretManager` personalizado y convenciones de nomenclatura. |
| `dotnet-code-quality` | Revisión de complejidad ciclomática, consultas EF Core con `AsNoTracking`, caché (Memory / Redis), reglas SonarQube/SonarCloud y principios SOLID. |
| `dotnet-elastic-apm` | Serilog con Elasticsearch sink, Elastic APM con data streams, enriquecimiento de logs (`app-name`, `app-type`) y niveles por entorno. |
| `dotnet-menu-principal-integration` | Integración con el Menú Principal del Gestor de Seguridad de Agaval en aplicaciones .NET. |
| `dotnet-nuget-packages` | Política de versiones NuGet, paquetes de arquitectura base (WolverineFx, FluentValidation, EF Core, Serilog, etc.) y resolución de conflictos. |
| `dotnet-testing` | Generación de pruebas en .NET 10 con xUnit: unitarias (`/unit-testing` + NSubstitute), integración API (`/integration-test` + `WebApplicationFactory`, InMemory DB y `WireMock.Net` como estrategia exclusiva para dependencias HTTP externas) y workers/handlers (`/worker-test` + `IHost`). |
| `dotnet-upgrade-versions` | Migración autónoma por fases de .NET 6/7/8/9 a .NET 10: actualización de TFM, paquetes, Dockerfiles y testing; reemplazo de `Newtonsoft.Json` por `System.Text.Json`, de MediatR por WolverineFx y de AutoMapper por proyecciones LINQ/manual mapping. |
| `mermaid-diagrams` | Diagramas profesionales con sintaxis Mermaid: C4 (Context/Container/Component), arquitectura cloud, diagramas de clases, ERD, secuencia, flowcharts, grafos Git y Gantt. Incluye guía de selección de tipo, presupuesto de tamaño, estrategias de layout (dagre/ELK) y referencias detalladas por tipo. |
| `design-aplicativos-icons` | Generación de iconos SVG corporativos para módulos de aplicación con estilo consistente, 3 alternativas por módulo y sistema de diseño fijo (pictograma + label + frame). |

---

## Steering (reglas always-on)

Los estándares de C#/coding style (`dotnet-csharp-standards`), convenciones de EF Core, estructura de proyecto, seguridad y WolverineFx se aplican automáticamente vía [steering files](.kiro/steering/) cuando se trabaja con archivos relevantes. No requieren instalación — se activan por contexto de archivo.

---

## Cómo usar los skills

Los skills se instalan a nivel de workspace de Claude Code. Una vez instalados, Claude los carga automáticamente cuando detecta el contexto relevante.

```bash
# Desde la raíz del proyecto destino
claude skill install <ruta-al-skill>
```

Cada skill contiene:
- `SKILL.md` — definición del skill con `name`, `description` y el contenido de instrucciones.
- `references/` — archivos de referencia con ejemplos de código y patrones detallados.

---

## Contribuir

1. Crea una carpeta bajo `skills/` con el nombre del skill (formato `dotnet-<nombre>` para skills .NET, o nombre descriptivo para skills de propósito general).
2. Incluye al menos un `SKILL.md` siguiendo el frontmatter estándar (`name`, `description`).
3. Agrega referencias en `references/` si el skill requiere ejemplos extensos.
4. Registra el cambio en [CHANGELOG.md](CHANGELOG.md).

---

## Tecnologías de referencia

- .NET 10 / C# 14
- ASP.NET Core Web API
- WolverineFx (CQRS — `IMessageBus`)
- Entity Framework Core
- Azure (Blob Storage, Key Vault, Managed Identity)
- Serilog + Elasticsearch + Elastic APM
- xUnit + FluentAssertions + WireMock.Net
- SonarQube / SonarCloud
