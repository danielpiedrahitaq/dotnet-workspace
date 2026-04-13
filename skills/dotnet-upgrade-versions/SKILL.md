---
name: dotnet-upgrade-versions
description: |
  Migra soluciones .NET 6, 7, 8 o 9 hacia .NET 10 de forma guiada y casi autonoma.
  Usar cuando el usuario pida upgrade de version de .NET, actualizar Target Frameworks,
  paquetes NuGet, Dockerfiles, serializacion de Newtonsoft.Json a System.Text.Json,
  eliminar MediatR en favor de WolverineFx, eliminar AutoMapper en favor de proyecciones
  LINQ/manual mapping, o ejecutar una migracion por fases hacia .NET 10 con validacion
  por restore/build/test. Activar tambien ante solicitudes como "migrar a .NET 10",
  "upgrade net6/net7/net8/net9", "quitar MediatR", "pasar a WolverineFx",
  "eliminar AutoMapper", "reemplazar Newtonsoft.Json" o "actualizar Dockerfiles .NET".
---

# Skill: dotnet-upgrade-versions

Ejecuta migraciones por fases hacia .NET 10. La skill cubre tres fases: upgrade base de plataforma,
migracion de MediatR a WolverineFx y eliminacion de AutoMapper mediante proyecciones LINQ.

## Flujo obligatorio

Sigue este orden siempre:

1. Explorar la solucion antes de editar nada.
2. Clasificar la solicitud: diagnostico, fase puntual o migracion completa.
3. Identificar la fase solicitada por el usuario.
4. Leer solo la referencia necesaria antes de cambiar archivos.
5. Ejecutar los cambios de forma incremental.
6. Validar con comandos .NET y documentar hallazgos, bloqueos y cambios manuales pendientes.

## Modo de ejecucion

- Si el usuario pide una **migracion completa**, ejecutar las fases en orden `Fase 1 -> Fase 2 -> Fase 3`.
- Si el usuario pide una **fase puntual**, ejecutar solo esa fase.
- Si el usuario pide solo **analisis o diagnostico**, no editar; inventariar riesgos y preparar el plan.
- Si una fase queda **bloqueada**, detener la siguiente salvo que el usuario pida continuar explicitamente.
- Cargar referencias de una en una; no leer las tres a la vez salvo que la solicitud exija planificar la migracion completa.

## Exploracion minima

Antes de migrar, busca como minimo:

- `global.json`
- `Directory.Build.props` y `Directory.Packages.props`
- Todos los `*.csproj`
- `*.sln`
- `Dockerfile*`
- usos de `Newtonsoft.Json`, `JsonProperty`, `JsonConverter`
- usos de `MediatR`, `IMediator`, `ISender`, `IPublisher`, `IRequest`, `INotification`, `AddMediatR`
- usos de `AutoMapper`, `IMapper`, `Profile`, `CreateMap`, `ProjectTo`
- proyectos de prueba y paquetes de runners (`xunit`, `NUnit`, `Microsoft.NET.Test.Sdk`)
- referencias a `net6.0`, `net7.0`, `net8.0`, `net9.0`

## Mapa de fases

- **Fase 1**: upgrade de TFM, paquetes, serializacion base, Dockerfiles y validacion de tests.
- **Fase 2**: eliminacion de MediatR y adopcion de WolverineFx.
- **Fase 3**: eliminacion de AutoMapper y migracion a proyecciones LINQ/manual mapping.

Si el usuario no especifica fase, comienza por la **Fase 1**.

## Validacion minima obligatoria

Ejecuta validaciones al cierre de cada fase cuando sea tecnicamente viable:

1. `dotnet restore`
2. `dotnet build`
3. `dotnet test --configuration Release --verbosity normal`

Si la solucion no tiene tests o no todos los proyectos son ejecutables, deja evidencia explicita de que validaste y que no pudo validarse.

## Fase 1

Antes de ejecutar la Fase 1, lee `references/phase-1-platform-upgrade.md`.

En esta fase debes:

1. Actualizar `TargetFramework` a `net10.0` o `net10.0-windows` segun corresponda.
2. Actualizar paquetes NuGet a versiones estables compatibles con .NET 10.
3. Eliminar referencias redundantes en `Application` e `Infrastructure` si ya vienen por SDK o de forma transitiva.
4. Migrar de `Newtonsoft.Json` a `System.Text.Json` cuando aplique.
5. Actualizar imagenes base en `Dockerfile` a `10.0`.
6. Actualizar infraestructura de testing a versiones compatibles con .NET 10.
7. Ejecutar `dotnet restore`, `dotnet build` y `dotnet test --configuration Release --verbosity normal`.

## Fase 2

Antes de ejecutar la Fase 2, lee `references/phase-2-remove-mediatr-adopt-wolverine.md`.

En esta fase debes:

1. Remover `MediatR` y `MediatR.Extensions.Microsoft.DependencyInjection`.
2. Instalar `WolverineFx` en el proyecto de entrada y donde aplique en la capa de aplicacion.
3. Reemplazar `_mediator.Send()` por `_messageBus.InvokeAsync()` o `_messageBus.PublishAsync()` segun el caso.
4. Ajustar inyecciones, configuracion de DI y uso de handlers al modelo de Wolverine.
5. Refactorizar tests que mockean `IMediator` para usar `IMessageBus`.
6. Validar que el flujo de comandos, queries y eventos siga funcionando correctamente.

## Fase 3

Antes de ejecutar la Fase 3, lee `references/phase-3-remove-automapper-use-linq-projections.md`.

En esta fase debes:

1. Eliminar `AutoMapper` y sus dependencias de configuracion e inyeccion.
2. Reemplazar mappings automaticos por metodos de extension y mapping manual explicito.
3. Crear metodos `.AsDto()` basados en `.Select(x => new MyDto { ... })` cuando la proyeccion venga de `IQueryable`.
4. Centralizar mappings en una clase `MappingExtensions` o estructura equivalente por modulo.
5. Asegurar que EF Core traduzca las proyecciones a SQL cuando aplique.
6. Ejecutar la suite de pruebas y exigir `Pass Rate` del 100% antes de considerar la migracion lista para deploy.

## Reglas de seguridad

- Nunca uses paquetes prerelease salvo instruccion explicita del usuario.
- No cambies contratos JSON publicos sin validar compatibilidad.
- No elimines `Newtonsoft.Json` si existe una dependencia externa que aun lo requiera y no tenga reemplazo inmediato.
- No elimines `MediatR` hasta que `Send`, `Publish`, handlers, registros DI y tests tengan reemplazo funcional.
- No reemplaces `Send()` por `PublishAsync()` sin validar si el comportamiento esperado es request/response o fire-and-forget.
- No asumas equivalencia 1:1 entre pipelines de MediatR y Wolverine sin revisar handlers, middlewares y comportamiento transaccional.
- No reemplaces `AutoMapper` por materializacion en memoria si la consulta puede proyectarse en SQL con `IQueryable`.
- No introduzcas logica de negocio dentro de `MappingExtensions`; solo transformacion de datos.
- Si un paquete no tiene version compatible con .NET 10, deja evidencia clara del bloqueo.
- Si `dotnet restore`, `dotnet build` o `dotnet test` fallan, corrige primero problemas triviales y reporta el resto con contexto.

## Resultado esperado

Al terminar cada ejecucion, entrega:

- lista de archivos modificados
- fase o fases ejecutadas
- validaciones ejecutadas y su resultado
- incompatibilidades encontradas
- acciones manuales pendientes
- estado de la fase: completada, parcial o bloqueada

# 
