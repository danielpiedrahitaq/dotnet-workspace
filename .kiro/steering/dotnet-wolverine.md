---
inclusion: fileMatch
fileMatchPattern: ["**/*Handler*.cs", "**/*Command*.cs", "**/*Query*.cs", "**/Program.cs"]
---

# WolverineFx Conventions

Applies automatically when working with handlers, commands, queries, or Program.cs.

## Message Bus Usage

Controllers inject only `IMessageBus` from Wolverine. Never inject repositories or services directly into controllers.

```csharp
using Wolverine;

[ApiController]
[Route("api/[controller]")]
public class OrdersController(IMessageBus bus) : ControllerBase
{
    [HttpPost]
    public async Task<IActionResult> Create([FromBody] CreateOrderCommand command)
    {
        var result = await bus.InvokeAsync<Guid>(command);
        return CreatedAtAction(nameof(Get), new { id = result }, result);
    }
}
```

## InvokeAsync vs SendAsync vs PublishAsync

| Method | Behavior | Throws if no subscriber? | Use when |
|--------|----------|--------------------------|----------|
| `bus.InvokeAsync<T>(message)` | Executes handler, waits, returns result | Yes | Commands/queries that need a response |
| `bus.InvokeAsync(message)` | Executes handler, waits, no return | Yes | Commands that must complete before responding |
| `bus.SendAsync(message)` | Sends to subscriber, doesn't wait for completion | Yes — throws if no subscriber | Async commands where you know there's a handler |
| `bus.PublishAsync(message)` | Sends to subscribers, doesn't wait | No — silently ignores if no subscriber | Events, notifications, optional side effects |

**Gotcha**: `SendAsync` and `PublishAsync` look similar but differ on the "no subscriber" case. Use `SendAsync` for commands (you expect a handler), `PublishAsync` for events (maybe nobody cares yet).

## Handler Convention

Wolverine discovers handlers by convention. No interface implementation needed.

```csharp
// Handler for a command that returns a value
public class CreateOrderCommandHandler
{
    public async Task<Guid> Handle(
        CreateOrderCommand command,
        IOrderRepository repository,
        IUnitOfWork unitOfWork,
        CancellationToken ct)
    {
        var order = Order.CreateNew(command.CustomerId, command.Lines);
        await repository.AddAsync(order, ct);
        await unitOfWork.SaveChangesAsync(ct);
        return order.Id;
    }
}

// Handler for a query
public class GetOrderByIdQueryHandler
{
    public async Task<OrderDto?> Handle(
        GetOrderByIdQuery query,
        ApplicationDbContext context,
        CancellationToken ct)
    {
        return await context.Orders
            .AsNoTracking()
            .Where(o => o.Id == query.OrderId)
            .Select(o => new OrderDto(o.Id, o.Total, o.Status))
            .FirstOrDefaultAsync(ct);
    }
}
```

## Handler Discovery in Program.cs

Wolverine needs to know which assembly contains handlers:

```csharp
builder.Host.UseWolverine(opts =>
{
    opts.Discovery.IncludeAssembly(Assembly.Load("MyApp.Application"));

    // Pre-generate handler code for production (avoids Roslyn at runtime)
    if (env.IsProduction())
    {
        opts.CodeGeneration.TypeLoadMode = TypeLoadMode.Static;
    }
});
```

Replace `"MyApp.Application"` with the actual assembly name where handlers live.

## Code Generation and Cold Start

Wolverine generates C# adapters dynamically using Roslyn at runtime (~100 MB memory, slow first request). For production, pre-generate this code in CI/CD:

**1. Enable JasperFx CLI commands in Program.cs:**

```csharp
// ❌ Before
app.Run();

// ✅ After — enables codegen CLI commands
await app.RunJasperFxCommands(args);
```

**2. Set `TypeLoadMode.Static` for production** (shown above in UseWolverine config).

**3. Run codegen in CI/CD pipeline:**

```bash
dotnet run -- codegen write
```

This writes the generated handlers to disk. In production, Wolverine loads them without needing Roslyn.

## Commands and Queries as Records

```csharp
// Commands — imperative verbs, represent intent to change state
public record CreateOrderCommand(Guid CustomerId, List<OrderLineDto> Lines);
public record CancelOrderCommand(Guid OrderId, string Reason);

// Queries — request data, no side effects
public record GetOrderByIdQuery(Guid OrderId);
public record ListOrdersByCustomerQuery(Guid CustomerId, int Page, int PageSize);
```

## Gotchas

- Handlers are discovered by naming convention (`Handle` method). If your handler isn't being called, check the method name and assembly discovery config.
- Wolverine DI injects parameters directly into the `Handle` method, not via constructor. Use method injection.
- `IMessageBus` is scoped. If you need it from a singleton (e.g., `IHostedService`), inject `IWolverineRuntime` and create `new MessageBus(runtime)`.
- `IMessageBus` is the only Wolverine type controllers should know about.
- FluentValidation middleware runs automatically before the handler if registered. Don't re-validate inside handlers.
- `InvokeAsync<T>` in Wolverine 3.0+ does NOT publish the response as a cascaded message — it only returns it. Use `[AlwaysPublishResponse]` if you need both.
- Remote invocations through `InvokeAsync` have a default 5-second timeout. Override with `opts.DefaultRemoteInvocationTimeout`.
