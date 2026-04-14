# Referencia: Pruebas de Integración API (/integration-test)

## Contenido

- [Estructura de carpetas](#estructura-de-carpetas)
- [Archivo .csproj](#archivo-csproj)
- [IntegrationTestBuilder.cs](#integrationtestbuildercs)
- [TestContextFixture.cs](#testcontextfixturecc)
- [TokenTestBuilder.cs](#tokentestbuildercs)
- [DataProvider.cs](#dataprovidercs)
- [Builder para Command/Request](#builder-para-commandrequest)
- [Clase de test](#clase-de-test)
- [Uso de WireMock (solo si hay APIs externas)](#uso-de-wiremock-solo-si-hay-apis-externas)

> **Antes de generar el IntegrationTestBuilder**, determina si el proyecto usa infraestructura
> adicional (Redis, RabbitMQ, SQL Server nativo). Si es así, el builder necesita reemplazar esas
> dependencias usando **Testcontainers**. Lee `references/infrastructure-config.md` para los
> patrones detallados de cada servicio.

---

## Estructura de carpetas

```
[App].Api.Tests/
├── [Feature]/
│   ├── [Feature]ControllerTests.cs
│   └── Insert[Entidad]CommandBuilder.cs   ← builder para el request body
├── DataProvider/
│   └── DataProvider.cs                    ← datos de seed (estático, async)
├── TestContextFixture.cs                  ← crea y expone el HttpClient
├── IntegrationTestBuilder.cs              ← configura el host de test
├── TokenTestBuilder.cs                    ← genera JWT para autenticación
└── [App].Api.Tests.csproj
```

## Archivo .csproj

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <IsPackable>false</IsPackable>
    <IsTestProject>true</IsTestProject>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="coverlet.collector" Version="8.0.0">
      <IncludeAssets>runtime; build; native; contentfiles; analyzers; buildtransitive</IncludeAssets>
      <PrivateAssets>all</PrivateAssets>
    </PackageReference>
    <PackageReference Include="Microsoft.AspNetCore.Mvc.Testing" Version="10.0.3" />
    <PackageReference Include="Microsoft.EntityFrameworkCore.InMemory" Version="10.0.3" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="18.3.0" />

    <!-- Si hay APIs HTTP externas: -->
    <!-- <PackageReference Include="WireMock.Net" Version="1.6.6" /> -->

    <!-- Si el proyecto usa RabbitMQ / IConnection: -->
    <!-- <PackageReference Include="Testcontainers" Version="3.7.0" /> -->
    <!-- <PackageReference Include="Testcontainers.RabbitMq" Version="3.7.0" /> -->
    <!-- <PackageReference Include="RabbitMQ.Client" Version="13.2.0" /> -->

    <!-- Si el proyecto usa Redis / IDistributedCache: -->
    <!-- <PackageReference Include="Testcontainers.Redis" Version="3.7.0" /> -->
    <!-- <PackageReference Include="StackExchange.Redis" Version="2.7.0" /> -->

    <!-- Si hay SQL nativo o stored procs (NO usar InMemory en ese caso): -->
    <!-- <PackageReference Include="Testcontainers.MsSql" Version="3.7.0" /> -->

    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.5">
      <IncludeAssets>runtime; build; native; contentfiles; analyzers; buildtransitive</IncludeAssets>
      <PrivateAssets>all</PrivateAssets>
    </PackageReference>
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\[App].Api\[App].Api.csproj" />
  </ItemGroup>
</Project>
```

---

## IntegrationTestBuilder.cs

El corazón de los tests de integración. Hereda de `WebApplicationFactory<Program>` y reemplaza
servicios reales de infraestructura de forma controlada.

Hay dos variantes según lo que detectes en el proyecto:

### Variante A — Sin infraestructura extra (solo BD)

Usar cuando el proyecto **no** tiene Redis, RabbitMQ, ni SQL nativo.

```csharp
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;

namespace [App].Api.Tests;

class IntegrationTestBuilder : WebApplicationFactory<Program>
{
    private readonly Guid _id = Guid.NewGuid();

    protected override IHost CreateHost(IHostBuilder builder)
    {
        builder.UseEnvironment("Testing");

        builder.ConfigureServices(services =>
        {
            // 1. Remover DbContext real y reemplazar con InMemory
            services.RemoveAll(typeof(DbContextOptions<[DbContext]>));

            var efDescriptors = services.Where(d =>
            {
                var svcAsm = d.ServiceType.Assembly.GetName().Name ?? "";
                var implAsm = d.ImplementationType?.Assembly.GetName().Name ?? "";
                return svcAsm.Contains("EntityFrameworkCore") ||
                       implAsm.Contains("EntityFrameworkCore");
            }).ToList();
            foreach (var d in efDescriptors) services.Remove(d);

            services.AddDbContext<[DbContext]>(options =>
                options.UseInMemoryDatabase($"Testing-{_id}"),
                ServiceLifetime.Transient);

            // 2. Si hay APIs HTTP externas, simularlas con WireMock (no crear stubs manuales):
            // var wireMock = WireMockServer.Start();
            // builder.ConfigureAppConfiguration(cfg =>
            //     cfg.AddInMemoryCollection(new[]
            //     {
            //         new KeyValuePair<string, string>("[Config:ApiUrl]", wireMock.Urls[0])
            //     }));
            // services.AddSingleton(wireMock);
        });

        var host = base.CreateHost(builder);
        SeedDatabase(host.Services).GetAwaiter().GetResult();
        return host;
    }

    private static async Task SeedDatabase(IServiceProvider services)
    {
        using var scope = services.CreateAsyncScope();
        await AddEntitiesAsync(scope.ServiceProvider, await DataProvider.Get[Entidades]Async());
    }

    private static async Task AddEntitiesAsync<TEntity>(IServiceProvider sp, IEnumerable<TEntity> entities)
        where TEntity : class
    {
        var context = sp.GetRequiredService<[DbContext]>();
        context.Set<TEntity>().AddRange(entities);
        await context.SaveChangesAsync();
    }
}
```

---

### Variante B — Con infraestructura (Redis, RabbitMQ, SQL nativo)

Usar cuando el proyecto detecta `IDistributedCache` (Redis), `IConnection` (RabbitMQ) o
repositorios con SQL nativo. Los contenedores se arrancan una vez y se limpian al finalizar.
Lee `references/infrastructure-config.md` para los métodos `Configure*WithTestcontainer`.

```csharp
using DotNet.Testcontainers.Builders;
using DotNet.Testcontainers.Containers;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using RabbitMQ.Client;
using StackExchange.Redis;

namespace [App].Api.Tests;

class IntegrationTestBuilder : WebApplicationFactory<Program>, IAsyncLifetime
{
    private readonly Guid _id = Guid.NewGuid();

    // ── Contenedores Testcontainers ───────────────────────────────────────────
    // Incluir solo los que necesites según el proyecto:

    // private IContainer? _redisContainer;
    // private IContainer? _rabbitMQContainer;
    // private IContainer? _sqlServerContainer;  // usar si hay SQL nativo / stored procs

    public async Task InitializeAsync()
    {
        // Arrancar todos los contenedores antes de que el host levante
        // await _redisContainer!.StartAsync();
        // await _rabbitMQContainer!.StartAsync();
    }

    public async Task DisposeAsync()
    {
        // Detener y limpiar al finalizar los tests
        // if (_redisContainer != null) await _redisContainer.StopAsync();
        // if (_rabbitMQContainer != null) await _rabbitMQContainer.StopAsync();
        await base.DisposeAsync();
    }

    protected override IHost CreateHost(IHostBuilder builder)
    {
        builder.UseEnvironment("Testing");

        builder.ConfigureServices(services =>
        {
            // ── Base de datos ─────────────────────────────────────────────────
            // OPCIÓN A: InMemory (solo si no hay SQL nativo)
            services.RemoveAll(typeof(DbContextOptions<[DbContext]>));
            var efDescriptors = services.Where(d =>
            {
                var svcAsm = d.ServiceType.Assembly.GetName().Name ?? "";
                var implAsm = d.ImplementationType?.Assembly.GetName().Name ?? "";
                return svcAsm.Contains("EntityFrameworkCore") ||
                       implAsm.Contains("EntityFrameworkCore");
            }).ToList();
            foreach (var d in efDescriptors) services.Remove(d);
            services.AddDbContext<[DbContext]>(options =>
                options.UseInMemoryDatabase($"Testing-{_id}"),
                ServiceLifetime.Transient);

            // OPCIÓN B: SQL Server real (si hay SQL nativo / stored procs)
            // Descomentar y comentar OPCIÓN A si el repo usa SqlQuery/ExecuteSql:
            // var connStr = _sqlServerContainer!.GetConnectionString();
            // services.AddDbContext<[DbContext]>(options =>
            //     options.UseSqlServer(connStr), ServiceLifetime.Transient);

            // ── Redis ─────────────────────────────────────────────────────────
            // Descomentar si el proyecto usa IDistributedCache (Redis):
            // var redisDescriptors = services
            //     .Where(d => d.ServiceType == typeof(IDistributedCache))
            //     .ToList();
            // foreach (var d in redisDescriptors) services.Remove(d);
            //
            // services.AddStackExchangeRedisCache(options =>
            // {
            //     options.Configuration =
            //         $"{_redisContainer!.Hostname}:{_redisContainer.GetMappedPublicPort(6379)}";
            //     options.InstanceName = "test_";
            // });

            // ── RabbitMQ ──────────────────────────────────────────────────────
            // Descomentar si el proyecto usa IConnection (RabbitMQ):
            // var brokerDescriptors = services
            //     .Where(d => d.ServiceType == typeof(IConnection))
            //     .ToList();
            // foreach (var d in brokerDescriptors) services.Remove(d);
            //
            // services.AddSingleton<IConnection>(_ =>
            // {
            //     var factory = new ConnectionFactory
            //     {
            //         HostName = _rabbitMQContainer!.Hostname,
            //         Port     = _rabbitMQContainer.GetMappedPublicPort(5672),
            //         UserName = "guest",
            //         Password = "guest",
            //         AutomaticRecoveryEnabled = true
            //     };
            //     return factory.CreateConnectionAsync("TestConnection").GetAwaiter().GetResult();
            // });

            // ── APIs HTTP externas ─────────────────────────────────────────────
            // Descomentar si hay IHttpClientFactory apuntando a servicios externos:
            // var wireMock = WireMockServer.Start();
            // builder.ConfigureAppConfiguration(cfg =>
            //     cfg.AddInMemoryCollection(new[]
            //     {
            //         new KeyValuePair<string, string>("[Config:ApiUrl]", wireMock.Urls[0])
            //     }));
            // services.AddSingleton(wireMock);
        });

        var host = base.CreateHost(builder);
        SeedDatabase(host.Services).GetAwaiter().GetResult();
        return host;
    }

    private static async Task SeedDatabase(IServiceProvider services)
    {
        using var scope = services.CreateAsyncScope();
        await AddEntitiesAsync(scope.ServiceProvider, await DataProvider.Get[Entidades]Async());
    }

    private static async Task AddEntitiesAsync<TEntity>(IServiceProvider sp, IEnumerable<TEntity> entities)
        where TEntity : class
    {
        var context = sp.GetRequiredService<[DbContext]>();
        context.Set<TEntity>().AddRange(entities);
        await context.SaveChangesAsync();
    }
}
```

> **Cómo inicializar los contenedores** en `InitializeAsync`:
>
> ```csharp
> _redisContainer = new ContainerBuilder()
>     .WithImage("redis:7-alpine")
>     .WithPortBinding(6379, assignRandomHostPort: true)
>     .Build();
>
> _rabbitMQContainer = new ContainerBuilder()
>     .WithImage("rabbitmq:4-management-alpine")
>     .WithPortBinding(5672, assignRandomHostPort: true)
>     .WithEnvironment("RABBITMQ_DEFAULT_USER", "guest")
>     .WithEnvironment("RABBITMQ_DEFAULT_PASS", "guest")
>     .Build();
> ```
>
> Usar **puertos aleatorios** (`assignRandomHostPort: true`) evita conflictos cuando corren varios
> tests en paralelo en CI/CD.

---

## TestContextFixture.cs

Crea el `HttpClient` con autenticación ya configurada. xUnit lo reusa entre todos los tests de la
misma clase gracias a `IClassFixture<T>`.

Hay dos variantes según la estrategia de autenticación elegida (ver `authentication-strategy.md`):

### Con TokenTestBuilder (JWT generado en test)

```csharp
using System.Net.Http.Headers;

namespace [App].Api.Tests;

public class TestContextFixture : IAsyncLifetime
{
    private readonly IntegrationTestBuilder _builder;
    public HttpClient Client { get; private set; } = default!;

    public TestContextFixture()
    {
        _builder = new IntegrationTestBuilder();
    }

    public async Task InitializeAsync()
    {
        // Si IntegrationTestBuilder usa Testcontainers, InitializeAsync los arranca
        await _builder.InitializeAsync();
        Client = _builder.CreateClient();
        Client.DefaultRequestHeaders.Authorization =
            new AuthenticationHeaderValue("Bearer", TokenTestBuilder.ObtenerToken());
    }

    public async Task DisposeAsync()
    {
        await _builder.DisposeAsync();
        Client.Dispose();
    }
}
```

### Con AuthHandler custom existente

Si el proyecto ya tiene un `CustomAuthHandlerTest` activo en el ambiente "Testing",
el builder lo activará automáticamente y el cliente puede omitir el header manual:

```csharp
public class TestContextFixture : IAsyncLifetime
{
    private readonly IntegrationTestBuilder _builder;
    public HttpClient Client { get; private set; } = default!;

    public TestContextFixture()
    {
        _builder = new IntegrationTestBuilder();
    }

    public async Task InitializeAsync()
    {
        await _builder.InitializeAsync();
        Client = _builder.CreateClient();
        // El auth handler custom se activa por ambiente "Testing" — no se necesita header manual
    }

    public async Task DisposeAsync()
    {
        await _builder.DisposeAsync();
        Client.Dispose();
    }
}
```

---

## TokenTestBuilder.cs

Genera JWT firmados para autenticar requests. La clave se genera aleatoriamente por sesión de test.
El `Program.cs` del proyecto bajo prueba debe aceptar esta clave cuando el ambiente es "Testing".

```csharp
using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using System.Security.Cryptography;
using Microsoft.IdentityModel.Tokens;

namespace [App].Api.Tests;

public static class TokenTestBuilder
{
    public static string Issuer { get; } = Guid.NewGuid().ToString();
    public static SecurityKey SecurityKey { get; }
    public static SigningCredentials SigningCredentials { get; }

    private static readonly JwtSecurityTokenHandler s_tokenHandler = new();
    private static readonly byte[] s_key = new byte[32];

    static TokenTestBuilder()
    {
        RandomNumberGenerator.Create().GetBytes(s_key);
        SecurityKey = new SymmetricSecurityKey(s_key) { KeyId = Guid.NewGuid().ToString() };
        SigningCredentials = new SigningCredentials(SecurityKey, SecurityAlgorithms.HmacSha256);
    }

    public static string ObtenerToken()
    {
        var claims = new List<Claim>
        {
            new("sub", Guid.NewGuid().ToString()),
            new("given_name", "Usuario Test"),
            new("roles", "[RolRequerido]"),                // ajustar al rol que usa la API
            new("extension_authorization_groups", "[Permiso]") // ajustar si aplica
        };

        return s_tokenHandler.WriteToken(new JwtSecurityToken(
            issuer: Issuer,
            audience: "[ClientId]",           // ajustar al audience configurado en la API
            claims: claims,
            notBefore: null,
            expires: DateTime.UtcNow.AddMinutes(20),
            signingCredentials: SigningCredentials));
    }
}
```

**En Program.cs del proyecto bajo prueba**, agregar esto para que acepte el token de test:

```csharp
// Después de builder.Build() o en la configuración de JWT:
if (app.Environment.IsEnvironment("Testing"))
{
    app.Services.PostConfigure<JwtBearerOptions>(JwtBearerDefaults.AuthenticationScheme, options =>
    {
        options.TokenValidationParameters.IssuerSigningKey = TokenTestBuilder.SecurityKey;
        options.TokenValidationParameters.ValidIssuer = TokenTestBuilder.Issuer;
        options.TokenValidationParameters.ValidateAudience = false;
    });
}
```

---

## DataProvider.cs

```csharp
namespace [App].Api.Tests.DataProvider;

public static class DataProvider
{
    public static async Task<List<[Entidad]>> Get[Entidades]Async()
    {
        return await Task.FromResult(new List<[Entidad]>
        {
            new [Entidad]
            {
                Id = "[id-realista-001]",
                [Campo1] = "[valor realista]",
                [Campo2] = [valorNumerico],
                [FechaCreacion] = new DateTime(2024, 1, 15),
                [Estado] = "A"
            },
            new [Entidad]
            {
                Id = "[id-realista-002]",
                [Campo1] = "[otro valor realista]",
                [Campo2] = [otroValor],
                [FechaCreacion] = new DateTime(2024, 2, 20),
                [Estado] = "I"         // un registro inactivo para casos borde
            }
        });
    }
}
```

---

## Builder para Command/Request

```csharp
namespace [App].Api.Tests.[Feature];

public class Insert[Entidad]CommandBuilder
{
    private readonly Insert[Entidad]Command _command;

    // El constructor establece valores por defecto VÁLIDOS para que el test pase validación
    public Insert[Entidad]CommandBuilder()
    {
        _command = new Insert[Entidad]Command
        {
            Id = Guid.NewGuid().ToString(),
            [Campo1] = "[valor-valido-por-defecto]",
            [Campo2] = [valorNumerico],
            [FechaInicio] = DateTime.UtcNow.Date,
            [FechaFin] = DateTime.UtcNow.Date.AddDays(10),
            [Estado] = "A"
        };
    }

    public Insert[Entidad]CommandBuilder WithId(string id)
    {
        _command.Id = id;
        return this;
    }

    public Insert[Entidad]CommandBuilder With[Campo1](string valor)
    {
        _command.[Campo1] = valor;
        return this;
    }

    public Insert[Entidad]CommandBuilder With[FechaInicio](DateTime fecha)
    {
        _command.[FechaInicio] = fecha;
        return this;
    }

    public Insert[Entidad]Command Build() => _command;
}
```

---

## Clase de test

```csharp
using System.Net;
using System.Net.Mime;
using System.Text;
using System.Text.Json;

namespace [App].Api.Tests.[Feature];

public class [Feature]ControllerTests : IClassFixture<TestContextFixture>
{
    private readonly HttpClient _client;
    private static readonly JsonSerializerOptions _jsonOptions =
        new() { PropertyNameCaseInsensitive = true };

    public [Feature]ControllerTests(TestContextFixture fixture)
    {
        _client = fixture.Client;
    }

    [Fact]
    public async Task Obtener[Entidad]_IdExistente_RetornaOk()
    {
        // Arrange
        var id = "[id-que-existe-en-seed]";

        // Act
        var response = await _client.GetAsync($"api/[ruta]/{id}");

        // Assert
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        var result = JsonSerializer.Deserialize<[ResponseDto]>(
            await response.Content.ReadAsStringAsync(), _jsonOptions);
        Assert.NotNull(result);
        Assert.Equal(id, result.Id);
    }

    [Fact]
    public async Task Crear[Entidad]_DatosValidos_RetornaCreated()
    {
        // Arrange
        var command = new Insert[Entidad]CommandBuilder()
            .WithId(Guid.NewGuid().ToString())
            .With[Campo1]("[valor-valido]")
            .Build();

        var content = CreateJsonContent(command);

        // Act
        var response = await _client.PostAsync("api/[ruta]", content);

        // Assert
        Assert.Equal(HttpStatusCode.OK, response.StatusCode); // o Created si retorna 201
        var created = await Consultar[Entidad](command.Id);
        Assert.Equal(command.[Campo1], created.[Campo1]);
    }

    [Fact]
    public async Task Crear[Entidad]_DatosInvalidos_RetornaBadRequest()
    {
        // Arrange - comando vacío que fallará las validaciones
        var content = CreateJsonContent(new { });

        // Act
        var response = await _client.PostAsync("api/[ruta]", content);

        // Assert
        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
    }

    [Fact]
    public async Task Obtener[Entidad]_IdNoExistente_RetornaNotFound()
    {
        // Act
        var response = await _client.GetAsync("api/[ruta]/ID-QUE-NO-EXISTE");

        // Assert
        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
    }

    // ── Helpers privados ─────────────────────────────────────────────────────

    private static StringContent CreateJsonContent(object obj) =>
        new(JsonSerializer.Serialize(obj), Encoding.UTF8, MediaTypeNames.Application.Json);

    private async Task<[ResponseDto]> Consultar[Entidad](string id)
    {
        var response = await _client.GetAsync($"api/[ruta]/{id}");
        response.EnsureSuccessStatusCode();
        return JsonSerializer.Deserialize<[ResponseDto]>(
            await response.Content.ReadAsStringAsync(), _jsonOptions)!;
    }
}
```

---

## Uso de WireMock (solo si hay APIs externas)

Si el proyecto llama a APIs externas via `HttpClient`, configura WireMock en `IntegrationTestBuilder`:

- Usa `WireMock.Net` como unica estrategia para dependencias HTTP externas en integration tests.
- No crees stubs HTTP manuales ni wrappers fake para este caso.

```csharp
// En IntegrationTestBuilder.ConfigureServices:
var wireMock = WireMockServer.Start();

builder.ConfigureAppConfiguration(cfg =>
    cfg.AddInMemoryCollection(new[]
    {
        new KeyValuePair<string, string>("ApiExterna:Url", wireMock.Urls[0] + "/base-path")
    }));

services.AddSingleton(wireMock);
```

En el test, configura la respuesta esperada:

```csharp
// Obtener WireMock desde el fixture o con campo en TestContextFixture
_wireMock.Given(Request.Create().WithPath("/base-path/endpoint"))
    .RespondWith(Response.Create()
        .WithBody(JsonSerializer.Serialize(new { campo = "valor" }))
        .WithStatusCode(HttpStatusCode.OK));

// Simular error:
_wireMock.Given(Request.Create().WithPath("/base-path/endpoint"))
    .RespondWith(Response.Create().WithStatusCode(HttpStatusCode.InternalServerError));
```
