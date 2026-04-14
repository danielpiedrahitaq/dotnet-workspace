# Referencia: Configuración de Infraestructura en IntegrationTestBuilder

**Importante**: Esto NO es crear tests para la infraestructura.
Es reemplazar dependencias reales con versiones de testing en el contenedor DI.

---

## Visión general

En integration tests, necesitas que Redis, RabbitMQ, Key Vault, etc. estén disponibles pero
**sin tocar los servicios reales**. Hay tres opciones:

| Opción | Realismo | Velocidad | Requisitos |
|---|---|---|---|
| **Testcontainers** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | Docker instalado |
| **Servicios externos** | ⭐⭐⭐⭐ | ⭐⭐ | Internet + credenciales |
| **Fakes/Mocks** | ⭐⭐ | ⭐⭐⭐⭐ | Ninguno |

---

## Patrón base: Extensión Helper

Crear una extensión reutilizable en el proyecto de tests:

```csharp
public static class TestInfrastructureExtensions
{
    public static IServiceCollection ConfigureTestInfrastructure(
        this IServiceCollection services,
        TestInfrastructureMode mode = TestInfrastructureMode.Testcontainers)
    {
        switch (mode)
        {
            case TestInfrastructureMode.Testcontainers:
                ConfigureWithTestcontainers(services);
                break;
            case TestInfrastructureMode.External:
                ConfigureWithExternalServices(services);
                break;
            case TestInfrastructureMode.Fakes:
                ConfigureWithFakes(services);
                break;
        }
        return services;
    }

    private static void ConfigureWithTestcontainers(IServiceCollection services)
    {
        // Implementación con Testcontainers
    }

    private static void ConfigureWithExternalServices(IServiceCollection services)
    {
        // Implementación con servicios externos
    }

    private static void ConfigureWithFakes(IServiceCollection services)
    {
        // Implementación con fakes
    }
}

public enum TestInfrastructureMode
{
    Testcontainers,   // Recomendado
    External,         // Fallback
    Fakes             // Solo si es necesario
}
```

**En IntegrationTestBuilder**:
```csharp
builder.ConfigureServices((context, services) =>
{
    services.ConfigureTestInfrastructure(TestInfrastructureMode.Testcontainers);
});
```

---

## Opción 1: Testcontainers (Recomendado)

Levanta contenedores Docker reales durante los tests. Son efímeros — se crean al inicio y se destruyen al final.

### RabbitMQ

```csharp
private IContainer? _rabbitMQContainer;

private void ConfigureRabbitMQForTesting(IServiceCollection services)
{
    // Crear contenedor RabbitMQ
    _rabbitMQContainer = new ContainerBuilder()
        .WithImage("rabbitmq:4-management-alpine")
        .WithPortBinding(5672, 5672)           // AMQP
        .WithPortBinding(15672, 15672)         // Management UI
        .WithEnvironment("RABBITMQ_DEFAULT_USER", "guest")
        .WithEnvironment("RABBITMQ_DEFAULT_PASS", "guest")
        .Build();

    _rabbitMQContainer.StartAsync().Wait();

    // Obtener puerto dinámico
    var hostname = _rabbitMQContainer.Hostname;
    var port = _rabbitMQContainer.GetMappedPublicPort(5672);

    // Remover servicio existente
    var descriptor = services.FirstOrDefault(d => 
        d.ServiceType == typeof(IConnection));
    if (descriptor != null)
        services.Remove(descriptor);

    // Registrar factory para testing
    services.AddSingleton<IConnection>(provider =>
    {
        var factory = new ConnectionFactory
        {
            HostName = hostname,
            Port = port,
            UserName = "guest",
            Password = "guest",
            AutomaticRecoveryEnabled = true,
            RequestedConnectionTimeout = TimeSpan.FromSeconds(5),
            RequestedHeartbeat = TimeSpan.FromSeconds(10)
        };

        try
        {
            var connection = factory.CreateConnectionAsync("TestConnection");
            connection.Wait(TimeSpan.FromSeconds(10));
            return connection.Result;
        }
        catch (Exception ex)
        {
            throw new InvalidOperationException(
                "No se pudo conectar a RabbitMQ en test. Verifica que Docker esté disponible.",
                ex);
        }
    });
}
```

### Redis

```csharp
private IContainer? _redisContainer;

private void ConfigureRedisForTesting(IServiceCollection services)
{
    _redisContainer = new ContainerBuilder()
        .WithImage("redis:7-alpine")
        .WithPortBinding(6379, 6379)
        .Build();

    _redisContainer.StartAsync().Wait();

    var hostname = _redisContainer.Hostname;
    var port = _redisContainer.GetMappedPublicPort(6379);

    // Remover servicio existente
    var descriptor = services.FirstOrDefault(d => 
        d.ServiceType == typeof(IDistributedCache));
    if (descriptor != null)
        services.Remove(descriptor);

    // Registrar caché para testing
    services.AddStackExchangeRedisCache(options =>
    {
        options.Configuration = $"{hostname}:{port}";
        options.InstanceName = "test_";
    });
}
```

### SQL Server (para SQL nativo / stored procs)

```csharp
private IContainer? _sqlServerContainer;

private void ConfigureSqlServerForTesting(IServiceCollection services)
{
    _sqlServerContainer = new ContainerBuilder()
        .WithImage("mcr.microsoft.com/mssql/server:2022-latest")
        .WithPortBinding(1433, 1433)
        .WithEnvironment("ACCEPT_EULA", "Y")
        .WithEnvironment("SA_PASSWORD", "Test@1234")
        .Build();

    _sqlServerContainer.StartAsync().Wait();

    var hostname = _sqlServerContainer.Hostname;
    var port = _sqlServerContainer.GetMappedPublicPort(1433);

    // Remover DbContext real
    services.RemoveAll(typeof(DbContextOptions<YourDbContext>));

    // Registrar SQL Server real en contenedor
    services.AddDbContext<YourDbContext>(options =>
        options.UseSqlServer(
            $"Server={hostname},{port};User Id=sa;Password=Test@1234;Database=TestDb;TrustServerCertificate=true;"),
        ServiceLifetime.Transient);
}
```

### Teardown

```csharp
public async ValueAsync DisposeAsync()
{
    if (_rabbitMQContainer != null)
        await _rabbitMQContainer.StopAsync();
    if (_redisContainer != null)
        await _redisContainer.StopAsync();
    if (_sqlServerContainer != null)
        await _sqlServerContainer.StopAsync();
    // ... otros cleanups
}
```

### Paquetes NuGet necesarios

```xml
<PackageReference Include="Testcontainers" Version="3.7.0" />
<PackageReference Include="Testcontainers.RabbitMq" Version="3.7.0" />
<PackageReference Include="Testcontainers.Redis" Version="3.7.0" />
<PackageReference Include="Testcontainers.SqlServer" Version="3.7.0" />
<PackageReference Include="RabbitMQ.Client" Version="13.2.0" />
<PackageReference Include="StackExchange.Redis" Version="2.7.0" />
```

---

## Opción 2: Servicios externos (Fallback)

Si Testcontainers no es viable, usar proveedores gratuitos de testing.

### RabbitMQ con CloudAMQP

CloudAMQP ofrece un tier gratuito para testing.

```csharp
private void ConfigureRabbitMQForTesting(IServiceCollection services)
{
    // Remover servicio existente
    var descriptor = services.FirstOrDefault(d => 
        d.ServiceType == typeof(IConnection));
    if (descriptor != null)
        services.Remove(descriptor);

    // IMPORTANTE: Reemplaza con tus credenciales de CloudAMQP
    var factory = new ConnectionFactory
    {
        HostName = "YOUR_TEST_RABBITMQ_HOST",     // ej: "toucan.lmq.cloudamqp.com"
        UserName = "YOUR_TEST_USERNAME",           // ej: "rsvygfyd"
        Password = "YOUR_TEST_PASSWORD",           // ej: "r4O8wLhG6Yf6rLbOI4hMBvdY9yYqoG8p"
        Port = 5672,
        VirtualHost = "YOUR_TEST_VHOST",          // ej: "rsvygfyd"
        AutomaticRecoveryEnabled = true,
        RequestedConnectionTimeout = TimeSpan.FromSeconds(5),
        RequestedHeartbeat = TimeSpan.FromSeconds(10)
    };

    services.AddSingleton<IConnection>(provider =>
    {
        try
        {
            var connection = factory.CreateConnectionAsync("TestConnection");
            connection.Wait(TimeSpan.FromSeconds(10));
            return connection.Result;
        }
        catch (TimeoutException)
        {
            throw new InvalidOperationException(
                "Timeout al conectar a RabbitMQ. Verifica que las credenciales en " +
                "ConfigureRabbitMQForTesting sean válidas y que la instancia esté disponible.");
        }
        catch (Exception ex)
        {
            throw new InvalidOperationException(
                "No se pudo conectar a RabbitMQ. Crea una cuenta en CloudAMQP (tier gratuito) " +
                "y reemplaza las credenciales placeholder en ConfigureRabbitMQForTesting.",
                ex);
        }
    });
}
```

### Redis con Redis Labs

Redis Labs ofrece instancias gratuitas en la nube.

```csharp
private void ConfigureRedisForTesting(IServiceCollection services)
{
    var descriptor = services.FirstOrDefault(d => 
        d.ServiceType == typeof(IDistributedCache));
    if (descriptor != null)
        services.Remove(descriptor);

    // IMPORTANTE: Reemplaza con tu cadena de conexión de Redis Labs
    services.AddStackExchangeRedisCache(options =>
    {
        // ej: "redis-17269.c258.us-east-1-4.ec2.cloud.redislabs.com:17269,password=wzIRwelL2l9Xg8agdKmYntuk6btcKCfm"
        options.Configuration = "YOUR_REDIS_CONNECTION_STRING";
        options.InstanceName = "test_";
    });
}
```

---

## Opción 3: Mocks/Fakes (Solo si es necesario)

Para tests ultrarrápidos sin dependencias externas. Nota: no valida serialización ni comportamiento real.

```csharp
// Mock de IConnection para RabbitMQ
public class FakeRabbitMQConnection : IConnection
{
    public string ClientProvidedName => "FakeConnection";
    public event EventHandler<ShutdownEventArgs>? ConnectionShutdown;
    public event EventHandler<ShutdownEventArgs>? ConnectionBlocked;
    public event EventHandler<ShutdownEventArgs>? ConnectionUnblocked;
    
    public IModel CreateModel() => new FakeRabbitMQModel();
    
    public void Close() { }
    public void Dispose() { }
    public void Abort() { }
    public void Abort(int closeCode, string closeMessage) { }
    public void Close(int closeCode, string closeMessage) { }
    public void Close(ShutdownEventArgs reason) { }
    public void Abort(ShutdownEventArgs reason) { }
    // ... implementar otros métodos requeridos
}

services.AddSingleton<IConnection>(_ => new FakeRabbitMQConnection());
```

**Advertencia**: Fakes no validan serialización, encoding, retry logic reales.

---

## Key Vault: Mock o Azure SDK

### Mockear con NSubstitute

```csharp
var secretClientMock = Substitute.For<SecretClient>();
secretClientMock
    .GetSecretAsync(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<CancellationToken>())
    .Returns(new Mock<Azure.Response<KeyVaultSecret>>()
        .Object);

services.AddSingleton(secretClientMock);
```

### O crear un fake simple

```csharp
public class FakeKeyVaultClient : SecretClient
{
    private readonly Dictionary<string, string> _secrets = new()
    {
        { "my-secret", "test-value" },
        { "another-secret", "another-test-value" }
    };

    public override async Task<Azure.Response<KeyVaultSecret>> GetSecretAsync(
        string name, 
        string version = null, 
        CancellationToken cancellationToken = default)
    {
        if (_secrets.TryGetValue(name, out var value))
            return new MockResponse<KeyVaultSecret>(
                new KeyVaultSecret(name, value));
        
        throw new Azure.RequestFailedException(404, $"Secret '{name}' not found");
    }
}
```

---

## ValidateOnStart: Bypass en Tests

Si la configuración tiene `ValidateOnStart()`, los tests pueden fallar si faltan variables de entorno.

```csharp
// En IntegrationTestBuilder.ConfigureServices:
services.PostConfigure<MyOptions>(opts =>
{
    // En ambiente Testing, llenar valores faltantes
    opts.RequiredField ??= "test-value";
    opts.ConnectionString ??= "Server=test;Database=test";
});
```

O simplemente omitir la validación:

```csharp
// En Program.cs:
if (!app.Environment.IsEnvironment("Testing"))
{
    services.PostConfigure<MyOptions>(opts => opts.Validate());
}
```

---

## Resumen: Cuándo usar cada opción

```
┌─ ¿Puedes instalar Docker?
│  ├─ Sí → Testcontainers (⭐ Recomendado)
│  └─ No → Servicios externos (fallback)
│
└─ ¿Solo necesitas tests rápidos sin validar infraestructura real?
   └─ Sí → Fakes/Mocks (solo para CICD rápido)
```

**Preferencia**: Testcontainers > Servicios externos > Fakes
