---
name: dotnet-upgrade-versions
description: |
  Skill para planificar y ejecutar migraciones de soluciones .NET hacia .NET 10 de forma
  incremental, sin breaking changes, en 6 fases independientes: diagnóstico de compatibilidad,
  upgrade de framework (TFM), actualización de NuGet, migración JSON (Newtonsoft → System.Text.Json),
  reemplazo de mensajería (MediatR → WolverineFx), eliminación de AutoMapper con proyecciones LINQ.
  Cada fase valida build + tests antes de continuar; nunca avanza si hay errores no resueltos.

  Usa SIEMPRE ante: upgrade a .NET 10 (incluso si dicen net9, net8, etc.), solicitudes de
  "modernizar framework", "qué paquetes están viejos", "análisis de compatibilidad", reemplazo
  de MediatR/AutoMapper/Newtonsoft, o si el usuario dice "no sabemos por dónde empezar con la
  migración". Incluso si solo piden diagnóstico, una fase específica, sin mencionar .NET 10 explícitamente,
  o si dicen "solo quiero saber los riesgos".
---

# Skill: dotnet-upgrade-versions

Ejecuta migraciones por fases hacia .NET 10. Cubre seis fases independientes: diagnostico,
upgrade base de plataforma, actualizacion de NuGet, migracion de serializacion, migracion de
mensajeria y eliminacion de AutoMapper. Cada fase puede ejecutarse sola o como parte de una
migracion completa, siempre con validacion al cierre antes de iniciar la siguiente.

## Principios de esta skill

1. **Primero compilar, luego mejorar**: build y tests deben pasar al cierre de cada fase antes
   de iniciar la siguiente. No continuar si la fase anterior quedo bloqueada salvo instruccion
   explicita del usuario.

2. **Separar por nivel de riesgo**:
   - Bajo riesgo (Fases 0 y 1): cambios de metadatos, TFM, Docker. Nunca tocan contratos ni logica.
   - Riesgo medio (Fase 2): actualizacion de paquetes, puede haber breaking changes de API.
   - Alto riesgo (Fases 3, 4, 5): migracion de librerias con contratos publicos, semantica de
     mensajeria o proyecciones de datos.

3. **No combinar fases de distinto nivel de riesgo en el mismo paso**: cerrar y validar la Fase N
   antes de abrir la Fase N+1, especialmente al cruzar de riesgo medio a alto.

4. **Diagnostico siempre antes de editar**: ejecutar la Fase 0 al inicio de cualquier ejecucion
   que vaya a modificar archivos. Si el usuario pide solo diagnostico, la Fase 0 es read-only y
   termina ahi.

5. **Reportar y detenerse entre fases**: al cerrar cada fase entregar el reporte y esperar que el
   usuario confirme antes de iniciar la siguiente cuando se cruza de nivel de riesgo.

## Flujo obligatorio

Sigue este orden siempre:

1. **Leer la referencia de la fase antes de editar** — el checklist de cada fase tiene detalles
   criticos que no estan resumidos aqui; leerla despues de editar es leerla tarde.
2. **Ejecutar Fase 0 (diagnostico)** al inicio de cualquier ejecucion que vaya a editar archivos.
3. **Clasificar la solicitud**:
   - Solo diagnostico → Fase 0 y terminar.
   - Upgrade base → Fases 0 → 1.
   - Upgrade completo de plataforma → Fases 0 → 1 → 2.
   - Migracion completa → Fases 0 → 1 → 2 → 3 → 4 → 5 con checkpoint al cierre de cada una.
   - Fase puntual solicitada → ejecutar solo esa fase (con Fase 0 previa si se va a editar).
   - Fase bloqueada → no iniciar la siguiente salvo instruccion explicita del usuario.
4. **Ejecutar incrementalmente** — cambiar por proyecto o subsistema, nunca todos a la vez.
5. **Validar al cierre de cada fase**: restore → build → test. Si falla, corregir problemas
   triviales y reportar el resto con contexto; no continuar a la siguiente fase si hay fallos
   no resueltos.
6. **Reportar al cierre de cada fase** — entregar el reporte antes de iniciar la siguiente,
   especialmente al cruzar de riesgo bajo/medio a riesgo alto.

## Modo de ejecucion

- **Solo diagnostico**: ejecutar Fase 0, no editar ningun archivo.
- **Upgrade base**: ejecutar Fases 0 → 1.
- **Upgrade completo de plataforma**: ejecutar Fases 0 → 1 → 2.
- **Migracion completa**: ejecutar Fases 0 → 1 → 2 → 3 → 4 → 5 con validacion en cada cierre.
- **Fase puntual**: ejecutar solo la fase solicitada.
- **Fase bloqueada**: no iniciar la siguiente salvo instruccion explicita del usuario.
- Cargar referencias de una en una; no leer todas a la vez salvo que la solicitud exija
  planificar la migracion completa desde el inicio.

## Mapa de fases

| Fase | Nombre                    | Riesgo | Referencia                                        |
|------|---------------------------|--------|---------------------------------------------------|
| 0    | Diagnostico               | Ninguno| references/phase-0-diagnostic.md                  |
| 1    | Upgrade base minimo       | Bajo   | references/phase-1-base-upgrade.md                |
| 2    | NuGet completo            | Medio  | references/phase-2-nuget-full.md                  |
| 3    | Serializacion (STJ)       | Alto   | references/phase-3-serialization.md               |
| 4    | MediatR → WolverineFx     | Alto   | references/phase-4-mediatr-to-wolverine.md        |
| 5    | AutoMapper → LINQ         | Alto   | references/phase-5-automapper-to-linq.md          |

Si el usuario no especifica fase, comenzar por la **Fase 0**.

## Herramientas Disponibles

### script: scan_solution.py
Automatiza la Fase 0 (Diagnóstico). Ejecuta:
```bash
python scripts/scan_solution.py <ruta-solucion> --output diagnostic_report.md
```
Genera reporte con: proyectos, TargetFrameworks, Dockerfiles, paquetes outdated, riesgos por categoría y plan sugerido de fases.

### reference: troubleshooting.md
Soluciones a problemas comunes en cada fase. Consulta esta guía si encuentras:
- Paquete sin versión .NET 10 compatible
- Conflictos de dependencias transitivas
- Converter JSON personalizado que no tiene equivalente
- Pipeline behavior de MediatR sin equivalente en Wolverine
- AutoMapper mapping que no se puede proyectar en SQL

## Exploracion minima

Carga solo los indicadores de la fase que vas a ejecutar — no busques todo siempre.

### Siempre (Fase 0 y 1)
- `global.json`, `Directory.Build.props`, `Directory.Packages.props`
- Todos los `*.csproj` y `*.sln`
- `Dockerfile*`
- Referencias a `net6.0`, `net7.0`, `net8.0`, `net9.0`
- Runners de tests: `xunit`, `NUnit`, `Microsoft.NET.Test.Sdk`

**Consejo**: Para Fase 0 automatizada, usa `python scripts/scan_solution.py <ruta>` en lugar de exploración manual.

### Para Fase 2 (NuGet completo)
- Ejecutar `dotnet list package --outdated` por proyecto
- Ejecutar `dotnet list package --vulnerable` por proyecto
- Detectar paquetes sin soporte declarado para .NET 10

### Para Fase 3 (serializacion)
- Usos de `Newtonsoft.Json`, `[JsonProperty]`, `[JsonConverter]`
- `AddNewtonsoftJson()` en ASP.NET Core
- Dependencias externas que requieran Newtonsoft como dependencia transitiva
- `ReferenceLoopHandling`, `ContractResolver`, polimorfismo con Newtonsoft

### Para Fase 4 (MediatR)
- Usos de `IMediator`, `ISender`, `IPublisher`, `IRequest`, `INotification`
- `IRequestHandler`, `INotificationHandler`, `AddMediatR`
- Pipeline behaviors registrados y su logica

### Para Fase 5 (AutoMapper)
- Usos de `IMapper`, `Profile`, `CreateMap`, `MapperConfiguration`
- `ProjectTo`, `AddAutoMapper`
- Mappings inversos y resolvers personalizados

## Validacion minima obligatoria

Ejecuta estas validaciones al cierre de cada fase cuando sea tecnicamente viable:

1. `dotnet restore`
2. `dotnet build`
3. `dotnet test --configuration Release --verbosity normal`

Si la solucion no tiene tests o no todos los proyectos son ejecutables, deja evidencia explicita
de que validaste y que no pudo ejecutarse.

## Reglas de seguridad

### Cuándo NO avanzar a la siguiente fase

- No iniciar la Fase N+1 si la Fase N termino en estado Bloqueado sin instruccion explicita
  del usuario — continuar con un build roto propaga errores que son mas dificiles de aislar.
- No combinar cambios de Fase 1 (TFM) con cambios de Fase 3 (contratos JSON) en el mismo paso
  — si algo rompe no habra forma de saber si fue el TFM o la serializacion.
- No ejecutar Fases 4 o 5 si la Fase 1 no completo con build + tests verdes — las migraciones
  de mensajeria y mapeo asumen que el proyecto ya compila sobre .NET 10.

### Reglas de seguridad por contenido

- Nunca uses paquetes prerelease salvo instruccion explicita del usuario.
- No cambies contratos JSON publicos sin validar compatibilidad.
- No elimines `Newtonsoft.Json` si existe una dependencia externa que aun lo requiera.
- No elimines `MediatR` hasta que `Send`, `Publish`, handlers, registros DI y tests tengan
  reemplazo funcional.
- No reemplaces `Send()` por `PublishAsync()` sin validar el comportamiento esperado — `Send`
  espera una respuesta del handler; `PublishAsync` es fire-and-forget.
- No asumas equivalencia 1:1 entre pipelines de MediatR y Wolverine sin revisar handlers y
  middlewares.
- No reemplaces `AutoMapper` por materializacion en memoria si la consulta puede proyectarse en
  SQL con `IQueryable`.
- No introduzcas logica de negocio dentro de `MappingExtensions`.
- Si un paquete no tiene version compatible con .NET 10, deja evidencia clara del bloqueo.
- Si `dotnet restore`, `dotnet build` o `dotnet test` fallan, corrige primero problemas triviales
  y reporta el resto con contexto suficiente para que el usuario pueda resolver manualmente.

## Resultado esperado

Al terminar cada fase, entrega:

- lista de archivos modificados
- fase ejecutada
- validaciones ejecutadas y su resultado
- incompatibilidades encontradas
- acciones manuales pendientes
- estado de la fase: completada, parcial o bloqueada
