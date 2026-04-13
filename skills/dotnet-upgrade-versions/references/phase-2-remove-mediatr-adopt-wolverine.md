# Fase 2 - Eliminar MediatR y adoptar WolverineFx

Aplica esta fase cuando la solucion ya este sobre una base estable en .NET 10 o cuando el usuario
solicite explicitamente reemplazar MediatR por WolverineFx como bus de comandos, queries o eventos.

## Contenido

- Objetivo
- Checklist operativo
- Secuencia recomendada de trabajo
- Riesgos a vigilar
- Criterios de salida de la fase
- Formato de reporte sugerido

## Objetivo

Eliminar dependencias de MediatR y mover la orquestacion a WolverineFx sin romper el flujo actual de
commands, queries, eventos ni pruebas automatizadas.

## Checklist operativo

### 1. Desinstalacion de MediatR

- Remover `MediatR`.
- Remover `MediatR.Extensions.Microsoft.DependencyInjection`.
- Buscar y eliminar registros de DI asociados a MediatR.
- Revisar referencias indirectas a `IMediator`, `ISender`, `IPublisher`, `IRequest`, `INotification`, `IRequestHandler` e interfaces relacionadas.

### 2. Instalacion de WolverineFx

- Agregar `WolverineFx` al proyecto de entry point, normalmente la API.
- Agregarlo tambien donde sea necesario para compilar handlers y contratos de mensajeria en la capa de aplicacion.
- Configurar Wolverine en el host.
- Verificar si se requiere algun paquete complementario de Wolverine segun transporte, persistencia o integraciones existentes; si no es necesario, no agregarlo.

Puntos minimos a revisar:

- `Program.cs`
- extensiones de DI en `Infrastructure/Extensions`
- discovery de assemblies con handlers

### 3. Migracion de llamadas

- Reemplazar `_mediator.Send()` por `_messageBus.InvokeAsync()` cuando se espera respuesta.
- Reemplazar `_mediator.Send()` por `_messageBus.PublishAsync()` solo cuando el comportamiento correcto sea publicacion de evento o procesamiento asincrono sin respuesta directa.
- Revisar usos de `_mediator.Publish()` y migrarlos al patron de eventos de Wolverine.
- Revisar tambien usos de `ISender.Send()` y `IPublisher.Publish()`.

```csharp
// Antes
var result = await _mediator.Send(command, cancellationToken);

// Despues
var result = await _messageBus.InvokeAsync<ResultType>(command, cancellation: cancellationToken);
```

### 4. Migracion de handlers y contratos

- Identificar si los handlers actuales son commands, queries o notifications.
- Ajustar firmas y convenciones al modelo de Wolverine.
- Verificar si algun pipeline behavior de MediatR necesita equivalente en Wolverine.
- Mantener separacion clara entre commands, queries y eventos.
- Verificar descubrimiento de handlers por assembly scan y configuracion del host.

### 5. Refactor de tests

- Reemplazar mocks de `IMediator` por `IMessageBus`.
- Reemplazar tambien mocks de `ISender` e `IPublisher` si existen.
- Ajustar asserts para validar `InvokeAsync()` o `PublishAsync()` segun corresponda.
- Confirmar que los tests siguen cubriendo el disparo correcto de commands, queries y eventos.
- Si existen integration tests, validar que el entry point este configurado con Wolverine.

## Secuencia recomendada de trabajo

1. Inventariar usos de MediatR en codigo y tests.
2. Remover paquetes y registros de DI de MediatR.
3. Instalar y configurar WolverineFx.
4. Migrar llamadas de `Send` y `Publish`.
5. Ajustar handlers y convenciones necesarias.
6. Refactorizar tests.
7. Ejecutar restore, build y test.

## Riesgos a vigilar

- Uso incorrecto de `PublishAsync()` en escenarios que requieren respuesta.
- Pipeline behaviors de MediatR sin equivalente configurado.
- Handlers no descubiertos por Wolverine por configuracion incompleta del assembly scan.
- Cambios en semantica transaccional o asincrona.
- Tests que antes validaban `IMediator` pero ya no reflejan el flujo real.

## Criterios de salida de la fase

- **Completada**: no quedan referencias activas a MediatR, Wolverine esta configurado y `dotnet build` + `dotnet test` pasan.
- **Parcial**: coexistencia temporal entre MediatR y Wolverine o quedan handlers/tests pendientes de migrar.
- **Bloqueada**: dependencias, pipeline behaviors o integraciones impiden una migracion segura.

## Formato de reporte sugerido

- Proyectos donde se removio MediatR
- Proyectos donde se instalo WolverineFx
- Llamadas migradas de `Send`/`Publish`
- Handlers ajustados
- Tests refactorizados
- Resultado de restore/build/test
- Riesgos, gaps y siguientes pasos
