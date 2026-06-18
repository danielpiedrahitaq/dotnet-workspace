# Resilience Strategies Reference (Polly v8)

Quick reference for each strategy with configuration options and usage examples.

---

## Retry

Re-executes the operation when it fails with a transient error.

```csharp
builder.AddRetry(new RetryStrategyOptions
{
    MaxRetryAttempts = 3,                          // How many times to retry
    Delay = TimeSpan.FromMilliseconds(500),        // Initial delay
    BackoffType = DelayBackoffType.Exponential,     // Exponential, Linear, Constant
    UseJitter = true,                              // Randomize delays to avoid thundering herd
    ShouldHandle = new PredicateBuilder()
        .Handle<TimeoutException>()
        .Handle<HttpRequestException>(),
    OnRetry = args =>
    {
        // Optional: log or track retries
        Console.WriteLine($"Retry #{args.AttemptNumber}, delay: {args.RetryDelay}");
        return ValueTask.CompletedTask;
    }
});
```

### Key options

| Option | Default | Notes |
|--------|---------|-------|
| `MaxRetryAttempts` | 3 | Total retries (not counting first attempt) |
| `Delay` | 2s | Base delay between attempts |
| `BackoffType` | Exponential | `Constant`, `Linear`, `Exponential` |
| `UseJitter` | false | Always set `true` in production |
| `MaxDelay` | null | Cap on maximum delay between attempts |
| `ShouldHandle` | Any exception | Predicate for what triggers retry |
| `DelayGenerator` | null | Custom delay logic (overrides Delay/BackoffType) |

### Backoff behavior

| Type | Delays (base 500ms) |
|------|---------------------|
| Constant | 500ms, 500ms, 500ms |
| Linear | 500ms, 1000ms, 1500ms |
| Exponential | 500ms, 1000ms, 2000ms |
| Exponential + Jitter | ~400ms, ~900ms, ~1800ms (randomized) |

### When NOT to retry

- Client errors (400, 401, 403, 404) — they will never succeed
- Business validation failures
- Operations that already completed but response was lost (unless idempotent)
- Inside a transaction that already rolled back

---

## Circuit Breaker

Stops calling a failing service to let it recover. Three states: Closed (normal) → Open (blocking) → Half-Open (testing).

```csharp
builder.AddCircuitBreaker(new CircuitBreakerStrategyOptions
{
    FailureRatio = 0.5,                            // 50% failure rate to trip
    SamplingDuration = TimeSpan.FromSeconds(30),   // Window to measure failures
    MinimumThroughput = 10,                        // Min requests before CB can trip
    BreakDuration = TimeSpan.FromSeconds(15),      // How long to stay open
    ShouldHandle = new PredicateBuilder()
        .Handle<HttpRequestException>()
        .Handle<TimeoutException>(),
    OnOpened = args =>
    {
        Console.WriteLine($"Circuit OPENED for {args.BreakDuration}");
        return ValueTask.CompletedTask;
    },
    OnClosed = args =>
    {
        Console.WriteLine("Circuit CLOSED — service recovered");
        return ValueTask.CompletedTask;
    },
    OnHalfOpened = args =>
    {
        Console.WriteLine("Circuit HALF-OPEN — testing service...");
        return ValueTask.CompletedTask;
    }
});
```

### Key options

| Option | Default | Notes |
|--------|---------|-------|
| `FailureRatio` | 0.1 (10%) | Fraction of failures to trip |
| `SamplingDuration` | 30s | Rolling window for measurement |
| `MinimumThroughput` | 2 | Min requests in window before CB evaluates |
| `BreakDuration` | 5s | How long circuit stays open |

### State machine

```
CLOSED ──(failure ratio exceeded)──► OPEN
  ▲                                    │
  │                                    │ (BreakDuration expires)
  │                                    ▼
  └──────(request succeeds)─────── HALF-OPEN
          (request fails → OPEN again)
```

### Tuning guidelines

| Scenario | FailureRatio | MinimumThroughput | SamplingDuration |
|----------|-------------|-------------------|-----------------|
| High-traffic API (>100 rps) | 0.1–0.3 | 20–50 | 30s |
| Medium-traffic (10–100 rps) | 0.3–0.5 | 10–20 | 30s |
| Low-traffic (<10 rps) | 0.5–0.8 | 3–5 | 60s |
| Gestor de Seguridad (batch) | 0.5 | 5 | 30s |

Low-traffic services need lower `MinimumThroughput` or the CB never trips because it never collects enough samples.

---

## Timeout

Cancels the operation if it takes too long. Two levels:

### Attempt timeout (inner)

Applied to each individual attempt:

```csharp
builder.AddTimeout(new TimeoutStrategyOptions
{
    Timeout = TimeSpan.FromSeconds(3),
    OnTimeout = args =>
    {
        Console.WriteLine($"Timeout after {args.Timeout}");
        return ValueTask.CompletedTask;
    }
});
```

### Total timeout (outer)

Applied to the entire operation including all retries:

```csharp
// Outer timeout wraps everything
builder
    .AddTimeout(TimeSpan.FromSeconds(30))  // Total: 30s max for all attempts
    .AddRetry(new RetryStrategyOptions
    {
        MaxRetryAttempts = 3,
        Delay = TimeSpan.FromSeconds(1),
    })
    .AddTimeout(TimeSpan.FromSeconds(5));  // Per-attempt: 5s max each
```

### Key options

| Option | Default | Notes |
|--------|---------|-------|
| `Timeout` | 30s | Duration before cancellation |
| `OnTimeout` | null | Callback for logging/metrics |

### Interaction with CancellationToken

Polly timeout creates an internal `CancellationTokenSource`. If the user's token is already cancelled, Polly respects it immediately. The timeout only applies when the user's token is still valid.

Throws `TimeoutRejectedException` when timeout triggers. The retry strategy handles this automatically if placed after timeout in the pipeline.

---

## Rate Limiter

Controls concurrency or throughput to prevent overwhelming a downstream service.

```csharp
using System.Threading.RateLimiting;

builder.AddRateLimiter(new RateLimiterStrategyOptions
{
    DefaultRateLimiterOptions = new ConcurrencyLimiterOptions
    {
        PermitLimit = 50,             // Max concurrent executions
        QueueLimit = 20,              // Requests queued when limit reached
        QueueProcessingOrder = QueueProcessingOrder.OldestFirst
    },
    OnRejected = args =>
    {
        Console.WriteLine("Rate limited — request rejected");
        return ValueTask.CompletedTask;
    }
});
```

### Limiter types

| Type | Use case |
|------|----------|
| `ConcurrencyLimiter` | Limit simultaneous executions (bulkhead pattern) |
| `TokenBucketRateLimiter` | Limit requests per time window (e.g., 100/min) |
| `SlidingWindowRateLimiter` | Smooth rate limiting with sliding window |
| `FixedWindowRateLimiter` | Simple counter per time window |

### Token bucket example

```csharp
builder.AddRateLimiter(new RateLimiterStrategyOptions
{
    DefaultRateLimiterOptions = new TokenBucketRateLimiterOptions
    {
        TokenLimit = 100,
        ReplenishmentPeriod = TimeSpan.FromSeconds(1),
        TokensPerPeriod = 10,
        QueueLimit = 50,
        AutoReplenishment = true
    }
});
```

### When to use

- Protecting downstream services with known rate limits (APIs with quotas)
- Preventing resource exhaustion under load
- Implementing the bulkhead pattern (isolating resources)

---

## Hedging

Sends parallel requests when the primary takes too long. Returns the first successful result.

```csharp
builder.AddHedging(new HedgingStrategyOptions<HttpResponseMessage>
{
    MaxHedgedAttempts = 2,                         // Up to 2 parallel hedged requests
    Delay = TimeSpan.FromMilliseconds(500),        // Wait 500ms before hedging
    ShouldHandle = new PredicateBuilder<HttpResponseMessage>()
        .Handle<HttpRequestException>()
        .HandleResult(r => r.StatusCode >= System.Net.HttpStatusCode.InternalServerError),
});
```

### Key options

| Option | Default | Notes |
|--------|---------|-------|
| `MaxHedgedAttempts` | 1 | Number of parallel hedged requests |
| `Delay` | 2s | Wait before spawning next attempt |
| `DelayGenerator` | null | Custom delay logic |
| `ActionGenerator` | null | Custom action for hedged attempts (e.g., different endpoint) |

### Requirements for safe hedging

1. Operation must be **idempotent** — calling it twice produces the same result
2. Downstream must handle **concurrent identical requests** safely
3. Cost of parallel calls must be acceptable (not billed per call)

### Hedging with route selection (advanced)

```csharp
builder.AddHedging(new HedgingStrategyOptions<HttpResponseMessage>
{
    MaxHedgedAttempts = 2,
    Delay = TimeSpan.FromMilliseconds(200),
    ActionGenerator = args =>
    {
        // Use a different endpoint for hedged attempts
        return () => SendToFallbackEndpointAsync(args.PrimaryContext.CancellationToken);
    }
});
```

---

## Fallback

Returns a default value when the operation fails, instead of throwing.

```csharp
builder.AddFallback(new FallbackStrategyOptions<ServiceResponse>
{
    ShouldHandle = new PredicateBuilder<ServiceResponse>()
        .Handle<HttpRequestException>()
        .Handle<TimeoutRejectedException>()
        .HandleResult(r => !r.IsSuccess),
    FallbackAction = args =>
    {
        // Return cached/default data instead of failing
        var fallback = new ServiceResponse
        {
            IsSuccess = false,
            Data = GetCachedData(),
            ErrorMessage = "Service unavailable — returning cached data"
        };
        return Outcome.FromResultAsValueTask(fallback);
    },
    OnFallback = args =>
    {
        Console.WriteLine($"Fallback activated: {args.Outcome.Exception?.Message}");
        return ValueTask.CompletedTask;
    }
});
```

### Key options

| Option | Default | Notes |
|--------|---------|-------|
| `ShouldHandle` | Any exception | When to activate fallback |
| `FallbackAction` | (required) | What to return on failure |
| `OnFallback` | null | Callback for logging |

### Common fallback patterns

| Pattern | Description |
|---------|-------------|
| Cached data | Return stale cached response |
| Default value | Return empty/neutral result |
| Degraded response | Return partial data with flag |
| Alternative source | Call backup service |

---

## Strategy composition order

The order in which you add strategies to the pipeline matters. Polly executes them as an onion (first added = outermost):

```
Request → [Total Timeout] → [Rate Limiter] → [Retry] → [Circuit Breaker] → [Attempt Timeout] → Operation
```

### Recommended order (most common)

```csharp
builder
    .AddTimeout(TimeSpan.FromSeconds(30))       // 1. Total timeout (outermost)
    .AddRateLimiter(/* ... */)                  // 2. Rate limiter
    .AddRetry(/* ... */)                        // 3. Retry
    .AddCircuitBreaker(/* ... */)               // 4. Circuit breaker
    .AddTimeout(TimeSpan.FromSeconds(3));       // 5. Attempt timeout (innermost)
```

### Why this order?

- **Total timeout** outside retry: caps the entire operation regardless of retries
- **Rate limiter** before retry: prevents retries from exceeding rate limits
- **Retry** outside CB: retries trigger when CB is closed; if CB opens mid-retry, remaining retries fail fast
- **CB** inside retry: CB tracks per-attempt success/failure accurately
- **Attempt timeout** innermost: each attempt gets its own time budget

### Minimal pipeline (most common in practice)

```csharp
// For most services, retry + timeout is enough
builder
    .AddRetry(new RetryStrategyOptions
    {
        MaxRetryAttempts = 3,
        Delay = TimeSpan.FromMilliseconds(500),
        BackoffType = DelayBackoffType.Exponential,
        UseJitter = true,
    })
    .AddTimeout(TimeSpan.FromSeconds(10));
```

Add circuit breaker only when you have enough traffic to make sampling meaningful (>5 requests per sampling window).
