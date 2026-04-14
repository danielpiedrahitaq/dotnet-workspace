# Fase 1 - Upgrade base minimo

Aplica esta fase para llevar proyectos desde .NET 6, 7, 8 o 9 hacia .NET 10 con el minimo
de cambios posibles. Esta fase no toca contratos, librerias de serializacion ni logica de
mensajeria — su unico objetivo es que el proyecto compile y los tests pasen sobre .NET 10.

## Contenido

- Objetivo
- Que NO hace esta fase
- Checklist operativo
- Secuencia recomendada de trabajo
- Criterios de salida de la fase
- Formato de reporte sugerido

## Objetivo

Dejar la solucion compilando y los tests pasando sobre .NET 10 con el menor numero de cambios
posibles: solo TFM, paquetes bloqueantes y Dockerfiles. Los paquetes outdated compatibles con
.NET 10 se actualizan en la Fase 2. La serializacion se migra en la Fase 3.

## Que NO hace esta fase

- No actualiza paquetes NuGet que ya son compatibles con .NET 10 aunque esten desactualizados —
  eso es Fase 2.
- No toca `Newtonsoft.Json`, `[JsonProperty]`, ni ningun contrato JSON — eso es Fase 3.
- No modifica handlers, contratos de mensajeria ni registros DI de MediatR — eso es Fase 4.
- No modifica profiles de AutoMapper ni proyecciones de datos — eso es Fase 5.

## Checklist operativo

### 1. Actualizar Target Framework

- Actualizar todos los `.csproj` de `net6.0`, `net7.0`, `net8.0` o `net9.0` a `net10.0`.
- Para proyectos WPF o WinForms, usar `net10.0-windows`.
- Si existe `global.json`, actualizar el SDK fijado a una version compatible con .NET 10 o
  reportar que debe alinearse.
- Si existe `Directory.Build.props`, revisar si centraliza `TargetFramework` o propiedades
  comunes para no duplicar cambios en cada proyecto.

```xml
<!-- Antes -->
<TargetFramework>net8.0</TargetFramework>

<!-- Despues -->
<TargetFramework>net10.0</TargetFramework>

<!-- WPF / WinForms -->
<TargetFramework>net10.0-windows</TargetFramework>
```

Revisa si existe `TargetFrameworks` multi-target. Si la migracion debe ser total a .NET 10,
remueve frameworks legacy solo cuando no exista un requerimiento de compatibilidad cruzada.

### 2. Actualizar solo paquetes bloqueantes para .NET 10

Actualizar exclusivamente los paquetes que **impiden que `dotnet restore` o `dotnet build`
pasen** sobre .NET 10. Un paquete es bloqueante si:

- Genera error de incompatibilidad de TFM al restaurar.
- Tiene una API removida o renombrada en .NET 10 que produce error de compilacion.
- Su version actual no tiene target para `net10.0` ni `netstandard2.x`.

No actualizar paquetes que ya son compatibles con .NET 10 aunque aparezcan en
`dotnet list package --outdated` — eso lo hace la Fase 2.

Validaciones minimas en esta seccion:

```bash
dotnet restore
dotnet build
```

Si `restore` o `build` fallan despues de actualizar el TFM, identificar cual paquete es el
bloqueante e investigar su version minima compatible con .NET 10 antes de actualizarlo.

### 3. Actualizar imagenes Docker

Actualizar cada `Dockerfile` encontrado:

```dockerfile
# Antes
FROM mcr.microsoft.com/dotnet/aspnet:8.0 AS base
FROM mcr.microsoft.com/dotnet/sdk:8.0 AS build

# Despues
FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS base
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
```

Si existen imagenes `runtime`, `runtime-deps`, `sdk`, `aspnet` o variantes Alpine/Windows,
mantener el flavor original y actualizar solo la version mayor a `10.0`.

### 4. Actualizar runners de tests y validar

- Actualizar runners de xUnit o NUnit a versiones compatibles con .NET 10.
- Actualizar `Microsoft.NET.Test.Sdk` y cualquier runner/adaptador necesario para
  descubrimiento correcto.
- Ejecutar:

```bash
dotnet test --configuration Release --verbosity normal
```

- Si hay fallos, revisar primero:
  - APIs renombradas o removidas en .NET 10
  - Dependencias de test incompatibles
  - Paquetes de test obsoletos

## Secuencia recomendada de trabajo

1. Inventariar proyectos y frameworks actuales (si no se hizo la Fase 0).
2. Actualizar TFM globalmente.
3. Ejecutar `dotnet restore` — identificar paquetes bloqueantes.
4. Actualizar solo los paquetes bloqueantes.
5. Ejecutar `dotnet build` — confirmar que compila.
6. Actualizar Dockerfiles.
7. Actualizar runners de tests.
8. Ejecutar `dotnet test`.
9. Reportar bloqueos y trabajo restante para fases siguientes.

## Criterios de salida de la fase

Marca la fase como:

- **Completada**: `dotnet restore`, `dotnet build` y `dotnet test` pasan; TFM = `net10.0` en
  todos los proyectos; Dockerfiles actualizados.
- **Parcial**: la mayor parte del upgrade quedo hecha, pero persisten bloqueos puntuales
  documentados (por ejemplo, un paquete sin version compatible con .NET 10).
- **Bloqueada**: una dependencia o cambio estructural impide avanzar de forma segura. No
  iniciar la Fase 2 hasta resolver o hasta instruccion explicita del usuario.

## Formato de reporte sugerido

- Versiones origen detectadas por proyecto
- Proyectos migrados a `net10.0`
- Paquetes bloqueantes actualizados
- Paquetes outdated compatibles pendientes (para Fase 2)
- Dockerfiles actualizados
- Resultado de `dotnet restore`
- Resultado de `dotnet build`
- Resultado de `dotnet test`
- Bloqueos y siguientes pasos
