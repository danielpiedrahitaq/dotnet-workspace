# Arquitectura del Proyecto

## Tabla de Contenidos

1. [Clean Architecture - 4 Capas](#clean-architecture---4-capas)
2. [Ports and Adapters](#ports-and-adapters)
3. [Flujo de Dependencias](#flujo-de-dependencias)

---

## Clean Architecture - 4 Capas

```
+--------------------------------------------------+
|                      API                          |
|  Controllers, Middleware, Program.cs              |
+--------------------------------------------------+
                        |
                        v
+--------------------------------------------------+
|                  APPLICATION                      |
|  Commands, Queries, Handlers, DTOs, Ports         |
+--------------------------------------------------+
                        |
                        v
+--------------------------------------------------+
|                 INFRASTRUCTURE                    |
|  Adapters, DbContext, Extensions, Repositories    |
+--------------------------------------------------+
                        |
                        v
+--------------------------------------------------+
|                    DOMAIN                         |
|  Entities, Value Objects, Enums, Exceptions       |
+--------------------------------------------------+
```

### Responsabilidades por Capa

| Capa | Responsabilidad | Ejemplos |
|------|-----------------|----------|
| **API** | Exponer endpoints HTTP, autenticacion, middleware | `MenuController`, `Program.cs` |
| **Application** | Logica de aplicacion, orquestacion, DTOs | `MenuQuery`, `MenuQueryHandler`, `MenuDto` |
| **Infrastructure** | Implementaciones concretas, acceso a datos, APIs externas | `MenuRepository`, `HttpClientAdapter` |
| **Domain** | Entidades de negocio, reglas de dominio | `SolicitudFacturacion`, `EstadoSolicitudEnum` |

---

### Separacion Command/Query

**Queries (Lectura):**
```
Controller
    |
    v
IMessageBus.InvokeAsync<T>(query)
    |
    v
QueryHandler
    |
    v
Repository (lectura)
```

**Commands (Escritura):**
```
Controller
    |
    v
IMessageBus.InvokeAsync<T>(command)  -- o PublishAsync para fire-and-forget
    |
    v
CommandHandler
    |
    v
Repository + UnitOfWork
```

### Estructura de Query

```csharp
// Query - Define la solicitud (plain record, sin IRequest)
public record MenuQuery(IEnumerable<string> Permisos);

// Handler - Procesa la solicitud (plain class, sin IRequestHandler)
public class MenuQueryHandler(IMenuRepository menuRepository)
{
    public async Task<List<MenuDto>> Handle(MenuQuery request, CancellationToken cancellationToken)
        => await menuRepository.ObtenerMenuAsync(request.Permisos);
}
```

---

## Ports and Adapters

### Concepto

- **Ports (Interfaces)**: Definidos en Application layer - contratos abstractos
- **Adapters (Implementaciones)**: Definidos en Infrastructure layer - implementaciones concretas

### Ejemplo Menu Principal

```
Application Layer:
+------------------------+
| IMenuRepository        |  <-- Port (Interfaz)
| + ObtenerMenuAsync()   |
+------------------------+

Infrastructure Layer:
+------------------------+
| MenuRepository         |  <-- Adapter (Implementacion)
| - IHttpClientAdapter   |
| - IConfiguration       |
| + ObtenerMenuAsync()   |
+------------------------+
```

### Beneficios

1. **Testabilidad**: Facilita mocking en pruebas unitarias
2. **Desacoplamiento**: Application no depende de Infrastructure
3. **Intercambiabilidad**: Cambiar implementacion sin afectar consumidores

---


## Flujo de Dependencias

### Inyeccion de Dependencias

```csharp
// Infrastructure/Extensions/ExtensionMenuPrincipal.cs
public static class ExtensionMenuPrincipal
{
    public static IServiceCollection InyectarMenuPrincipal(this IServiceCollection services)
    {
        // Adapters de Menu
        services.AddTransient(typeof(IMenuRepository), typeof(MenuRepository));
        services.AddTransient(typeof(IHttpClientAdapter), typeof(HttpClientAdapter));

        return services;
    }
}
```

### Registro en Program.cs

```csharp
// Registrar Wolverine
builder.Host.UseWolverine(opts =>
{
    opts.Discovery.IncludeAssembly(Assembly.Load("{Namespace}.Application"));
});

// Registrar repositorios y HttpClient
builder.Services.InyectarMenuPrincipal(builder.Configuration);
builder.Services.AddHttpClient();
```

### Cadena de Dependencias

```
MenuController
    |
    +-- IMessageBus (Wolverine)
            |
            +-- MenuQueryHandler
                    |
                    +-- IMenuRepository
                            |
                            +-- MenuRepository
                                    |
                                    +-- IHttpClientAdapter
                                    |       |
                                    |       +-- HttpClientAdapter
                                    |               |
                                    |               +-- IHttpClientFactory
                                    |
                                    +-- IOptions<ApiGestorSeguridadOptions>
```
