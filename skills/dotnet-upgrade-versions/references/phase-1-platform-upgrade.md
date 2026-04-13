# Fase 1 - Upgrade base a .NET 10

Aplica esta fase para migrar proyectos desde .NET 6, 7, 8 o 9 hacia .NET 10.

## Contenido

- Objetivo
- Checklist operativo
- Secuencia recomendada de trabajo
- Criterios de salida de la fase
- Formato de reporte sugerido

## Objetivo

Dejar la solucion compilando y ejecutando sobre .NET 10 con serializacion y testing compatibles,
sin introducir paquetes prerelease ni cambios innecesarios en contratos publicos.

## Checklist operativo

### 1. Actualizar Target Framework

- Actualizar todos los `.csproj` de `net6.0`, `net7.0`, `net8.0` o `net9.0` a `net10.0`.
- Para proyectos WPF o WinForms, usar `net10.0-windows`.
- Si existe `global.json`, actualizar el SDK fijado a una version compatible con .NET 10 o reportar que debe alinearse.
- Si existe `Directory.Build.props`, revisar si centraliza `TargetFramework` o propiedades comunes para no duplicar cambios en cada proyecto.

```xml
<!-- Antes -->
<TargetFramework>net6.0</TargetFramework>

<!-- Despues -->
<TargetFramework>net10.0</TargetFramework>

<!-- WPF / WinForms -->
<TargetFramework>net10.0-windows</TargetFramework>
```

Tambien revisa si existe `TargetFrameworks` multi-target. Si la migracion debe ser total a .NET 10,
remueve frameworks legacy solo cuando no exista un requerimiento de compatibilidad cruzada.

### 2. Actualizar Paquetes NuGet

- Llevar todos los paquetes a versiones estables compatibles con .NET 10.
- Eliminar referencias redundantes en `Application` e `Infrastructure` si ya son transitivas o base SDK.
- Priorizar `dotnet restore` limpio sin warnings criticos ni conflictos de version.
- Si existe `Directory.Packages.props`, actualizar las versiones centralizadas alli antes de tocar proyectos individuales.

Validaciones minimas:

- ejecutar `dotnet list package --outdated` donde aplique
- ejecutar `dotnet restore`
- revisar conflictos de dependencias y paquetes sin soporte
- ejecutar `dotnet build`

### 3. Migrar de Newtonsoft.Json a System.Text.Json

- Desinstalar `Newtonsoft.Json` de todas las capas donde ya no sea necesario.
- Cambiar `[JsonProperty]` por `[JsonPropertyName]`.
- Revisar converters personalizados y reescribirlos para `System.Text.Json`.
- Validar que requests y responses mantengan el mismo contrato observable.

```csharp
// Antes
[JsonProperty("nombre")]
public string Nombre { get; set; }

// Despues
[JsonPropertyName("nombre")]
public string Nombre { get; set; }
```

Puntos de atencion:

- `ReferenceLoopHandling`, `NullValueHandling`, `ContractResolver` y configuraciones avanzadas de Newtonsoft no tienen reemplazo 1:1.
- Revisa `AddNewtonsoftJson()` en APIs ASP.NET Core y reemplazalo por configuracion de `JsonOptions` si es posible.
- Si hay polimorfismo, converters avanzados o bibliotecas que dependen de Newtonsoft, reporta el riesgo antes de eliminarlo por completo.

### 4. Actualizar imagenes Docker

Actualizar cada `Dockerfile` encontrado:

```dockerfile
# Antes
FROM mcr.microsoft.com/dotnet/aspnet:8.0 AS base
FROM mcr.microsoft.com/dotnet/sdk:8.0 AS build

# Despues
FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS base
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
```

Si existen imagenes `runtime`, `runtime-deps`, `sdk`, `aspnet` o variantes Alpine/Windows, mantener
el flavor original y actualizar solo la version mayor a `10.0`.

### 5. Ejecutar tests y validar

- Actualizar runners de xUnit o NUnit a versiones compatibles con .NET 10.
- Actualizar `Microsoft.NET.Test.Sdk` y cualquier runner/adaptador necesario para descubrimiento correcto.
- Ejecutar `dotnet build` antes de correr tests si el restore o los cambios de paquetes modificaron la solucion.
- Ejecutar:

```bash
dotnet test --configuration Release --verbosity normal
```

- Si hay fallos, revisar primero:
  - APIs renombradas o removidas
  - cambios en serializacion
  - dependencias incompatibles
  - paquetes de test obsoletos

## Secuencia recomendada de trabajo

1. Inventariar proyectos y frameworks actuales.
2. Actualizar TFM globalmente.
3. Actualizar paquetes y limpiar referencias redundantes.
4. Migrar Newtonsoft -> System.Text.Json.
5. Actualizar Dockerfiles.
6. Restaurar, compilar y correr tests.
7. Reportar bloqueos y trabajo manual restante.

## Criterios de salida de la fase

Marca la fase como:

- **Completada**: `dotnet restore`, `dotnet build` y `dotnet test` pasan; no quedan referencias legacy relevantes.
- **Parcial**: la mayor parte del upgrade quedo hecha, pero persisten bloqueos puntuales documentados.
- **Bloqueada**: una dependencia o cambio estructural impide avanzar de forma segura.

## Formato de reporte sugerido

- Versiones origen detectadas
- Proyectos migrados a `net10.0`
- Paquetes actualizados o removidos
- Uso de Newtonsoft remanente
- Dockerfiles actualizados
- Resultado de `dotnet restore`
- Resultado de `dotnet build`
- Resultado de `dotnet test`
- Bloqueos y siguientes pasos
