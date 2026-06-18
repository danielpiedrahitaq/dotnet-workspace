---
name: dotnet-api-standards
description: "ASP.NET Core Web API implementation: clean controllers, global error handling, model validation, Swagger/OpenAPI, API versioning, security (CORS, auth), and middleware pipeline. Use when creating or editing controllers, filters, middleware, Program.cs HTTP pipeline, or API endpoints. Do NOT use for CQRS handler implementation (covered by dotnet-architecture) or basic C# syntax (covered by steering)."
---

# ASP.NET Core API Standards

## CRITICAL DIRECTIVE

**ONLY implement what is explicitly requested.** Do NOT add unrequested features like:

- CORS configuration (unless asked for)
- Swagger/OpenAPI setup (unless asked for)
- Authentication/Authorization (unless asked for)
- Rate limiting, caching, compression (unless asked for)
- Additional middleware (unless asked for)

When user requests ONE thing (e.g., "create an exception filter"), implement ONLY that thing.

## Core Controller Rules (ALWAYS Apply)

### Clean Controllers Pattern

```csharp
// REQUIRED structure
[ApiController]
[Route("api/[controller]")]
public class OrdersController(IMessageBus bus) : ControllerBase
{
    [HttpPost]
    public async Task<IActionResult> CreateOrder(
        [FromBody] CreateOrderCommand command)
    {
        var result = await bus.InvokeAsync<Guid>(command);
        return CreatedAtAction(nameof(GetOrder), new { id = result }, result);
    }
}
```

**MUST:**

- Inject ONLY `IMessageBus` (never repositories or domain services)
- Use `using Wolverine;` for the `IMessageBus` import
- Use `bus.InvokeAsync<TResult>(message)` for queries/commands that return a value
- Use `bus.PublishAsync(message)` for fire-and-forget commands
- Use primary constructors
- Apply `[ApiController]` attribute for automatic validation

**NEVER:**

- Put business logic in controllers
- Inject repositories directly
- Use `.Result`, `.Wait()`, or `.GetAwaiter().GetResult()`

## When to Read References

**User asks about exception handling or error responses?**
→ Read [references/exception-handling.md](references/exception-handling.md)

**User asks about CORS, authentication, or authorization?**
→ Read [references/security.md](references/security.md)

**User asks about Swagger or API documentation?**
→ Read [references/swagger.md](references/swagger.md)

**User asks about middleware pipeline or Program.cs configuration?**
→ Read [references/middleware.md](references/middleware.md)

**User asks to create a new API project, configure Program.cs, or set up the startup pipeline?**
→ Read [references/program-cs-template.md](references/program-cs-template.md)

## FluentValidation (Apply When Creating Commands/Queries)

```csharp
public class CreateOrderCommandValidator : AbstractValidator<CreateOrderCommand>
{
    public CreateOrderCommandValidator()
    {
        RuleFor(x => x.CustomerId).NotEmpty();
        RuleFor(x => x.Items).NotEmpty().Must(items => items.Count <= 50);
    }
}
```

**Register in Program.cs:**

```csharp
builder.Services.AddValidatorsFromAssemblyContaining<CreateOrderCommandValidator>();
builder.Services.AddFluentValidationAutoValidation();
```

## Gotchas

- `[ApiController]` habilita validación automática de ModelState. Si usás FluentValidation con un filtro custom (`ValidateAttribute`), la validación se ejecuta dos veces. Elegí uno u otro.
- `CreatedAtAction` necesita que el método referenciado (`nameof(GetOrder)`) exista y tenga la misma firma de ruta. Si no matchea, devuelve `null` en el header `Location`.
- No uses `[FromBody]` con `[ApiController]` en tipos complejos — ya lo infiere automáticamente. Agregarlo es redundante pero no rompe nada.
- El orden del middleware pipeline importa. `UseAuthentication` SIEMPRE antes de `UseAuthorization`. Si invertís el orden, la autorización falla silenciosamente.
- `IMessageBus` es scoped. Si intentás inyectarlo en un singleton (ej: `IHostedService`), explota en runtime con un error de resolución de scoped.
- Si el controller devuelve `Task<ActionResult<T>>` en vez de `Task<IActionResult>`, Swagger genera el schema del DTO automáticamente. Preferir `ActionResult<T>` cuando el tipo de retorno es conocido.
