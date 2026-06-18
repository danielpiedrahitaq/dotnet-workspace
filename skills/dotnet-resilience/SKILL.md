---
name: dotnet-resilience
description: Resilience patterns for .NET 10 with Polly v8 and Microsoft.Extensions.Http.Resilience. Use when adding retry, circuit breaker, timeout, rate limiter, hedging, or fallback to HttpClient calls or non-HTTP operations like database access and external service integrations.
---

# Resilience for .NET 10 (Polly v8 + Microsoft.Extensions.Http.Resilience)

## When to use

Activate this skill when the user mentions:
- Retry logic, circuit breaker, timeout policies, rate limiting, hedging, fallback
- Polly, ResiliencePipeline, ResiliencePipelineBuilder, AddStandardResilienceHandler
- "la API externa se cae y tumba todo", "reintentar llamadas HTTP", "circuit breaker"
- "el servicio no responde y se queda colgado", "timeout en llamadas externas"
- "proteger las integraciones", "resilience en HttpClient", "AddResilienceHandler"
- Transient fault handling, exponential backoff, jitter

## When NOT to use

- Health checks or liveness probes → ASP.NET Core health checks middleware
- Load balancing or service discovery → use Aspire service defaults or YARP
- Chaos engineering / fault injection → future `dotnet-chaos-engineering` skill
- Rate limiting of incoming requests (API throttling) → use `Microsoft.AspNetCore.RateLimiting`

## Decision tree: which package?

```
¿Qué estás protegiendo?
│
├─ HttpClient calls (APIs externas, Gestor de Seguridad, etc.)
│  └─ Microsoft.Extensions.Http.Resilience
│     ├─ AddStandardResilienceHandler() → sensible defaults, 1 línea
│     └─ AddResilienceHandler("name") → pipeline custom
│
└─ Non-HTTP (DB, message queues, file I/O, servicios internos)
   └─ Polly.Extensions + Microsoft.Extensions.Resilience
      └─ services.AddResiliencePipeline("name", builder => { ... })
```

## Packages

| Package | Version | Purpose |
|---------|---------|---------|
| `Microsoft.Extensions.Http.Resilience` | 9.x+ | HttpClient resilience (wraps Polly) |
| `Microsoft.Extensions.Resilience` | 9.x+ | Generic pipeline DI registration |
| `Polly.Core` | 8.x | Base API: ResiliencePipeline, strategies |
| `Polly.Extensions` | 8.x | DI integration for non-HTTP |

Only add what you need. If you only have HttpClient scenarios, `Microsoft.Extensions.Http.Resilience` pulls in everything transitively.

## Quick start: HttpClient with standard resilience

```csharp
// Infrastructure/Extensions/ResilienceServiceCollectionExtensions.cs
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Http.Resilience;

public static class ResilienceServiceCollectionExtensions
{
    public static IServiceCollection AddResilientHttpClients(
        this IServiceCollection services,
        IConfiguration configuration)
    {
        // Gestor de Seguridad — standard resilience (retry + CB + timeout)
        services.AddHttpClient("GestorSeguridad", client =>
        {
            client.BaseAddress = new Uri(
                configuration["ExternalServices:GestorSeguridad:BaseUrl"]
                ?? throw new InvalidOperationException("GestorSeguridad BaseUrl not configured"));
        })
        .AddStandardResilienceHandler();

        return services;
    }
}
```

One line. The standard handler adds: rate limiter → total timeout → retry (exponential backoff + jitter) → circuit breaker → attempt timeout. For most integrations, this is enough.

## Quick start: Custom pipeline for non-HTTP

```csharp
// Infrastructure/Extensions/ResilienceServiceCollectionExtensions.cs
using Polly;
using Microsoft.Extensions.DependencyInjection;

public static class ResilienceServiceCollectionExtensions
{
    public static IServiceCollection AddDatabaseResilience(
        this IServiceCollection services)
    {
        services.AddResiliencePipeline("sql-transient", builder =>
        {
            builder
                .AddRetry(new()
                {
                    MaxRetryAttempts = 3,
                    Delay = TimeSpan.FromMilliseconds(200),
                    BackoffType = DelayBackoffType.Exponential,
                    UseJitter = true,
                    ShouldHandle = new PredicateBuilder().Handle<TimeoutException>()
                })
                .AddTimeout(TimeSpan.FromSeconds(10));
        });

        return services;
    }
}
```

Consume with `ResiliencePipelineProvider<string>`:

```csharp
public sealed class SomeRepository(ResiliencePipelineProvider<string> pipelineProvider)
{
    private readonly ResiliencePipeline _pipeline = pipelineProvider.GetPipeline("sql-transient");

    public async Task<Result> QueryAsync(CancellationToken ct)
    {
        return await _pipeline.ExecuteAsync(async token =>
        {
            // your DB call here
        }, ct);
    }
}
```

## Customizing the standard handler

When defaults don't fit (e.g., Gestor de Seguridad needs longer timeout):

```csharp
services.AddHttpClient("GestorSeguridad", client => { /* ... */ })
    .AddStandardResilienceHandler(options =>
    {
        options.Retry.MaxRetryAttempts = 2;
        options.Retry.Delay = TimeSpan.FromSeconds(1);
        options.CircuitBreaker.SamplingDuration = TimeSpan.FromSeconds(30);
        options.CircuitBreaker.FailureRatio = 0.5;
        options.CircuitBreaker.MinimumThroughput = 10;
        options.TotalRequestTimeout.Timeout = TimeSpan.FromSeconds(30);
        options.AttemptTimeout.Timeout = TimeSpan.FromSeconds(10);
    });
```

## Strategy order matters

Polly executes strategies as a pipeline (outer → inner). The recommended order:

```
Outer timeout → Rate limiter → Retry → Circuit breaker → Inner timeout → Your call
```

The standard handler already follows this order. When building custom pipelines, respect this sequence.

## References

For detailed patterns and code:

- [references/http-resilience.md](references/http-resilience.md) — Full HttpClient resilience patterns: standard handler, custom handlers, per-endpoint configuration, typed clients
- [references/polly-pipelines.md](references/polly-pipelines.md) — Non-HTTP resilience: database retries, queue operations, generic pipeline patterns with DI
- [references/strategies-reference.md](references/strategies-reference.md) — Each strategy in detail: Retry, Circuit Breaker, Timeout, Rate Limiter, Hedging, Fallback — with configuration options and examples

## Gotchas

- **Never stack handlers.** Only ONE resilience handler per HttpClient. Use `AddStandardResilienceHandler()` OR `AddResilienceHandler()`, never both. If you need custom strategies, use the custom handler.
- **Don't retry non-transient errors.** A 400 Bad Request will never succeed on retry. The standard handler already filters for transient HTTP errors (408, 429, 5xx, network failures). If building custom, use `ShouldHandle` predicates carefully.
- **Polly v8 ≠ Polly v7.** The entire API changed. `Policy` → `ResiliencePipeline`, `PolicyBuilder` → `ResiliencePipelineBuilder`. If you find yourself writing `Policy.Handle<>().WaitAndRetryAsync()`, you're using the old API. Use `ResiliencePipelineBuilder.AddRetry()` instead.
- **Circuit breaker sampling duration.** Default is 30s. If your service has low throughput (<10 requests in 30s), the CB may never trip because `MinimumThroughput` isn't reached. Lower `MinimumThroughput` for low-traffic integrations.
- **Attempt timeout vs total timeout.** Attempt timeout applies to each individual try. Total timeout applies to the entire operation including all retries. If `AttemptTimeout × (MaxRetries + 1) > TotalTimeout`, some retries will be cut short by the total timeout.
- **Jitter is important.** Without jitter, all clients retry at the same instant after a failure (thundering herd). Always use `UseJitter = true` on retry.
- **IHttpClientFactory is required.** Resilience handlers only work with `IHttpClientFactory`-managed clients. If you're doing `new HttpClient()`, none of this applies.
