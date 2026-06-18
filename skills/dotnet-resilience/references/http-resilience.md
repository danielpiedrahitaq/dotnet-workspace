# HTTP Resilience Patterns

## Package

```xml
<PackageReference Include="Microsoft.Extensions.Http.Resilience" Version="9.*" />
```

This transitively pulls in `Polly.Core`, `Polly.Extensions`, and `Microsoft.Extensions.Resilience`.

---

## Standard Resilience Handler

The one-liner that covers 90% of use cases. Adds a pre-configured pipeline with sensible defaults:

```csharp
services.AddHttpClient("GestorSeguridad", client =>
{
    client.BaseAddress = new Uri(configuration["ExternalServices:GestorSeguridad:BaseUrl"]!);
})
.AddStandardResilienceHandler();
```

### What it includes (in execution order)

| Strategy | Default | Purpose |
|----------|---------|---------|
| Rate Limiter | 1000 concurrent | Prevent overwhelming the target |
| Total Request Timeout | 30s | Hard cap on entire operation |
| Retry | 3 attempts, exponential backoff + jitter | Recover from transient faults |
| Circuit Breaker | 10% failure ratio, 30s sampling | Stop calling a broken service |
| Attempt Timeout | 2s | Fail fast per individual attempt |

### Customizing defaults

```csharp
services.AddHttpClient("GestorSeguridad", client =>
{
    client.BaseAddress = new Uri(configuration["ExternalServices:GestorSeguridad:BaseUrl"]!);
})
.AddStandardResilienceHandler(options =>
{
    // Retry: fewer attempts, longer delay for slow external services
    options.Retry.MaxRetryAttempts = 2;
    options.Retry.Delay = TimeSpan.FromSeconds(1);
    options.Retry.BackoffType = DelayBackoffType.Exponential;
    options.Retry.UseJitter = true;

    // Circuit Breaker: open after 50% failures in 30s window
    options.CircuitBreaker.SamplingDuration = TimeSpan.FromSeconds(30);
    options.CircuitBreaker.FailureRatio = 0.5;
    options.CircuitBreaker.MinimumThroughput = 10;
    options.CircuitBreaker.BreakDuration = TimeSpan.FromSeconds(15);

    // Timeouts
    options.TotalRequestTimeout.Timeout = TimeSpan.FromSeconds(30);
    options.AttemptTimeout.Timeout = TimeSpan.FromSeconds(5);
});
```

### Binding from configuration (appsettings.json)

```json
{
  "ExternalServices": {
    "GestorSeguridad": {
      "BaseUrl": "https://gestor.agaval.com/api",
      "Resilience": {
        "Retry": {
          "MaxRetryAttempts": 2,
          "Delay": "00:00:01"
        },
        "TotalRequestTimeout": {
          "Timeout": "00:00:30"
        },
        "AttemptTimeout": {
          "Timeout": "00:00:05"
        }
      }
    }
  }
}
```

```csharp
services.AddHttpClient("GestorSeguridad", client =>
{
    client.BaseAddress = new Uri(configuration["ExternalServices:GestorSeguridad:BaseUrl"]!);
})
.AddStandardResilienceHandler(configuration.GetSection("ExternalServices:GestorSeguridad:Resilience"));
```

---

## Custom Resilience Handler

When standard defaults don't fit your scenario — e.g., you want retry + timeout but no circuit breaker:

```csharp
services.AddHttpClient("PaymentGateway", client =>
{
    client.BaseAddress = new Uri(configuration["ExternalServices:PaymentGateway:BaseUrl"]!);
})
.AddResilienceHandler("payment-pipeline", builder =>
{
    builder
        .AddTimeout(TimeSpan.FromSeconds(15))
        .AddRetry(new HttpRetryStrategyOptions
        {
            MaxRetryAttempts = 2,
            Delay = TimeSpan.FromMilliseconds(500),
            BackoffType = DelayBackoffType.Exponential,
            UseJitter = true,
        })
        .AddTimeout(TimeSpan.FromSeconds(3)); // per-attempt timeout
});
```

The pipeline name ("payment-pipeline") must be unique across the application. It's used for telemetry and logging.

---

## Typed HttpClient with resilience

If you use typed clients (recommended for DI clarity):

```csharp
// Infrastructure/ExternalServices/GestorSeguridadClient.cs
public sealed class GestorSeguridadClient(HttpClient httpClient)
{
    public async Task<List<MenuDto>> GetMenuAsync(
        List<string> permisos,
        CancellationToken ct)
    {
        var response = await httpClient.PostAsJsonAsync("menu", new { permisos }, ct);
        response.EnsureSuccessStatusCode();
        return await response.Content.ReadFromJsonAsync<List<MenuDto>>(ct) ?? [];
    }
}

// DI registration
services.AddHttpClient<GestorSeguridadClient>(client =>
{
    client.BaseAddress = new Uri(configuration["ExternalServices:GestorSeguridad:BaseUrl"]!);
})
.AddStandardResilienceHandler();
```

The resilience handler wraps the typed client transparently — no code changes inside the client class.

---

## Per-endpoint resilience (different strategies per route)

Sometimes one HttpClient talks to multiple endpoints with different SLAs:

```csharp
services.AddHttpClient("MultiEndpoint", client =>
{
    client.BaseAddress = new Uri("https://api.example.com/");
})
.AddResilienceHandler("fast-endpoint", builder =>
{
    builder.AddTimeout(TimeSpan.FromSeconds(2));
    builder.AddRetry(new HttpRetryStrategyOptions { MaxRetryAttempts = 1 });
})
// NOTE: You can NOT add a second handler to the same client.
// Instead, register separate named clients per endpoint.
```

For different resilience per endpoint, register separate named/typed clients:

```csharp
services.AddHttpClient("GestorSeguridad-Menu", client => { /* ... */ })
    .AddStandardResilienceHandler(opts => opts.AttemptTimeout.Timeout = TimeSpan.FromSeconds(5));

services.AddHttpClient("GestorSeguridad-Users", client => { /* ... */ })
    .AddStandardResilienceHandler(opts => opts.AttemptTimeout.Timeout = TimeSpan.FromSeconds(10));
```

---

## Standard Hedging Handler

For latency-sensitive operations where you can send parallel requests:

```csharp
services.AddHttpClient("SearchService", client =>
{
    client.BaseAddress = new Uri(configuration["ExternalServices:Search:BaseUrl"]!);
})
.AddStandardHedgingHandler();
```

Hedging sends parallel requests if the first one takes too long. Requirements:
- The endpoint must be **idempotent** (GET, or POST with idempotency keys)
- The endpoint must support **concurrent identical requests** safely

Do NOT use hedging for:
- Payment processing
- State-changing operations without idempotency keys
- Endpoints that charge per call

---

## Transient error detection

The HTTP resilience handlers automatically handle these as transient:
- HTTP 408 (Request Timeout)
- HTTP 429 (Too Many Requests)
- HTTP 5xx (Server errors)
- `HttpRequestException` (network failures)
- `TimeoutRejectedException` (Polly timeout)

They do NOT retry:
- HTTP 4xx (client errors except 408, 429)
- `TaskCanceledException` from user cancellation (not timeout)

To add custom transient detection:

```csharp
.AddStandardResilienceHandler(options =>
{
    options.Retry.ShouldHandle = args => ValueTask.FromResult(
        args.Outcome.Result?.StatusCode == System.Net.HttpStatusCode.Conflict
        || HttpClientResiliencePredicates.IsTransient(args.Outcome));
});
```

---

## Observability

The resilience handlers emit structured logs and metrics automatically:
- `Polly.Core.OnRetry` — logged at Warning level
- `Polly.Core.OnCircuitBreakerOpened` — logged at Error level
- Metrics via `System.Diagnostics.Metrics` (compatible with OpenTelemetry)

If using Serilog + Elastic APM (per `dotnet-elastic-apm` skill), these events appear automatically in your dashboards.

---

## Testing

In integration tests, you typically want to disable or shorten resilience to avoid slow tests:

```csharp
// In your WebApplicationFactory configuration
services.ConfigureAll<HttpStandardResilienceOptions>(options =>
{
    options.Retry.MaxRetryAttempts = 0;
    options.CircuitBreaker.SamplingDuration = TimeSpan.FromMilliseconds(100);
    options.TotalRequestTimeout.Timeout = TimeSpan.FromSeconds(5);
    options.AttemptTimeout.Timeout = TimeSpan.FromSeconds(5);
});
```

Or remove the handler entirely in tests if using WireMock (which is always local and fast):

```csharp
services.RemoveAll<IHttpMessageHandlerBuilderFilter>();
```
