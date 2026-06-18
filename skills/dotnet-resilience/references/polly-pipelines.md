# Non-HTTP Resilience Pipelines (Polly v8 + DI)

Use `ResiliencePipeline` directly when protecting operations that are NOT HttpClient calls: database queries, message queue operations, file I/O, or any external integration accessed through custom adapters.

## Packages

```xml
<PackageReference Include="Microsoft.Extensions.Resilience" Version="9.*" />
```

This pulls in `Polly.Core` and `Polly.Extensions` transitively.

---

## Registering pipelines in DI

Use `AddResiliencePipeline` in an infrastructure extension method:

```csharp
// Infrastructure/Extensions/ResilienceServiceCollectionExtensions.cs
using Microsoft.Extensions.DependencyInjection;
using Polly;
using Polly.Retry;
using Polly.Timeout;

public static class ResilienceServiceCollectionExtensions
{
    public static IServiceCollection AddInfrastructureResilience(
        this IServiceCollection services)
    {
        // Pipeline for transient SQL errors
        services.AddResiliencePipeline("sql-transient", builder =>
        {
            builder
                .AddRetry(new RetryStrategyOptions
                {
                    MaxRetryAttempts = 3,
                    Delay = TimeSpan.FromMilliseconds(200),
                    BackoffType = DelayBackoffType.Exponential,
                    UseJitter = true,
                    ShouldHandle = new PredicateBuilder()
                        .Handle<TimeoutException>()
                        .Handle<InvalidOperationException>(ex =>
                            ex.Message.Contains("transient", StringComparison.OrdinalIgnoreCase))
                })
                .AddTimeout(TimeSpan.FromSeconds(15));
        });

        // Pipeline for external service adapters (non-HTTP)
        services.AddResiliencePipeline("external-adapter", builder =>
        {
            builder
                .AddRetry(new RetryStrategyOptions
                {
                    MaxRetryAttempts = 2,
                    Delay = TimeSpan.FromSeconds(1),
                    BackoffType = DelayBackoffType.Exponential,
                    UseJitter = true,
                })
                .AddCircuitBreaker(new()
                {
                    FailureRatio = 0.5,
                    SamplingDuration = TimeSpan.FromSeconds(30),
                    MinimumThroughput = 5,
                    BreakDuration = TimeSpan.FromSeconds(15),
                })
                .AddTimeout(TimeSpan.FromSeconds(10));
        });

        return services;
    }
}
```

---

## Consuming pipelines

Inject `ResiliencePipelineProvider<string>` and resolve the pipeline by name:

```csharp
using Polly;

public sealed class OrderRepository(
    AppDbContext context,
    ResiliencePipelineProvider<string> pipelineProvider)
{
    private readonly ResiliencePipeline _pipeline =
        pipelineProvider.GetPipeline("sql-transient");

    public async Task<Order?> GetByIdAsync(Guid id, CancellationToken ct)
    {
        return await _pipeline.ExecuteAsync(async token =>
        {
            return await context.Orders
                .AsNoTracking()
                .FirstOrDefaultAsync(o => o.Id == id, token);
        }, ct);
    }
}
```

The pipeline is resolved once at construction (it's thread-safe and reusable). Each call to `ExecuteAsync` runs through the configured strategies.

---

## Typed pipelines (for strong typing)

If you prefer compile-time safety over string keys:

```csharp
// Define a marker type
public sealed class SqlTransientPipeline;

// Register with type key
services.AddResiliencePipeline<SqlTransientPipeline, string>(
    "sql-transient", builder =>
    {
        builder
            .AddRetry(new RetryStrategyOptions { /* ... */ })
            .AddTimeout(TimeSpan.FromSeconds(15));
    });

// Consume
public sealed class OrderRepository(
    ResiliencePipelineProvider<string> pipelineProvider)
{
    // Still resolved by string key, but registration is typed
    private readonly ResiliencePipeline _pipeline =
        pipelineProvider.GetPipeline("sql-transient");
}
```

In practice, string keys are simpler and sufficient for most projects. Use typed pipelines only if you have many pipelines and want to organize them.

---

## Pattern: Database retry with EF Core

EF Core has built-in retry via `EnableRetryOnFailure()`, but it only covers SQL transient errors. If you need broader retry (e.g., wrapping the entire unit of work), use Polly:

```csharp
public sealed class UnitOfWork(
    AppDbContext context,
    ResiliencePipelineProvider<string> pipelineProvider)
{
    private readonly ResiliencePipeline _pipeline =
        pipelineProvider.GetPipeline("sql-transient");

    public async Task<T> ExecuteAsync<T>(
        Func<CancellationToken, Task<T>> operation,
        CancellationToken ct)
    {
        return await _pipeline.ExecuteAsync(operation, ct);
    }
}
```

**Important:** Do NOT combine EF Core's `EnableRetryOnFailure()` with Polly retry on the same operation — you get retry × retry = exponential explosion. Choose one:

| Scenario | Use |
|----------|-----|
| Simple SQL transient retries | `EnableRetryOnFailure()` in DbContext — simpler |
| Complex retry with CB + timeout | Polly pipeline — more control |
| Wrapping entire unit of work | Polly pipeline — EF retry is per-command only |

---

## Pattern: Message queue consumer resilience

For background workers consuming messages from queues (RabbitMQ, Azure Service Bus):

```csharp
services.AddResiliencePipeline("queue-consumer", builder =>
{
    builder
        .AddRetry(new RetryStrategyOptions
        {
            MaxRetryAttempts = 5,
            Delay = TimeSpan.FromSeconds(2),
            BackoffType = DelayBackoffType.Exponential,
            UseJitter = true,
            ShouldHandle = new PredicateBuilder()
                .Handle<TimeoutException>()
                .Handle<IOException>()
        })
        .AddCircuitBreaker(new()
        {
            FailureRatio = 0.8,        // More tolerant — queues have bursty failures
            SamplingDuration = TimeSpan.FromSeconds(60),
            MinimumThroughput = 20,
            BreakDuration = TimeSpan.FromSeconds(30),
        })
        .AddTimeout(TimeSpan.FromSeconds(30));
});
```

For queue consumers, higher retry counts and more tolerant CB thresholds are appropriate because:
- Messages can be re-queued (no data loss on failure)
- Downstream services may have longer recovery times
- Throughput is less latency-sensitive than HTTP

---

## Pattern: File/Blob storage operations

For retry on file I/O or blob storage (when NOT going through HttpClient):

```csharp
services.AddResiliencePipeline("file-io", builder =>
{
    builder
        .AddRetry(new RetryStrategyOptions
        {
            MaxRetryAttempts = 3,
            Delay = TimeSpan.FromMilliseconds(500),
            BackoffType = DelayBackoffType.Linear,
            ShouldHandle = new PredicateBuilder()
                .Handle<IOException>()
                .Handle<UnauthorizedAccessException>() // Transient file locks
        })
        .AddTimeout(TimeSpan.FromSeconds(10));
});
```

---

## Pipeline with result type

When your operation returns a result that indicates failure (not just exceptions):

```csharp
services.AddResiliencePipeline<string, ServiceResponse>("service-call", builder =>
{
    builder
        .AddRetry(new RetryStrategyOptions<ServiceResponse>
        {
            MaxRetryAttempts = 2,
            Delay = TimeSpan.FromSeconds(1),
            ShouldHandle = new PredicateBuilder<ServiceResponse>()
                .Handle<TimeoutException>()
                .HandleResult(r => r.StatusCode >= 500) // Retry on result too
        })
        .AddTimeout(TimeSpan.FromSeconds(10));
});
```

Consume with the typed provider:

```csharp
public sealed class ExternalServiceAdapter(
    ResiliencePipelineProvider<string> pipelineProvider)
{
    private readonly ResiliencePipeline<ServiceResponse> _pipeline =
        pipelineProvider.GetPipeline<ServiceResponse>("service-call");

    public async Task<ServiceResponse> CallAsync(Request req, CancellationToken ct)
    {
        return await _pipeline.ExecuteAsync(async token =>
        {
            // Your call that returns ServiceResponse
            return await InternalCallAsync(req, token);
        }, ct);
    }
}
```

---

## Organizing pipelines by concern

For larger projects, group pipeline registrations by domain:

```csharp
// Infrastructure/Extensions/ResilienceServiceCollectionExtensions.cs
public static class ResilienceServiceCollectionExtensions
{
    public static IServiceCollection AddInfrastructureResilience(
        this IServiceCollection services)
    {
        services.AddDatabaseResilience();
        services.AddMessagingResilience();
        services.AddExternalServiceResilience();
        return services;
    }

    private static IServiceCollection AddDatabaseResilience(
        this IServiceCollection services)
    {
        services.AddResiliencePipeline("sql-transient", builder => { /* ... */ });
        return services;
    }

    private static IServiceCollection AddMessagingResilience(
        this IServiceCollection services)
    {
        services.AddResiliencePipeline("queue-consumer", builder => { /* ... */ });
        return services;
    }

    private static IServiceCollection AddExternalServiceResilience(
        this IServiceCollection services)
    {
        services.AddResiliencePipeline("external-adapter", builder => { /* ... */ });
        return services;
    }
}
```

---

## Testing pipelines

For unit tests, you can create pipelines inline without DI:

```csharp
// In tests — create a no-op pipeline
var pipeline = ResiliencePipeline.Empty;

// Or a pipeline that always fails (for testing error handling)
var pipeline = new ResiliencePipelineBuilder()
    .AddTimeout(TimeSpan.FromMilliseconds(1)) // Instantly timeout
    .Build();
```

For integration tests, override pipeline configuration:

```csharp
services.AddResiliencePipeline("sql-transient", builder =>
{
    // No retry in tests — fail immediately
    builder.AddTimeout(TimeSpan.FromSeconds(5));
});
```
