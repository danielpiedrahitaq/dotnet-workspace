# Integration Tests

## WebApplicationTestFactory

Override `CreateHost` (not `ConfigureWebHost`) to get full control over host construction and seeding.

```csharp
public class WebApplicationTestFactory : WebApplicationFactory<Program>
{
    private readonly Guid _id = Guid.NewGuid();

    public Guid Id => _id;

    protected override IHost CreateHost(IHostBuilder builder)
    {
        var rootDb = new InMemoryDatabaseRoot();

        builder.UseEnvironment("Testing");

        builder.ConfigureServices(services =>
        {
            // Remove DbContext and all EF Core infrastructure
            services.RemoveAll(typeof(DbContextOptions<PersistenceContext>));

            var efDescriptors = services.Where(d =>
            {
                var svcAsm  = d.ServiceType.Assembly.GetName().Name ?? "";
                var implAsm = d.ImplementationType?.Assembly.GetName().Name ?? "";
                return svcAsm.Contains("EntityFrameworkCore") ||
                       implAsm.Contains("EntityFrameworkCore");
            }).ToList();

            foreach (var descriptor in efDescriptors)
                services.Remove(descriptor);

            // Register in-memory DB with unique name per test instance
            services.AddDbContext<PersistenceContext>(options =>
                options.UseInMemoryDatabase($"Testing-{_id}", rootDb),
                ServiceLifetime.Transient);

            // Replace message broker — NEVER hardcode real credentials in tests
            services.RemoveAll(typeof(IConnection));
            services.AddSingleton<IConnection>(StubConnection.Create());

            // Replace external HTTP adapters — see WireMock section below
        });

        var host = base.CreateHost(builder);

        // Seed AFTER base.CreateHost — usar host.Services del host retornado,
        // nunca llamar builder.Build() antes de base.CreateHost ya que construye
        // el host dos veces y puede generar comportamiento inesperado.
        SeedDatabase(host.Services).GetAwaiter().GetResult();

        return host;
    }
}

---

## Seeding with DataProviderMock

Centralize all test data in a static `DataProviderMockAsync` class:

```csharp
public static class DataProviderMockAsync
{
    public static Task<IEnumerable<TipoCredito>> GetTipoCreditosAsync()
        => Task.FromResult<IEnumerable<TipoCredito>>(
        [
            new TipoCredito { Id = 1, Nombre = "Crédito de consumo" },
            new TipoCredito { Id = 2, Nombre = "Crédito hipotecario" }
        ]);

    // One method per aggregate / catalog table
}
```

Seed via a generic helper that uses your repository and unit-of-work ports:

```csharp
private static async Task SeedDatabase(IServiceProvider services)
{
    using var scope = services.CreateAsyncScope();
    var sp = scope.ServiceProvider;

    await AddEntitiesAsync(sp, await DataProviderMockAsync.GetTipoCreditosAsync());
    await AddEntitiesAsync(sp, await DataProviderMockAsync.GetDepartamentosAsync());
    // ... remaining catalogs
}

private static async Task AddEntitiesAsync<TEntity>(
    IServiceProvider serviceProvider,
    IEnumerable<TEntity> entities) where TEntity : DomainEntity
{
    var repository  = serviceProvider.GetRequiredService<ITransaRepository<TEntity>>();
    var unitOfWork  = serviceProvider.GetRequiredService<IUnitOfWork>();

    foreach (var entity in entities)
    {
        await repository.AddAsync(entity);
        await unitOfWork.SaveAsync();
    }
}
```

---

## Replacing External HTTP Dependencies (WireMock)

For external HTTP APIs, use `WireMockServer` instead of real connections:

```csharp
builder.ConfigureServices(services =>
{
    // Remove the real HttpClientAdapter registration
    services.RemoveAll<IHttpClientAdapter>();

    // Register a mock stub
    services.AddSingleton<IHttpClientAdapter, StubHttpClientAdapter>();
});
```

```csharp
public class StubHttpClientAdapter : IHttpClientAdapter
{
    public Task<string> GetAsync(Uri url) =>
        Task.FromResult("{\"resultado\": []}");

    public Task<string> GetAsync(Uri url, string? headerName, string? headerValue) =>
        Task.FromResult("{\"resultado\": []}");

    public Task<string> PostAsync(Uri url, StringContent content, string? headerName, string? headerValue) =>
        Task.FromResult("{\"resultado\": []}");
}
```

> **Never hardcode real credentials** (passwords, connection strings, API keys) in test files.
> Use `appsettings.Testing.json` or environment variables in CI for any real external dependency.

---

## Test Class Structure

Los test classes reciben `TestContextFixture` via `IClassFixture<T>` — el fixture tiene el cliente ya autenticado.

Compartir `_json_options` como campo estático evita crear la instancia en cada test:

```csharp
public class CreditoControllerTest : IClassFixture<TestContextFixture>
{
    private readonly HttpClient _client;
    private static readonly JsonSerializerOptions _jsonOptions =
        new() { PropertyNameCaseInsensitive = true };

    public CreditoControllerTest(TestContextFixture fixture)
    {
        _client = fixture.Client;
    }

    [Fact]
    public async Task ObtenerTipoCreditos_Success()
    {
        // Act
        var response = await _client.GetAsync("api/creditos/tipo-creditos");
        var respuesta = await response.Content.ReadFromJsonAsync<List<TipoCreditoDto>>(_jsonOptions);

        // Assert
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        Assert.NotNull(respuesta);
        Assert.Contains(respuesta, tc => tc.Codigo == "TC01");
    }

    [Fact]
    public async Task CrearSolicitud_DatosValidos_RetornaCreated()
    {
        // Arrange
        var request = new CrearSolicitudRequest(TipoCredito: 1, Monto: 5_000_000);

        // Act
        var response = await _client.PostAsJsonAsync("api/solicitudes", request);
        var respuesta = await response.Content.ReadFromJsonAsync<SolicitudDto>(_jsonOptions);

        // Assert
        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        Assert.NotNull(respuesta);
    }
}
```

> `ReadFromJsonAsync<T>` es preferible al patrón `ReadAsStringAsync` + `JsonSerializer.Deserialize`
> porque deserializa directamente desde el stream, evitando una string intermedia.

---

## Authentication in Tests

### TokenTestBuilder

Genera JWT tokens reales en memoria con una clave simétrica aleatoria por cada test run.
A diferencia de un bypass de auth, aquí el token **se valida realmente** — simulando el flujo de AzureAD B2C.

```csharp
public static class TokenTestBuilder
{
    public static string       Issuer             { get; } = Guid.NewGuid().ToString();
    public static SecurityKey  SecurityKey        { get; }
    public static SigningCredentials SigningCredentials { get; }

    private static readonly JwtSecurityTokenHandler s_tokenHandler = new();
    private static readonly RandomNumberGenerator   s_rng = RandomNumberGenerator.Create();
    private static readonly byte[] s_key = new byte[32];

    static TokenTestBuilder()
    {
        s_rng.GetBytes(s_key);
        SecurityKey        = new SymmetricSecurityKey(s_key) { KeyId = Guid.NewGuid().ToString() };
        SigningCredentials  = new SigningCredentials(SecurityKey, SecurityAlgorithms.HmacSha256);
    }

    private static string GenerateJwtToken(IEnumerable<Claim> claims)
        => s_tokenHandler.WriteToken(new JwtSecurityToken(
            Issuer,
            "{audience-client-id}",     // reemplazar con el ClientId de la app
            claims,
            notBefore: null,
            expires: DateTime.UtcNow.AddMinutes(20),
            SigningCredentials));

    public static string ObtenerToken()
    {
        var claims = new List<Claim>
        {
            new("sub",                         "{user-id}"),
            new("given_name",                  "Usuario Test"),
            new("extension_authorization_groups", "Modulo.Permiso"),
            new("roles",                       "RolAdministrador")
        };

        return GenerateJwtToken(claims);
    }

    // Agregar un método por cada contexto de claims distinto que requieran los tests
}
```

### Configurar WebApplicationTestFactory para aceptar el token

En `ConfigureServices` del factory, sobrescribir la validación JWT con la clave del `TokenTestBuilder`:

```csharp
services.PostConfigure<JwtBearerOptions>(JwtBearerDefaults.AuthenticationScheme, options =>
{
    options.TokenValidationParameters = new TokenValidationParameters
    {
        IssuerSigningKey         = TokenTestBuilder.SecurityKey,
        ValidIssuer              = TokenTestBuilder.Issuer,
        ValidAudience            = "{audience-client-id}",
        ValidateIssuerSigningKey = true,
        ValidateIssuer           = true,
        ValidateAudience         = true,
        ValidateLifetime         = true
    };
});
```

### TestContextFixture

Fixture de xUnit que combina el factory + cliente HTTP + token preconfigurado.
Implementar `IDisposable` para liberar el factory correctamente al finalizar cada test class.

```csharp
public class TestContextFixture : IDisposable
{
    public HttpClient Client { get; }

    private readonly WebApplicationTestFactory _factory;

    public TestContextFixture()
    {
        _factory = new WebApplicationTestFactory();
        Client   = _factory.CreateClient();
        Client.DefaultRequestHeaders.Authorization =
            new AuthenticationHeaderValue("Bearer", TokenTestBuilder.ObtenerToken());
    }

    public void Dispose()
    {
        Client.Dispose();
        _factory.Dispose();
    }
}
```

---

## Checklist

- [ ] DB isolated with `InMemoryDatabaseRoot` and unique GUID per factory instance
- [ ] All EF Core descriptors removed before registering in-memory DB
- [ ] External HTTP APIs replaced with stubs or WireMock
- [ ] Message broker (`IConnection`, etc.) replaced with a stub, never real credentials
- [ ] Seed data in `DataProviderMockAsync` covers all required catalogs
- [ ] JWT auth configurado con `PostConfigure<JwtBearerOptions>` para aceptar tokens del `TokenTestBuilder`
- [ ] `TestContextFixture` implementa `IDisposable` y hace `Dispose()` del factory y el cliente
- [ ] Environment set to `"Testing"` via `builder.UseEnvironment("Testing")`
