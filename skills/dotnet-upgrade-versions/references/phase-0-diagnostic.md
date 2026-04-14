# Fase 0 - Diagnostico

Fase read-only. No modifica ningun archivo. Su unico objetivo es generar un reporte de
compatibilidad completo antes de iniciar cualquier migracion.

## Contenido

- Objetivo
- Checklist de exploracion
- Formato de reporte de diagnostico
- Criterio de salida

## Objetivo

Producir un inventario categorizado del estado actual de la solucion, identificar riesgos por
nivel, detectar bloqueantes potenciales y estimar el alcance de cada fase antes de tocar ningun
archivo.

## Checklist de exploracion

### Plataforma

- Listar todos los `*.csproj` y el `TargetFramework` (o `TargetFrameworks`) de cada uno.
- Verificar `global.json`: SDK fijado y rollForward policy.
- Verificar `Directory.Build.props` y `Directory.Packages.props`: si centralizan TFM o versiones.
- Listar todos los `Dockerfile*` y las imagenes base actuales (`aspnet`, `sdk`, `runtime`, etc.).

### NuGet

- Ejecutar `dotnet list package --outdated` por proyecto para obtener paquetes desactualizados.
- Ejecutar `dotnet list package --vulnerable` por proyecto para detectar vulnerabilidades.
- Identificar paquetes sin soporte declarado para .NET 10 o cuya ultima version no sea
  compatible (buscar en release notes o nuget.org).
- Identificar referencias redundantes (transitivas o ya incluidas en el SDK).

### Serializacion (Newtonsoft.Json)

- Contar proyectos con referencia directa a `Newtonsoft.Json`.
- Estimar cantidad de usos de `[JsonProperty]`, `[JsonConverter]`, `ReferenceLoopHandling`,
  `ContractResolver`, `NullValueHandling`.
- Detectar si hay `AddNewtonsoftJson()` en `Program.cs` o extensiones de DI.
- Verificar si alguna dependencia externa (paquete NuGet de tercero) tiene `Newtonsoft.Json`
  como dependencia directa en su `.csproj` publicado — si la hay, remover Newtonsoft del
  proyecto propio puede romper la resolucion de paquetes en runtime.
- Identificar converters personalizados complejos o uso de polimorfismo con Newtonsoft.

### Mensajeria (MediatR)

- Contar handlers (`IRequestHandler`, `INotificationHandler`).
- Contar llamadas a `_mediator.Send()`, `_mediator.Publish()`.
- Identificar pipeline behaviors registrados y su logica (validacion, logging, transacciones).
- Contar tests que mockean `IMediator` o `ISender`.
- Detectar si MediatR se usa en mas de un assembly o proyecto.

### Mapeo (AutoMapper)

- Contar `Profile` y `CreateMap` en uso.
- Detectar uso de `ProjectTo` (proyeccion en IQueryable — riesgo de traduccion a SQL).
- Detectar mappings inversos (`ReverseMap`), resolvers personalizados y converters.
- Identificar si hay mappings que materializan entidades en memoria antes de mapear.
- Contar tests que dependen de `IMapper`.

### Tests

- Verificar si existe una suite de tests (proyectos con referencia a xUnit, NUnit, MSTest).
- Ejecutar `dotnet test` para saber si la suite pasa actualmente — una suite que ya falla antes
  de migrar es un riesgo no relacionado con la migracion que debe documentarse.
- Registrar cobertura aproximada si esta disponible.

## Formato de reporte de diagnostico

Organiza el reporte en una tabla por categoria:

| Categoria        | Indicador                        | Estado actual         | Nivel de riesgo | Accion sugerida                    |
|------------------|----------------------------------|-----------------------|-----------------|-------------------------------------|
| Plataforma       | TFM mas bajo detectado           | net6.0 (3 proyectos)  | Bajo            | Actualizar a net10.0 — Fase 1       |
| Plataforma       | global.json                      | SDK 8.0.x fijado      | Bajo            | Alinear a .NET 10 SDK — Fase 1      |
| Docker           | Imagenes base                    | aspnet:8.0, sdk:8.0   | Bajo            | Actualizar a 10.0 — Fase 1          |
| NuGet            | Paquetes outdated                | 12 paquetes           | Medio           | Actualizar en Fase 2                |
| NuGet            | Paquetes sin soporte .NET 10     | 1 paquete             | Bloqueante      | Investigar alternativa antes de Fase 1 |
| Serializacion    | Newtonsoft en proyectos          | 4 proyectos           | Alto            | Migrar en Fase 3                    |
| Serializacion    | Dependencia externa a Newtonsoft | No detectada          | Ninguno         | —                                   |
| Mensajeria       | Handlers MediatR                 | 18 handlers           | Alto            | Migrar en Fase 4                    |
| Mensajeria       | Pipeline behaviors               | 2 behaviors           | Alto            | Revisar equivalente en Wolverine    |
| Mapeo            | Profiles AutoMapper              | 6 profiles            | Alto            | Migrar en Fase 5                    |
| Mapeo            | Uso de ProjectTo                 | Si (3 queries)        | Alto            | Validar traduccion SQL al migrar    |
| Tests            | Suite existente                  | Si, 87 tests          | Ninguno         | —                                   |
| Tests            | Estado actual de tests           | Pasan                 | Ninguno         | —                                   |

Despues de la tabla, incluye una seccion de **Bloqueantes identificados** con detalle de
cualquier paquete o patron que pueda impedir una fase especifica.

Finaliza con una **Secuencia sugerida de fases** segun lo encontrado, indicando cuales fases
aplican y en que orden deben ejecutarse.

## Criterio de salida

La Fase 0 siempre termina en estado **Completada** — es read-only y nunca puede quedar Bloqueada.
El unico caso en que puede quedar Parcial es si no fue posible ejecutar `dotnet list package`
o `dotnet test` por problemas de entorno, lo cual debe documentarse.
