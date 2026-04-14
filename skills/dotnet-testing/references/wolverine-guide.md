# Referencia: Testing con Wolverine (Message Bus)

Tests de Wolverine son **diferentes** a tests de API HTTP tradicional.
No hay HTTP — invocas handlers directamente con `await Bus.InvokeAsync(command)`.

---

## Diferencias vs API Tests

| Aspecto | API Tests | Wolverine Tests |
|---|---|---|
| **Invocación** | `POST /api/ruta` (HTTP) | `Bus.InvokeAsync(command)` (directo) |
| **Respuesta** | `HttpStatusCode`, headers | Resultado del handler + modificación de estado |
| **Pipeline** | Controller → Service → DB | Wolverine pipeline → Handler → DB |
| **Validación** | FluentValidation en controller | Wolverine pipeline + FluentValidation |
| **Builder de Fixture** | `WebApplicationFactory<Program>` | `IHost` completo (sin HTTP) |

---

## Estructura de un Test de Wolverine

```csharp
public class [Feature]Tests : TestMediatorBase, IClassFixture<TestContextFixture>
{
    private readonly IHost _host;

    public [Feature]Tests(TestContextFixture fixture) : base(fixture.ClientHost)
    {
        _host = fixture.ClientHost;
    }

    [Fact]
    public async Task Procesar_ComandoValido_ActualizaEstado()
    {
        // ARRANGE — capturar estado ANTES
        using var scopeAntes = _host.Services.CreateAsyncScope();
        var repoAntes = scopeAntes.ServiceProvider
            .GetRequiredService<I[Repositorio]<[Entidad]>>();
        var antes = await repoAntes.GetAsync(e => e.Id == "test-id");

        // ACT — invocar comando a través de Wolverine
        var command = new [Command] { Id = "test-id", Campo = "valor" };
        await Bus!.InvokeAsync(command);

        // ASSERT — capturar estado DESPUÉS (nuevo scope para evitar cache de EF)
        using var scopeDespues = _host.Services.CreateAsyncScope();
        var repoDespues = scopeDespues.ServiceProvider
            .GetRequiredService<I[Repositorio]<[Entidad]>>();
        var despues = await repoDespues.GetAsync(e => e.Id == "test-id");

        Assert.NotNull(despues);
        Assert.Equal("valor", despues.Campo);
    }
}
```

---

## Cómo configura Wolverine en IntegrationTestBuilder

```csharp
static class IntegrationTestBuilder
{
    public static IHost HostBuilder()
    {
        var builder = Host.CreateDefaultBuilder();
        builder.UseEnvironment("Testing");

        builder
            .UseWolverine(opts =>
            {
                // Descubrir handlers en el assembly de Application
                opts.Discovery.IncludeAssembly(Assembly.Load("[App].Application"));
            })
            .ConfigureServices((ctx, services) =>
            {
                // Cargar dependencias del worker
                services.LoadDependenciesWorker(ctx.Configuration);

                // Reemplazar DbContext por InMemory
                services.RemoveAll(typeof(DbContextOptions<[DbContext]>));
                services.AddDbContext<[DbContext]>(options =>
                    options.UseInMemoryDatabase("Testing-Workers"),
                    ServiceLifetime.Transient);

                // Si hay infraestructura (Redis, RabbitMQ), configurarla aquí
                services.ConfigureTestInfrastructure(TestInfrastructureMode.Testcontainers);
            });

        return builder.Build();
    }
}
```

---

## Patrón clave: Scopes separados

Cuando captures estado antes y después, **usa scopes diferentes** para evitar que EF retorne datos cacheados:

```csharp
// ✅ CORRECTO — dos scopes distintos
using var scopeAntes = _host.Services.CreateAsyncScope();
var repAntes = scopeAntes.ServiceProvider.GetRequiredService<I[Repo]>();
var antes = await repAntes.GetAsync(e => e.Id == "id");

await Bus!.InvokeAsync(command); // El bus usa su propio scope interno

using var scopeDespues = _host.Services.CreateAsyncScope();
var repDespues = scopeDespues.ServiceProvider.GetRequiredService<I[Repo]>();
var despues = await repDespues.GetAsync(e => e.Id == "id");

// ❌ INCORRECTO — reusar el mismo scope retorna datos cacheados
using var scope = _host.Services.CreateAsyncScope();
var rep = scope.ServiceProvider.GetRequiredService<I[Repo]>();
var antes = await rep.GetAsync(e => e.Id == "id");
await Bus!.InvokeAsync(command);
var despues = await rep.GetAsync(e => e.Id == "id"); // Puede retornar 'antes' cacheado
```

---

## Casos de prueba recomendados

### 1. Happy path: comando válido, cambio esperado

```csharp
[Fact]
public async Task ProcesarComando_DatosValidos_ActualizaCorrectamente()
{
    // Arrange
    using var scope = _host.Services.CreateAsyncScope();
    var repo = scope.ServiceProvider.GetRequiredService<I[Repositorio]>();
    var actual = await repo.GetAsync(e => e.Id == "001");

    // Act
    await Bus!.InvokeAsync(new [Command] { Id = "001", Accion = "Aprobar" });

    // Assert
    using var scope2 = _host.Services.CreateAsyncScope();
    var repo2 = scope2.ServiceProvider.GetRequiredService<I[Repositorio]>();
    var actualizado = await repo2.GetAsync(e => e.Id == "001");
    
    Assert.Equal("Aprobado", actualizado.Estado);
}
```

### 2. Validación: comando inválido, excepción esperada

```csharp
[Fact]
public async Task ProcesarComando_CampoRequerido_LanzaValidationException()
{
    // Act & Assert
    var comando = new [Command] { Id = null }; // Falta campo requerido
    
    var ex = await Record.ExceptionAsync(
        () => Bus!.InvokeAsync(comando));
    
    Assert.NotNull(ex);
    Assert.IsType<ValidationException>(ex);
}
```

### 3. Borde: comando válido pero sin cambios

```csharp
[Fact]
public async Task ProcesarComando_CondicionNoSeCumple_NoHaceCambios()
{
    // Arrange
    using var scope = _host.Services.CreateAsyncScope();
    var repo = scope.ServiceProvider.GetRequiredService<I[Repositorio]>();
    var vigente = await repo.GetAsync(e => e.Id == "002"); // Vigente, no vencido

    // Act
    await Bus!.InvokeAsync(new [Command] { Id = "002", Proceso = "ProcesarVencidos" });

    // Assert
    using var scope2 = _host.Services.CreateAsyncScope();
    var repo2 = scope2.ServiceProvider.GetRequiredService<I[Repositorio]>();
    var sinCambios = await repo2.GetAsync(e => e.Id == "002");
    
    Assert.Equal(vigente.Estado, sinCambios.Estado); // No cambió
}
```

---

## Si hay múltiples handlers en el pipeline

Wolverine permite agregar middleware/behaviors al pipeline. Úsalos para tests:

```csharp
builder.UseWolverine(opts =>
{
    opts.Handlers.Add<YourHandler>();
    
    // En tests, agregar behaviors
    if (env.IsEnvironment("Testing"))
    {
        opts.Handlers.Add<LoggingBehavior>(); // O el behavior que necesites
    }
});
```

---

## Si el handler usa dependencias externas (APIs HTTP)

Configura WireMock como siempre en `IntegrationTestBuilder`:

```csharp
builder.ConfigureServices((context, services) =>
{
    var wireMock = WireMockServer.Start();
    
    services.AddSingleton(wireMock);
    services.Configure<ExternalApiOptions>(opts =>
        opts.BaseUrl = wireMock.Urls[0]); // Override URL de test
});
```

El handler invocará el `HttpClient` contra WireMock en lugar del servidor real.

---

## Debugging: Cómo inspeccionar qué hace Wolverine

```csharp
// En IntegrationTestBuilder, agregar logging
.ConfigureLogging((ctx, logging) =>
{
    logging.AddConsole();
    logging.AddFilter("Wolverine", LogLevel.Debug); // Ver qué hace Wolverine
})
```

Al ejecutar `dotnet test`, verás los logs de Wolverine indicando qué handler se invocó.

---

## Resumen

```csharp
// Pattern base para tests de Wolverine:

[Fact]
public async Task [Accion]_[Contexto]_[ResultadoEsperado]()
{
    // ARRANGE — scope 1 para capturar antes
    using var scope1 = _host.Services.CreateAsyncScope();
    var repo1 = scope1.ServiceProvider.GetRequiredService<I[Repo]>();
    var antes = await repo1.GetAsync(...);

    // ACT — invocar comando/evento a través del bus
    await Bus!.InvokeAsync(new [Command] { ... });

    // ASSERT — scope 2 para capturar después (evita cache)
    using var scope2 = _host.Services.CreateAsyncScope();
    var repo2 = scope2.ServiceProvider.GetRequiredService<I[Repo]>();
    var despues = await repo2.GetAsync(...);

    // Assertions
    Assert.NotNull(despues);
    Assert.Equal("expectedValue", despues.Field);
}
```
