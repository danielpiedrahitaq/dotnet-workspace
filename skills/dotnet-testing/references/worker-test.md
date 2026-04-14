# Referencia: Pruebas de Workers/Mediadores (/worker-test)

Estas pruebas validan handlers de mensajes (Wolverine) o workers de background service que
procesan comandos y modifican estado en base de datos. A diferencia de los integration tests de
API, aquí no hay HTTP — se invoca directamente el message bus.

## Contenido

- [Estructura de carpetas](#estructura-de-carpetas)
- [Archivo .csproj](#archivo-csproj)
- [IntegrationTestBuilder.cs](#integrationtestbuildercs)
- [TestContextFixture.cs](#testcontextfixturecc)
- [TestMediatorBase.cs](#testmediatorbasecs)
- [DataProvider.cs](#dataprovidercs)
- [Clase de test](#clase-de-test)
- [Nota importante: scopes y cache de EF](#nota-importante-scopes-y-cache-de-ef)
- [appsettings.json mínimo para tests](#appsettingsjson-mínimo-para-tests)

---

## Estructura de carpetas

```
[App].Workers.Tests/
├── DataBuilder/
│   └── DataProvider.cs          ← datos de seed (estático, async)
├── [Feature]Tests.cs            ← clase de test principal
├── TestContextFixture.cs        ← levanta/detiene el IHost (IAsyncLifetime)
├── TestMediatorBase.cs          ← expone el Bus (IMessageBus de Wolverine)
├── IntegrationTestBuilder.cs    ← construye el IHost con InMemory DB
└── [App].Workers.Tests.csproj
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
    <PackageReference Include="Microsoft.EntityFrameworkCore.InMemory" Version="10.0.3" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="18.3.0" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.5">
      <IncludeAssets>runtime; build; native; contentfiles; analyzers; buildtransitive</IncludeAssets>
      <PrivateAssets>all</PrivateAssets>
    </PackageReference>
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\[App].Application\[App].Application.csproj" />
    <ProjectReference Include="..\[App].Infrastructure\[App].Infrastructure.csproj" />
  </ItemGroup>
</Project>
```

---

## IntegrationTestBuilder.cs

A diferencia de los API tests, este builder es una clase estática que retorna un `IHost` completo
(no hereda de `WebApplicationFactory`). Usa Wolverine para el message bus.

```csharp
using System.Reflection;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using Wolverine;

namespace [App].Workers.Tests;

static class IntegrationTestBuilder
{
    // Instancia compartida de InMemory DB — todos los tests del fixture usan la misma
    private static readonly InMemoryDatabaseRoot _rootDb = new();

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
            .ConfigureAppConfiguration((ctx, config) =>
            {
                config
                    .SetBasePath(Directory.GetCurrentDirectory())
                    .AddJsonFile("appsettings.json", optional: false)
                    .AddEnvironmentVariables();
            })
            .ConfigureServices((ctx, services) =>
            {
                // Cargar dependencias del worker (extension method del proyecto)
                services.LoadDependenciesWorker(ctx.Configuration);

                // Reemplazar DbContext real por InMemory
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
                    options.UseInMemoryDatabase("Testing-Workers", _rootDb),
                    ServiceLifetime.Transient);
            });

        return builder.Build();
    }

    public static async Task SeedDatabase(IServiceProvider services)
    {
        using var scope = services.CreateAsyncScope();
        var context = scope.ServiceProvider.GetRequiredService<[DbContext]>();

        // Agregar entidades de seed directamente al DbContext
        context.Set<[Entidad]>().AddRange(await DataProvider.Get[Entidades]Async());
        // context.Set<[OtraEntidad]>().AddRange(await DataProvider.Get[OtrasEntidades]Async());

        await context.SaveChangesAsync();
    }
}
```

---

## TestContextFixture.cs

Implementa `IAsyncLifetime` para que xUnit levante y detenga el `IHost` correctamente.
El seed se hace **después** de `StartAsync` para que Wolverine ya esté activo.

```csharp
using Microsoft.Extensions.Hosting;

namespace [App].Workers.Tests;

public class TestContextFixture : IAsyncLifetime
{
    public IHost ClientHost { get; private set; }

    public TestContextFixture()
    {
        ClientHost = IntegrationTestBuilder.HostBuilder();
    }

    public async Task InitializeAsync()
    {
        // Primero levantar el host (Wolverine necesita estar activo)
        await ClientHost.StartAsync();
        // Luego hacer el seed de datos
        await IntegrationTestBuilder.SeedDatabase(ClientHost.Services);
    }

    public async Task DisposeAsync()
    {
        await ClientHost.StopAsync();
        ClientHost.Dispose();
    }
}
```

---

## TestMediatorBase.cs

Clase base que expone el `IMessageBus` de Wolverine. Todos los tests heredan de esta clase.

```csharp
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Wolverine;

namespace [App].Workers.Tests;

public abstract class TestMediatorBase
{
    protected IMessageBus? Bus { get; }

    protected TestMediatorBase(IHost host)
    {
        Bus = host.Services.GetService<IMessageBus>();
    }
}
```

---

## DataProvider.cs

```csharp
namespace [App].Workers.Tests.DataBuilder;

public static class DataProvider
{
    public static async Task<List<[Entidad]>> Get[Entidades]Async()
    {
        return await Task.FromResult(new List<[Entidad]>
        {
            new [Entidad]
            {
                Id = "ID-001",
                [Campo1] = "[valor-realista]",
                [Estado] = "A",           // estado activo que el worker debe cambiar
                [Activa] = 1,
                [FechaFin] = DateTime.Now.Date.AddDays(-1), // ya vencida → debe procesarse
                [HoraInicio] = new TimeSpan(8, 0, 0),
                [HoraFin] = new TimeSpan(18, 0, 0)
            },
            new [Entidad]
            {
                Id = "ID-002",
                [Campo1] = "[otro-valor]",
                [Estado] = "A",
                [Activa] = 1,
                [FechaFin] = DateTime.Now.Date.AddDays(5), // vigente → NO debe procesarse
                [HoraInicio] = new TimeSpan(8, 0, 0),
                [HoraFin] = new TimeSpan(18, 0, 0)
            }
        });
    }
}
```

---

## Clase de test

```csharp
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;

namespace [App].Workers.Tests;

public class [Feature]Tests : TestMediatorBase, IClassFixture<TestContextFixture>
{
    private readonly IHost _host;

    public [Feature]Tests(TestContextFixture fixture) : base(fixture.ClientHost)
    {
        _host = fixture.ClientHost;
    }

    [Fact]
    public async Task Procesar[Entidad]Vencida_CumpleCondicion_ActualizaEstado()
    {
        // Arrange
        using var scope = _host.Services.CreateAsyncScope();
        var repository = scope.ServiceProvider.GetRequiredService<I[Repositorio]<[Entidad]>>();

        var idObjetivo = "ID-001"; // debe ser procesada (vencida)
        var fecha = DateTime.Now;
        var fechaFullTime = new DateTime(fecha.Year, fecha.Month, fecha.Day, 23, 0, 0, DateTimeKind.Local);

        // Capturar estado ANTES
        var antes = (await repository.GetAsync(e => e.Id == idObjetivo)).First();

        // Act — ejecutar el comando a través de Wolverine
        var command = new [Command](fechaFullTime);
        await Bus!.InvokeAsync(command);

        // Capturar estado DESPUÉS (nuevo scope para evitar cache de EF)
        using var scope2 = _host.Services.CreateAsyncScope();
        var repository2 = scope2.ServiceProvider.GetRequiredService<I[Repositorio]<[Entidad]>>();
        var despues = (await repository2.GetAsync(e => e.Id == idObjetivo)).First();

        // Assert
        Assert.NotNull(despues);
        Assert.NotEqual(antes.[Estado], despues.[Estado]);   // el estado cambió
        Assert.NotEqual(antes.[Activa], despues.[Activa]);   // el campo activa cambió
    }

    [Fact]
    public async Task Procesar[Entidad]Vigente_NoCumpleCondicion_NoActualizaEstado()
    {
        // Arrange
        using var scope = _host.Services.CreateAsyncScope();
        var repository = scope.ServiceProvider.GetRequiredService<I[Repositorio]<[Entidad]>>();

        var idObjetivo = "ID-002"; // vigente → NO debe ser procesada
        var fecha = DateTime.Now;
        var fechaFullTime = new DateTime(fecha.Year, fecha.Month, fecha.Day, 23, 0, 0, DateTimeKind.Local);

        var antes = (await repository.GetAsync(e => e.Id == idObjetivo)).First();

        // Act
        var command = new [Command](fechaFullTime);
        await Bus!.InvokeAsync(command);

        // Assert — el estado NO debe haber cambiado
        using var scope2 = _host.Services.CreateAsyncScope();
        var repository2 = scope2.ServiceProvider.GetRequiredService<I[Repositorio]<[Entidad]>>();
        var despues = (await repository2.GetAsync(e => e.Id == idObjetivo)).First();

        Assert.NotNull(despues);
        Assert.Equal(antes.[Estado], despues.[Estado]);
        Assert.Equal(antes.[Activa], despues.[Activa]);
    }

    [Fact]
    public async Task Procesar_SinEntidadesQueCalifiquen_NoLanzaExcepcion()
    {
        // Arrange — fecha pasada donde nada califica
        var fechaPassada = new DateTime(2020, 1, 1, 23, 0, 0, DateTimeKind.Local);
        var command = new [Command](fechaPassada);

        // Act & Assert — solo verificamos que no lanza excepción
        var ex = await Record.ExceptionAsync(() => Bus!.InvokeAsync(command));
        Assert.Null(ex);
    }
}
```

---

## Nota importante: scopes y cache de EF

Cuando consultas el estado antes y después de ejecutar un comando, **usa scopes separados**:

```csharp
// ✅ Correcto — dos scopes distintos para evitar que EF retorne datos cacheados
using var scopeAntes = _host.Services.CreateAsyncScope();
var repAntes = scopeAntes.ServiceProvider.GetRequiredService<I[Repositorio]<[Entidad]>>();
var antes = await repAntes.GetAsync(e => e.Id == id);

await Bus!.InvokeAsync(command); // el bus usa su propio scope interno

using var scopeDespues = _host.Services.CreateAsyncScope();
var repDespues = scopeDespues.ServiceProvider.GetRequiredService<I[Repositorio]<[Entidad]>>();
var despues = await repDespues.GetAsync(e => e.Id == id);

// ❌ Incorrecto — reusar el mismo repositorio puede retornar datos cacheados
```

## appsettings.json mínimo para tests

Si el worker requiere configuración, crear un `appsettings.json` en el proyecto de test:

```json
{
  "ConnectionStrings": {
    "DefaultConnection": "Server=test;Database=test;" // sobreescrito por InMemory en el builder
  },
  "Logging": {
    "LogLevel": {
      "Default": "Warning",
      "Microsoft.EntityFrameworkCore": "Warning"
    }
  }
}
```
