---
name: dotnet-nuget-packages
description: "NuGet dependency management and versioning policy for .NET projects. Use when: (1) Adding or updating packages in .csproj files, (2) Setting up new project dependencies, (3) Questions about package versions or stability policies, (4) Configuring core architecture packages (MediatR, FluentValidation, EF Core, Serilog, etc.), (5) Evaluating if a package should be included, or (6) Troubleshooting dependency conflicts."
---

# NuGet Dependency Management

## Package Installation Commands

**ALWAYS use .NET CLI commands** to add, update, or remove packages. Never manually edit .csproj files for package references.

### Adding Packages

```bash
# Add latest stable version (RECOMMENDED)
dotnet add package <PackageName>

# Add specific version
dotnet add package <PackageName> --version <Version>

# Add to specific project
dotnet add <path/to/project.csproj> package <PackageName>
```

### Updating Packages

```bash
# Update specific package to latest version
dotnet add package <PackageName>

# List outdated packages
dotnet list package --outdated
```

### Removing Packages

```bash
# Remove package
dotnet remove package <PackageName>

# Remove from specific project
dotnet remove <path/to/project.csproj> package <PackageName>
```

### Examples

```bash
# Install MediatR
dotnet add package MediatR

# Install specific EF Core version
dotnet add package Microsoft.EntityFrameworkCore.SqlServer --version 8.0.0

# Install to Infrastructure project
dotnet add Infrastructure/Infrastructure.csproj package Serilog.AspNetCore
```

## Verificación de versiones en tiempo real

> **REGLA CRÍTICA:** Nunca cites versiones de paquetes desde tu conocimiento de entrenamiento. Las versiones son información volátil; usa siempre la API de NuGet para obtener la versión actual antes de mencionarla.

### Cómo consultar la última versión estable

Usa `WebFetch` con la API flat-container de NuGet (pública, sin autenticación):

```
GET https://api.nuget.org/v3-flatcontainer/{packagename-en-minúsculas}/index.json
```

La respuesta contiene el array `versions`. El **último elemento sin guion** (`-`) es la versión estable más reciente. Los elementos con `-` son prereleases (`-beta`, `-rc`, `-preview`) y deben ignorarse salvo petición explícita.

### Cuándo hacer esta consulta

Ejecuta el WebFetch SIEMPRE que necesites:
- Responder "¿cuál es la última versión de X?"
- Generar un `.csproj` con `<PackageReference Include="X" Version="Y" />`
- Verificar si una versión citada por el usuario está actualizada
- Proponer cualquier número de versión específico

### Paquetes comunes — URLs de consulta

| Paquete | URL |
|---|---|
| MediatR | `https://api.nuget.org/v3-flatcontainer/mediatr/index.json` |
| FluentValidation | `https://api.nuget.org/v3-flatcontainer/fluentvalidation/index.json` |
| FluentValidation.AspNetCore | `https://api.nuget.org/v3-flatcontainer/fluentvalidation.aspnetcore/index.json` |
| EF Core SQL Server | `https://api.nuget.org/v3-flatcontainer/microsoft.entityframeworkcore.sqlserver/index.json` |
| EF Core Tools | `https://api.nuget.org/v3-flatcontainer/microsoft.entityframeworkcore.tools/index.json` |
| Serilog | `https://api.nuget.org/v3-flatcontainer/serilog/index.json` |
| Serilog.AspNetCore | `https://api.nuget.org/v3-flatcontainer/serilog.aspnetcore/index.json` |
| Serilog.Sinks.Elasticsearch | `https://api.nuget.org/v3-flatcontainer/serilog.sinks.elasticsearch/index.json` |
| Wolverine | `https://api.nuget.org/v3-flatcontainer/wolverine/index.json` |
| Wolverine.Http | `https://api.nuget.org/v3-flatcontainer/wolverine.http/index.json` |
| Mapster | `https://api.nuget.org/v3-flatcontainer/mapster/index.json` |
| xUnit | `https://api.nuget.org/v3-flatcontainer/xunit/index.json` |
| NSubstitute | `https://api.nuget.org/v3-flatcontainer/nsubstitute/index.json` |
| Swashbuckle.AspNetCore | `https://api.nuget.org/v3-flatcontainer/swashbuckle.aspnetcore/index.json` |
| JwtBearer | `https://api.nuget.org/v3-flatcontainer/microsoft.aspnetcore.authentication.jwtbearer/index.json` |

**Patrón general:** nombre del paquete en **minúsculas con puntos conservados** como path segment.

## Version and Stability Policy

- **CRITICAL: Always use the latest stable MAJOR version** of any package.
- **NEVER use prerelease, beta, or release candidate versions** (e.g., `8.0.0-rc1`, `9.0.0-beta.5`) unless explicitly requested by the user for a specific package.
- **OBLIGATORIO:** Usa WebFetch a la API NuGet (ver sección anterior) para verificar la versión actual antes de citar cualquier número de versión. Tu conocimiento de entrenamiento sobre versiones de paquetes está desactualizado.
- Use `dotnet add package <PackageName>` without `--version` to get the latest stable version automatically.
- Regularly check for updates and security patches using `dotnet list package --outdated` and `dotnet list package --vulnerable`.

## Verification and Management

### Check Installed Packages

```bash
# List all packages in project
dotnet list package

# List all packages including transitive dependencies
dotnet list package --include-transitive

# Check for outdated packages
dotnet list package --outdated

# Check for vulnerable packages
dotnet list package --vulnerable
```

### Restore Packages

```bash
# Restore all packages for solution
dotnet restore

# Restore for specific project
dotnet restore <path/to/project.csproj>
```

## Restrictions and Best Practices

- **Prohibited Packages**: Avoid installing abstraction or utility packages that duplicate native .NET Core/C# functionality (e.g., obsolete wrappers, libraries already in `System.*`).
- **Service Configuration**: Configure and register third-party services or utilities using **Extension Methods** to keep `Program.cs` clean, as stipulated in the Infrastructure Organization guidelines.
- Avoid redundant wrapper packages that duplicate modern .NET functionality.

## Gotchas

- `dotnet add package X` sin `--version` instala la última estable — pero si tu `TargetFramework` es `net8.0` y el paquete requiere `net10.0`, falla silenciosamente o baja una versión anterior. Verificá compatibilidad.
- `FluentValidation.AspNetCore` está deprecated desde v11. Usá `FluentValidation.DependencyInjectionExtensions` + integración manual o el middleware de Wolverine.
- Si dos proyectos en la misma solución referencian versiones distintas del mismo paquete, `dotnet restore` elige la mayor — pero el build puede romper por breaking changes. Usá `Directory.Packages.props` (Central Package Management) para evitarlo.
- `Swashbuckle.AspNetCore` está siendo reemplazado por `Microsoft.AspNetCore.OpenApi` + `Scalar` en .NET 10. Para proyectos nuevos, evaluar si Swashbuckle sigue siendo la opción correcta.
- Nunca instales paquetes que ya vienen incluidos en el framework. Ejemplo: `System.Text.Json` viene con .NET 6+, no necesitás instalarlo como NuGet separado.
