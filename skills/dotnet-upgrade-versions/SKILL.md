---
name: dotnet-upgrade-versions
description: |
  Skill para migrar soluciones .NET 6/7/8/9 hacia .NET 10 de forma incremental y validada.
  Cubre tres fases independientes: (1) upgrade de plataforma — TargetFramework, paquetes NuGet,
  Newtonsoft.Json → System.Text.Json, Dockerfiles; (2) reemplazo de MediatR por WolverineFx;
  (3) reemplazo de AutoMapper por proyecciones LINQ.

  Usa esta skill SIEMPRE ante cualquier solicitud de upgrade de version .NET, migracion de
  paquetes, o reemplazo de MediatR o AutoMapper — aunque el usuario no mencione ".NET 10"
  explicitamente, pida solo una fase, o quiera unicamente un diagnostico de compatibilidad
  sin modificar ningun archivo.
---

# Skill: dotnet-upgrade-versions

Ejecuta migraciones por fases hacia .NET 10. Cubre tres fases independientes: upgrade base de
plataforma, migracion de MediatR a WolverineFx y eliminacion de AutoMapper mediante
proyecciones LINQ. Cada fase puede ejecutarse sola o como parte de una migracion completa.

## Flujo obligatorio

Sigue este orden siempre:

1. **Explorar** la solucion antes de editar nada — cambiar sin entender la estructura genera
   conflictos entre proyectos y referencias circulares que son dificiles de revertir.
2. **Clasificar** la solicitud: diagnostico, fase puntual o migracion completa.
3. **Identificar** la fase solicitada por el usuario.
4. **Leer la referencia** correspondiente antes de editar — el checklist de cada fase tiene
   detalles criticos que no estan resumidos aqui; leerla despues de editar es leerla tarde.
5. **Ejecutar incrementalmente** — cambiar todos los proyectos en un solo paso hace dificil
   aislar el origen de un fallo de build; aplica los cambios por proyecto o subsistema.
6. **Validar y documentar** — ejecutar restore/build/test y dejar evidencia de hallazgos,
   bloqueos y cambios manuales pendientes.

## Modo de ejecucion

- **Migracion completa**: ejecutar las fases en orden `Fase 1 → Fase 2 → Fase 3`.
- **Fase puntual**: ejecutar solo la fase solicitada.
- **Diagnostico o analisis**: no editar; inventariar riesgos y preparar el plan.
- **Fase bloqueada**: detener la siguiente salvo que el usuario pida continuar explicitamente.
- Cargar referencias de una en una; no leer las tres a la vez salvo que la solicitud exija
  planificar la migracion completa desde el inicio.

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

- **Fase 1** → lee `references/phase-1-platform-upgrade.md`: upgrade de TFM, paquetes,
  serializacion base, Dockerfiles y validacion de tests.
- **Fase 2** → lee `references/phase-2-remove-mediatr-adopt-wolverine.md`: eliminacion de
  MediatR y adopcion de WolverineFx.
- **Fase 3** → lee `references/phase-3-remove-automapper-use-linq-projections.md`: eliminacion
  de AutoMapper y migracion a proyecciones LINQ/manual mapping.

Si el usuario no especifica fase, comienza por la **Fase 1**.

## Validacion minima obligatoria

Ejecuta validaciones al cierre de cada fase cuando sea tecnicamente viable:

1. `dotnet restore`
2. `dotnet build`
3. `dotnet test --configuration Release --verbosity normal`

Si la solucion no tiene tests o no todos los proyectos son ejecutables, deja evidencia explicita
de que validaste y que no pudo ejecutarse.

## Reglas de seguridad

- Nunca uses paquetes prerelease salvo instruccion explicita del usuario — un paquete prerelease
  puede cambiar de API entre RC y GA y dejar el proyecto roto sin advertencia.
- No cambies contratos JSON publicos sin validar compatibilidad — un campo renombrado en
  `System.Text.Json` puede romper clientes o webhooks que deserializan con el nombre anterior.
- No elimines `Newtonsoft.Json` si existe una dependencia externa que aun lo requiera — algunas
  bibliotecas de terceros tienen dependencia directa de Newtonsoft y fallan en runtime si se
  remueve del grafo de paquetes.
- No elimines `MediatR` hasta que `Send`, `Publish`, handlers, registros DI y tests tengan
  reemplazo funcional — eliminar primero y migrar despues resulta en un build que no compila
  durante la transicion, lo que impide validar incrementalmente.
- No reemplaces `Send()` por `PublishAsync()` sin validar el comportamiento esperado — `Send`
  espera una respuesta del handler; `PublishAsync` es fire-and-forget y devuelve void, por lo que
  el llamador pierde el resultado silenciosamente si se confunde el metodo.
- No asumas equivalencia 1:1 entre pipelines de MediatR y Wolverine sin revisar handlers y
  middlewares — Wolverine no tiene pipeline behaviors con la misma convencion; una validacion
  registrada como behavior de MediatR no se ejecutara en Wolverine a menos que se configure
  explicitamente, lo que deja reglas de negocio silenciosamente desactivadas.
- No reemplaces `AutoMapper` por materializacion en memoria si la consulta puede proyectarse en
  SQL con `IQueryable` — traer toda la entidad a memoria para luego mapearla puede aumentar el
  ancho de banda de la base de datos por un factor de 10x o mas en tablas grandes.
- No introduzcas logica de negocio dentro de `MappingExtensions`; solo transformacion de datos —
  la logica de negocio en mappings es invisible para el dominio y dificil de testear
  unitariamente.
- Si un paquete no tiene version compatible con .NET 10, deja evidencia clara del bloqueo.
- Si `dotnet restore`, `dotnet build` o `dotnet test` fallan, corrige primero problemas triviales
  y reporta el resto con contexto suficiente para que el usuario pueda resolver manualmente.

## Resultado esperado

Al terminar cada ejecucion, entrega:

- lista de archivos modificados
- fase o fases ejecutadas
- validaciones ejecutadas y su resultado
- incompatibilidades encontradas
- acciones manuales pendientes
- estado de la fase: completada, parcial o bloqueada
