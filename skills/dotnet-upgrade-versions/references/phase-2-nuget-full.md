# Fase 2 - Actualizacion completa de NuGet

Aplica esta fase despues de que la Fase 1 haya cerrado con build y tests verdes. Actualiza
todos los paquetes outdated compatibles con .NET 10 que no eran bloqueantes y no se tocaron
en la Fase 1.

## Contenido

- Objetivo
- Criterio de entrada
- Que NO hace esta fase
- Checklist operativo
- Clasificacion de paquetes por nivel de cambio
- Secuencia recomendada de trabajo
- Criterios de salida de la fase
- Formato de reporte sugerido

## Objetivo

Llevar todos los paquetes NuGet a sus ultimas versiones estables compatibles con .NET 10,
evaluando breaking changes antes de actualizar y limpiando referencias redundantes.

## Criterio de entrada

- Fase 1 completada: `dotnet restore`, `dotnet build` y `dotnet test` pasan sobre `net10.0`.
- No iniciar esta fase si la Fase 1 quedo en estado Bloqueado sin instruccion explicita
  del usuario.

## Que NO hace esta fase

- No toca `Newtonsoft.Json`, `[JsonProperty]`, ni ningun contrato JSON — eso es Fase 3.
- No modifica logica de aplicacion, handlers ni contratos de mensajeria.
- No elimina paquetes que aun tienen uso activo en el codigo.

## Checklist operativo

### 1. Inventariar paquetes outdated

```bash
dotnet list package --outdated
```

Ejecutar por proyecto o a nivel de solucion. Anotar:
- Nombre del paquete
- Version actual
- Version disponible mas reciente estable
- Tipo de bump: patch, minor o major

### 2. Clasificar paquetes por nivel de cambio

Ver la seccion "Clasificacion de paquetes" mas abajo antes de actualizar.

### 3. Limpiar referencias redundantes

Antes de actualizar, identificar y eliminar:
- Paquetes ya incluidos transitivamente que no se referencian directamente en el codigo.
- Paquetes ya provistos por el SDK de .NET 10 (por ejemplo, algunos de `Microsoft.Extensions.*`).
- Referencias duplicadas entre proyectos que comparten `Directory.Packages.props`.

### 4. Actualizar por grupos, no todo junto

No actualizar todos los paquetes en un solo paso. Agrupar por afinidad y validar despues de
cada grupo:

```bash
dotnet restore
dotnet build
dotnet test --configuration Release --verbosity normal
```

Si un grupo introduce fallos, revertir ese grupo, aislar el paquete problematico y reportarlo
como bloqueante parcial antes de continuar con el siguiente grupo.

### 5. Verificar paquetes vulnerables

```bash
dotnet list package --vulnerable
```

Si aparecen vulnerabilidades, priorizarlas dentro de la actualizacion de este grupo.

## Clasificacion de paquetes por nivel de cambio

| Tipo de bump | Criterio de actualizacion                                              |
|--------------|------------------------------------------------------------------------|
| Patch/Minor  | Actualizar directamente — bajo riesgo de breaking changes              |
| Major        | Leer release notes o CHANGELOG antes de actualizar                     |
| Major con breaking changes en la API que usa el proyecto | Documentar los cambios requeridos en el codigo y reportarlos al usuario antes de actualizar |
| Sin soporte para .NET 10 | Reportar como bloqueante, NO actualizar — investigar alternativa |

Para paquetes con major bump, seguir este proceso:
1. Leer las release notes de la version nueva en nuget.org o el repositorio del paquete.
2. Verificar si las APIs que usa el proyecto estan en la lista de breaking changes.
3. Si no hay breaking changes en el uso actual: actualizar directamente.
4. Si hay breaking changes: documentar que codigo necesita ajustarse y reportar al usuario
   antes de proceder — no actualizar el paquete hasta confirmar.

## Secuencia recomendada de trabajo

1. Ejecutar `dotnet list package --outdated` por proyecto.
2. Clasificar paquetes: patch/minor / major sin breaking / major con breaking / sin soporte.
3. Limpiar referencias redundantes.
4. Actualizar grupo patch/minor → restore/build/test.
5. Evaluar paquetes major: leer release notes, determinar breaking changes.
6. Actualizar major sin breaking en el uso actual → restore/build/test.
7. Reportar major con breaking y sin soporte como pendientes manuales.
8. Ejecutar `dotnet list package --vulnerable` y priorizar los encontrados.
9. Reportar estado final.

## Criterios de salida de la fase

Marca la fase como:

- **Completada**: todos los paquetes actualizables estan en su ultima version estable compatible
  con .NET 10; referencias redundantes eliminadas; `dotnet restore`, `dotnet build` y
  `dotnet test` pasan.
- **Parcial**: la mayoria actualizada, con bloqueos documentados (paquetes con breaking changes
  pendientes de ajuste manual o sin soporte).
- **Bloqueada**: un paquete critico sin soporte para .NET 10 impide continuar de forma segura.
  No iniciar la Fase 3 hasta resolver o hasta instruccion explicita del usuario.

## Formato de reporte sugerido

- Paquetes actualizados (nombre, version anterior, version nueva)
- Paquetes con breaking changes documentados (pendientes de ajuste manual)
- Paquetes sin soporte para .NET 10 (bloqueantes)
- Referencias redundantes eliminadas
- Vulnerabilidades encontradas y estado
- Resultado de `dotnet restore`
- Resultado de `dotnet build`
- Resultado de `dotnet test`
- Siguientes pasos
