# Fase 4 - Eliminar MediatR y adoptar WolverineFx

Aplica esta fase cuando la Fase 1 este completada (proyecto compila sobre .NET 10 con build y
tests verdes) y el usuario solicite reemplazar MediatR por WolverineFx.

## Contenido

- Objetivo
- Criterio de entrada
- Coexistencia temporal
- **Behaviors MediatR — Inventario y Análisis** ← leer antes de tocar cualquier archivo
  - Orden de ejecucion (CRITICO: orden INVERSO al de registracion)
  - Tipos de behaviors y propósito
  - Mapeo de behaviors a Wolverine (ValidationBehavior, LoggingBehavior, TransactionBehavior)
  - TransactionBehavior: 5 riesgos específicos
- Checklist operativo
- Secuencia recomendada de trabajo
- Riesgos a vigilar
- Criterios de salida de la fase
- Formato de reporte sugerido

## Objetivo

Eliminar dependencias de MediatR y mover la orquestacion a WolverineFx sin romper el flujo
actual de commands, queries, eventos ni pruebas automatizadas.

## Criterio de entrada

- Fase 1 completada: proyecto compila sobre .NET 10 con `dotnet build` y `dotnet test` verdes.
- No iniciar esta fase si la Fase 1 quedo en estado Bloqueado sin instruccion explicita
  del usuario.
- Esta fase es independiente de las Fases 2 y 3 — puede ejecutarse despues de la Fase 1
  aunque las Fases 2 y 3 no se hayan ejecutado todavia.

## Coexistencia temporal

Si el volumen de handlers es grande o el riesgo es alto, es valido migrar por subsistema
y mantener MediatR activo para los subsistemas no migrados:

1. Instalar WolverineFx sin remover aun MediatR.
2. Migrar un subsistema completo: handlers + llamadas + tests.
3. Validar con `dotnet build` y `dotnet test`.
4. Continuar con el siguiente subsistema.
5. Remover MediatR solo cuando todos los subsistemas esten migrados.

La coexistencia es temporal y debe documentarse con un criterio de cierre claro (por ejemplo,
"remover MediatR al cerrar el sprint X" o "remover cuando todos los handlers esten en Wolverine").

## Behaviors MediatR — Inventario y Análisis

Los pipeline behaviors son la parte mas compleja de la migracion a Wolverine. Antes de tocar
cualquier archivo, analizar cada behavior registrado.

### Orden de ejecucion de behaviors (CRITICO)

Los behaviors en MediatR se ejecutan en **orden INVERSO al de su registracion**. Este contrato
es implicito y se pierde en Wolverine, donde el orden de middleware es explicito:

```
Registracion DI:   [ValidationBehavior, LoggingBehavior, TransactionBehavior]
Ejecucion real:    TransactionBehavior → LoggingBehavior → ValidationBehavior → Handler
```

Si los behaviors tienen dependencias entre si (por ejemplo, la transaccion envuelve la validacion),
el orden de registracion actual es la fuente de verdad — documentarlo antes de migrar.

### Tipos de behaviors y su propósito

| Tipo | Propósito | Patrón Wolverine | Riesgo |
|---|---|---|---|
| `ValidationBehavior` | Valida requests con FluentValidation antes del handler | Validación inline en handler | Bajo |
| `LoggingBehavior` | Registra telemetría (entrada, salida, duración, errores) | `WolverineMiddleware` | Bajo |
| `TransactionBehavior` | Gestiona transacciones DB con Unit of Work | Base class `TransactionalHandler<,>` | **Alto** |
| Custom behavior | Lógica transversal (idempotencia, caché, retry) | Analizar caso por caso | Variable |

### Mapeo de behaviors a Wolverine

**ValidationBehavior → Validación inline en handler**

Mover la llamada a FluentValidation directamente al inicio del handler. No requiere middleware:

```csharp
// Antes: IPipelineBehavior<TRequest, TResponse>
// Despues: inicio del Handle() del handler
public async Task<Result> Handle(CreateOrderCommand command, CancellationToken ct)
{
    var validation = await _validator.ValidateAsync(command, ct);
    if (!validation.IsValid)
        throw new ValidationException(validation.Errors);

    // logica del handler
}
```

**LoggingBehavior → WolverineMiddleware**

Wolverine soporta middleware con convencion `Before`/`After` o implementando `IMiddlewareExtension`:

```csharp
public class LoggingMiddleware
{
    public async Task Before(IMessageContext context)
    {
        _logger.LogInformation("Handling {MessageType}", context.Envelope.MessageType);
    }

    public async Task After(IMessageContext context)
    {
        _logger.LogInformation("Handled {MessageType}", context.Envelope.MessageType);
    }
}
```

Registrar en la configuracion de Wolverine:
```csharp
builder.Host.UseWolverine(opts =>
{
    opts.Policies.AddMiddleware<LoggingMiddleware>();
});
```

**TransactionBehavior → Base class TransactionalHandler (RECOMENDADO)**

El patron de atributos condicionales (`[Transactional]`) no existe en Wolverine. La opcion
recomendada es una clase base que encapsula la transaccion:

```csharp
public abstract class TransactionalHandler<TRequest, TResponse>
{
    protected readonly IUnitOfWork UnitOfWork;
    protected readonly ILogger Logger;

    public async Task<TResponse> Handle(TRequest request, CancellationToken ct)
    {
        await using var tx = await UnitOfWork.BeginTransactionAsync(ct);
        try
        {
            var result = await HandleTransactional(request, ct);
            await UnitOfWork.SaveChangesAsync(ct);
            await tx.CommitAsync(ct);
            return result;
        }
        catch (Exception ex)
        {
            await tx.RollbackAsync(ct);
            Logger.LogError(ex, "Transaction rolled back for {Request}", typeof(TRequest).Name);
            throw;
        }
    }

    protected abstract Task<TResponse> HandleTransactional(TRequest request, CancellationToken ct);
}
```

Handlers transaccionales heredan de esta clase en lugar de llamar `IMessageBus`.
Handlers de solo lectura no heredan de ella — la transaccion es opt-in explicito.

### TransactionBehavior — 5 riesgos específicos

1. **Atributos condicionales no idiomaticos**: el patron `[Transactional]` + reflection no existe
   en Wolverine; la decision de si un handler es transaccional debe ser estructural (clase base),
   no declarativa.

2. **Unit of Work requiere refactor arquitectonico**: si el UoW actual esta acoplado al ciclo
   de vida del behavior, el scope debe moverse al handler o a la clase base.

3. **Orden de middleware es critico**: en MediatR la transaccion envuelve logging por el orden
   inverso; en Wolverine hay que replicar ese orden explicitamente si es necesario.

4. **`SaveChanges` timing**: si el handler llama `SaveChangesAsync()` internamente Y la clase base
   tambien lo hace, puede haber doble commit o comportamiento inesperado — elegir uno de los dos.

5. **Exception handling mas explicito**: en MediatR el behavior captura todas las excepciones;
   en Wolverine el handler decide que captura; validar que el rollback se aplica en todos los
   escenarios que antes cubria el behavior.

## Checklist operativo

### 1. Inventario previo de MediatR

Antes de modificar nada, inventariar:
- Todos los `IRequestHandler<TRequest, TResponse>` y `INotificationHandler<TNotification>`.
- Todas las llamadas a `_mediator.Send()`, `_mediator.Publish()`, `ISender.Send()`,
  `IPublisher.Publish()`.
- Pipeline behaviors registrados, **su orden de registracion** y la logica de cada uno.
- Tests que mockean `IMediator`, `ISender` o `IPublisher`.
- Si MediatR se usa en mas de un assembly, identificar cada uno.

### 2. Desinstalacion de MediatR

- Remover `MediatR`.
- Remover `MediatR.Extensions.Microsoft.DependencyInjection`.
- Eliminar registros de DI asociados a MediatR.
- Eliminar referencias a `IMediator`, `ISender`, `IPublisher`, `IRequest`, `INotification`,
  `IRequestHandler` e interfaces relacionadas.

### 3. Instalacion de WolverineFx

- Agregar `WolverineFx` al proyecto de entry point (normalmente la API).
- Agregarlo tambien donde sea necesario para compilar handlers en la capa de aplicacion.
- Configurar Wolverine en el host.
- Verificar si se requiere algun paquete complementario segun transporte, persistencia o
  integraciones existentes; si no es necesario, no agregarlo.

Puntos minimos a revisar:

- `Program.cs`
- Extensiones de DI en `Infrastructure/Extensions`
- Discovery de assemblies con handlers

### 4. Migracion de llamadas

- Reemplazar `_mediator.Send()` por `_messageBus.InvokeAsync()` cuando se espera respuesta.
- Reemplazar `_mediator.Send()` por `_messageBus.PublishAsync()` solo cuando el comportamiento
  correcto sea publicacion de evento o procesamiento asincrono sin respuesta directa.
- Revisar usos de `_mediator.Publish()` y migrarlos al patron de eventos de Wolverine.
- Revisar tambien usos de `ISender.Send()` y `IPublisher.Publish()`.

```csharp
// Antes
var result = await _mediator.Send(command, cancellationToken);

// Despues
var result = await _messageBus.InvokeAsync<ResultType>(command, cancellation: cancellationToken);
```

### 5. Migracion de handlers y contratos

- Identificar si los handlers actuales son commands, queries o notifications.
- Ajustar firmas y convenciones al modelo de Wolverine.
- Para pipeline behaviors, seguir el mapeo definido en la sección
  "Behaviors MediatR — Inventario y Análisis" de este mismo archivo.
- Mantener separacion clara entre commands, queries y eventos.
- Verificar descubrimiento de handlers por assembly scan y configuracion del host.

### 6. Refactor de tests

- Reemplazar mocks de `IMediator` por `IMessageBus`.
- Reemplazar tambien mocks de `ISender` e `IPublisher` si existen.
- Ajustar asserts para validar `InvokeAsync()` o `PublishAsync()` segun corresponda.
- Confirmar que los tests siguen cubriendo el disparo correcto de commands, queries y eventos.
- Si existen integration tests, validar que el entry point este configurado con Wolverine.

## Secuencia recomendada de trabajo

1. Ejecutar inventario previo de MediatR en codigo y tests.
2. Decidir si se hace migracion completa o por coexistencia temporal.
3. Instalar y configurar WolverineFx.
4. Si es coexistencia: migrar primer subsistema → validar → continuar.
5. Si es migracion completa: remover MediatR → migrar llamadas → ajustar handlers → refactorizar tests.
6. Ejecutar restore, build y test.

## Riesgos a vigilar

- Uso incorrecto de `PublishAsync()` en escenarios que requieren respuesta — `PublishAsync`
  es fire-and-forget y el llamador pierde el resultado silenciosamente.
- Pipeline behaviors de MediatR sin equivalente configurado en Wolverine — una validacion
  registrada como behavior puede quedar silenciosamente desactivada.
- Handlers no descubiertos por Wolverine por configuracion incompleta del assembly scan.
- Cambios en semantica transaccional o asincrona.
- Tests que antes validaban `IMediator` pero ya no reflejan el flujo real.

## Criterios de salida de la fase

- **Completada**: no quedan referencias activas a MediatR; Wolverine esta configurado;
  `dotnet build` y `dotnet test` pasan.
- **Parcial**: coexistencia temporal entre MediatR y Wolverine documentada, o quedan
  handlers/tests pendientes de migrar.
- **Bloqueada**: dependencias, pipeline behaviors o integraciones impiden una migracion segura.

## Formato de reporte sugerido

- Proyectos donde se removio MediatR
- Proyectos donde se instalo WolverineFx
- Llamadas migradas de `Send`/`Publish`
- Handlers ajustados
- Tests refactorizados
- Subsistemas en coexistencia temporal (si aplica)
- Resultado de restore/build/test
- Riesgos, gaps y siguientes pasos
