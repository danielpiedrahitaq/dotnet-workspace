# Infrastructure Composition and Dependency Injection

Organize all DI configuration in the Infrastructure layer using extension methods to keep `Program.cs` clean and maintainable.

## Extension Method Pattern

- **Location:** All DI configuration must reside in the **Infrastructure** layer.
- **Organization:** Use static extension classes in the **`Infrastructure/Extensions`** folder.
- **Pattern:** Extend `IServiceCollection` to encapsulate service registration logic.

## Required Extension Entry Points

### 1. AddPersistence

Configure database context and Unit of Work.

```csharp
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;

namespace Infrastructure.Extensions
{
    public static class ExtensionDatabase
    {
        public static IServiceCollection AddPersistence(
            this IServiceCollection services, 
            IConfiguration configuration)
        {
            // Configure DbContext with SQL Server
            services.AddDbContext<AppDbContext>(options => 
                options.UseSqlServer(
                    configuration.GetConnectionString("DefaultConnection"),
                    sqlOptions =>
                    {
                        sqlOptions.EnableRetryOnFailure(
                            maxRetryCount: 3,
                            maxRetryDelay: TimeSpan.FromSeconds(30),
                            errorNumbersToAdd: null);
                        
                        sqlOptions.CommandTimeout(60);
                    }));
            
            // Register Unit of Work
            services.AddScoped<IUnitOfWork, UnitOfWork>();
            
            return services;
        }
    }
}
```

### 2. AddRepositories

Register all repository implementations.

```csharp
using Microsoft.Extensions.DependencyInjection;

namespace Infrastructure.Extensions
{
    public static class ExtensionRepositories
    {
        public static IServiceCollection AddRepositories(
            this IServiceCollection services)
        {
            // Domain repositories
            services.AddScoped<IUserRepository, UserRepository>();
            services.AddScoped<IOrderRepository, OrderRepository>();
            services.AddScoped<IProductRepository, ProductRepository>();
            services.AddScoped<ICustomerRepository, CustomerRepository>();
            services.AddScoped<IInvoiceRepository, InvoiceRepository>();
            
            return services;
        }
    }
}
```

### 3. AddServices

Register domain and application services.

```csharp
using Microsoft.Extensions.DependencyInjection;

namespace Infrastructure.Extensions
{
    public static class ExtensionServices
    {
        public static IServiceCollection AddServices(
            this IServiceCollection services)
        {
            // Domain services
            services.AddScoped<IPricingService, PricingService>();
            services.AddScoped<IInventoryService, InventoryService>();
            services.AddScoped<IShippingService, ShippingService>();
            
            // Application services
            services.AddScoped<INotificationService, NotificationService>();
            services.AddScoped<IEmailService, EmailService>();
            services.AddScoped<IReportingService, ReportingService>();
            
            return services;
        }
    }
}
```

### 4. AddExternalServices

Configure external integrations (message brokers, caching, external APIs).

```csharp
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;
using Polly;
using Polly.Extensions.Http;
using RabbitMQ.Client;

namespace Infrastructure.Extensions
{
    public static class ExtensionExternalServices
    {
        public static IServiceCollection AddExternalServices(
            this IServiceCollection services,
            IConfiguration configuration)
        {
            // RabbitMQ
            RabbitMqOptions rabbitOpts = configuration
                .GetSection(RabbitMqOptions.SectionName)
                .Get<RabbitMqOptions>() ?? new RabbitMqOptions();

            services.AddSingleton<IConnectionFactory>(_ => new ConnectionFactory
            {
                HostName = rabbitOpts.Host,
                Port = rabbitOpts.Port,
                UserName = rabbitOpts.Username,
                Password = rabbitOpts.Password,
                VirtualHost = rabbitOpts.VirtualHost,
                AutomaticRecoveryEnabled = true,
                NetworkRecoveryInterval = TimeSpan.FromSeconds(10)
            });

            services.AddSingleton<IRabbitMQService, RabbitMQService>();

            // Redis
            var redisOpts = configuration
                .GetSection(RedisOptions.SectionName)
                .Get<RedisOptions>() ?? new RedisOptions();

            services.AddStackExchangeRedisCache(options =>
            {
                options.Configuration = redisOpts.ConnectionString;
                options.InstanceName  = redisOpts.InstanceName;
            });

            // HTTP Clients with Polly resilience
            var externalApis = configuration
                .GetSection(ExternalApisOptions.SectionName)
                .Get<ExternalApisOptions>() ?? new ExternalApisOptions();

            services.AddHttpClient<IPaymentGatewayClient, PaymentGatewayClient>(client =>
            {
                client.BaseAddress = new Uri(externalApis.PaymentGateway.BaseUrl!);
                client.Timeout = TimeSpan.FromSeconds(30);
                client.DefaultRequestHeaders.Add("Accept", "application/json");
            })
            .AddPolicyHandler(GetRetryPolicy())
            .AddPolicyHandler(GetCircuitBreakerPolicy());

            services.AddHttpClient<IShippingProviderClient, ShippingProviderClient>(client =>
            {
                client.BaseAddress = new Uri(externalApis.ShippingProvider.BaseUrl!);
                client.Timeout = TimeSpan.FromSeconds(20);
            })
            .AddPolicyHandler(GetRetryPolicy());

            return services;
        }
        
        private static IAsyncPolicy<HttpResponseMessage> GetRetryPolicy()
        {
            return HttpPolicyExtensions
                .HandleTransientHttpError()
                .OrResult(msg => msg.StatusCode == System.Net.HttpStatusCode.TooManyRequests)
                .WaitAndRetryAsync(
                    retryCount: 3,
                    sleepDurationProvider: retryAttempt => 
                        TimeSpan.FromSeconds(Math.Pow(2, retryAttempt)),
                    onRetry: (outcome, timespan, retryCount, context) =>
                    {
                        // Log retry attempt
                        Console.WriteLine($"Retry {retryCount} after {timespan.TotalSeconds}s delay");
                    });
        }
        
        private static IAsyncPolicy<HttpResponseMessage> GetCircuitBreakerPolicy()
        {
            return HttpPolicyExtensions
                .HandleTransientHttpError()
                .CircuitBreakerAsync(
                    handledEventsAllowedBeforeBreaking: 5,
                    durationOfBreak: TimeSpan.FromSeconds(30),
                    onBreak: (outcome, duration) =>
                    {
                        // Log circuit breaker opened
                        Console.WriteLine($"Circuit breaker opened for {duration.TotalSeconds}s");
                    },
                    onReset: () =>
                    {
                        // Log circuit breaker reset
                        Console.WriteLine("Circuit breaker reset");
                    });
        }
    }
}
```

### 5. AddOptions

Centraliza el registro y la validación de todas las opciones tipadas. Usa el fluent API `services.AddOptions<T>()` con `.Validate()` y `.ValidateOnStart()` para garantizar que la aplicación no arranque con configuración inválida.

> **Un solo archivo para todas las opciones.** No crear una extensión por cada tipo; todo va en `ExtensionOptions`.

```csharp
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;

namespace Infrastructure.Extensions
{
    public static class ExtensionOptions
    {
        public static IServiceCollection AddOptions(
            this IServiceCollection services,
            IConfiguration configuration)
        {
            services.AddOptions<DocuwareOptions>()
                .Bind(configuration.GetSection(DocuwareOptions.SectionName))
                .Validate(s => !string.IsNullOrWhiteSpace(s.BaseUrl),   "Docuware:BaseUrl es requerido")
                .Validate(s => !string.IsNullOrWhiteSpace(s.CabinetId), "Docuware:CabinetId es requerido")
                .Validate(s => !string.IsNullOrWhiteSpace(s.Username),  "Docuware:Username es requerido")
                .Validate(s => !string.IsNullOrWhiteSpace(s.Password),  "Docuware:Password es requerido")
                .ValidateOnStart();

            services.AddOptions<EmailOptions>()
                .Bind(configuration.GetSection(EmailOptions.SectionName))
                .Validate(s => !string.IsNullOrWhiteSpace(s.SmtpServer),   "Email:SmtpServer es requerido")
                .Validate(s => !string.IsNullOrWhiteSpace(s.FromAddress),  "Email:FromAddress es requerido")
                .Validate(s => s.Port > 0, "Email:Port debe ser mayor a 0")
                .ValidateOnStart();

            services.AddOptions<PaymentGatewayOptions>()
                .Bind(configuration.GetSection(PaymentGatewayOptions.SectionName))
                .Validate(s => !string.IsNullOrWhiteSpace(s.ApiKey),    "PaymentGateway:ApiKey es requerido")
                .Validate(s => !string.IsNullOrWhiteSpace(s.SecretKey), "PaymentGateway:SecretKey es requerido")
                .ValidateOnStart();

            services.AddOptions<RabbitMqOptions>()
                .Bind(configuration.GetSection(RabbitMqOptions.SectionName))
                .Validate(s => !string.IsNullOrWhiteSpace(s.Host), "RabbitMQ:Host es requerido")
                .Validate(s => s.Port > 0, "RabbitMQ:Port debe ser mayor a 0")
                .ValidateOnStart();

            services.AddOptions<RedisOptions>()
                .Bind(configuration.GetSection(RedisOptions.SectionName))
                .Validate(s => !string.IsNullOrWhiteSpace(s.ConnectionString), "Redis:ConnectionString es requerido")
                .ValidateOnStart();

            services.AddOptions<AppOptions>()
                .Bind(configuration.GetSection(AppOptions.SectionName))
                .ValidateOnStart();

            services.AddOptions<ExternalApisOptions>()
                .Bind(configuration.GetSection(ExternalApisOptions.SectionName))
                .Validate(s => !string.IsNullOrWhiteSpace(s.PaymentGateway.BaseUrl),   "ExternalApis:PaymentGateway:BaseUrl es requerido")
                .Validate(s => !string.IsNullOrWhiteSpace(s.ShippingProvider.BaseUrl), "ExternalApis:ShippingProvider:BaseUrl es requerido")
                .ValidateOnStart();

            return services;
        }
    }
}
```

Los POCOs de opciones exponen una constante `SectionName` que centraliza la clave de configuración:

```csharp
// Infrastructure/Options/DocuwareOptions.cs
public class DocuwareOptions
{
    public const string SectionName = "Docuware";

    public string? BaseUrl   { get; set; }
    public string? CabinetId { get; set; }
    public string? Username  { get; set; }
    public string? Password  { get; set; }
}

// Infrastructure/Options/EmailOptions.cs
public class EmailOptions
{
    public const string SectionName = "Email";

    public string? SmtpServer  { get; set; }
    public int     Port        { get; set; } = 587;
    public string? Username    { get; set; }
    public string? Password    { get; set; }
    public string? FromAddress { get; set; }
    public string? FromName    { get; set; }
    public bool    EnableSsl   { get; set; } = true;
}

// Infrastructure/Options/PaymentGatewayOptions.cs
public class PaymentGatewayOptions
{
    public const string SectionName = "PaymentGateway";

    public string? ApiKey        { get; set; }
    public string? SecretKey     { get; set; }
    public string? WebhookSecret { get; set; }
    public string  Environment   { get; set; } = "sandbox";
}

// Infrastructure/Options/RabbitMqOptions.cs
public class RabbitMqOptions
{
    public const string SectionName = "RabbitMQ";

    public string Host        { get; set; } = "localhost";
    public int    Port        { get; set; } = 5672;
    public string Username    { get; set; } = "guest";
    public string Password    { get; set; } = "guest";
    public string VirtualHost { get; set; } = "/";
}

// Infrastructure/Options/RedisOptions.cs
public class RedisOptions
{
    public const string SectionName = "Redis";

    public string? ConnectionString { get; set; }
    public string  InstanceName     { get; set; } = "app";
}

// Infrastructure/Options/AppOptions.cs
public class AppOptions
{
    public const string SectionName = "App";

    public string ApplicationName      { get; set; } = "MyApplication";
    public string Version              { get; set; } = "1.0.0";
    public string Environment          { get; set; } = "Development";
    public int    MaxUploadSizeMb      { get; set; } = 10;
    public bool   EnableDetailedErrors { get; set; }
}

// Infrastructure/Options/ExternalApisOptions.cs
public class ExternalApisOptions
{
    public const string SectionName = "ExternalApis";

    public ExternalApiEndpoint PaymentGateway    { get; set; } = new();
    public ExternalApiEndpoint ShippingProvider  { get; set; } = new();
}

public class ExternalApiEndpoint
{
    public string? BaseUrl { get; set; }
}
```

### 6. AddKeyVault (IConfigurationBuilder)

Configure Azure Key Vault as a configuration source.

```csharp
using Azure.Identity;
using Azure.Security.KeyVault.Secrets;
using Microsoft.Extensions.Configuration;

namespace Infrastructure.Extensions
{
    public static class ExtensionKeyVault
    {
        public static IConfigurationBuilder AddAzureKeyVault(
            this IConfigurationBuilder builder, 
            IConfiguration configuration)
        {
            var clientId = Environment.GetEnvironmentVariable("AKS_CLIENT_ID") 
                ?? configuration["AzureKeyVault:AksAgentPoolClientId"];
            var keyVaultName = Environment.GetEnvironmentVariable("KEY_VAULT_NAME") 
                ?? configuration["AzureKeyVault:KeyVaultName"];
            var azureKeyVaultUri = string.Format(
                configuration["AzureKeyVault:Uri"] ?? "https://{0}.vault.azure.net/", 
                keyVaultName);
            
            if (string.IsNullOrEmpty(azureKeyVaultUri))
            {
                throw new InvalidOperationException(
                    "Azure Key Vault URI is not configured");
            }

            DefaultAzureCredentialOptions tokenOptions = new()
            {
                ManagedIdentityClientId = clientId,
                ExcludeEnvironmentCredential = false,
                ExcludeInteractiveBrowserCredential = true,
                ExcludeAzurePowerShellCredential = true,
                ExcludeSharedTokenCacheCredential = true,
                ExcludeVisualStudioCodeCredential = false,
                ExcludeVisualStudioCredential = false,
                ExcludeAzureCliCredential = false
            };

            SecretClient client = new(
                new Uri(azureKeyVaultUri),
                new DefaultAzureCredential(tokenOptions)
            );

            builder.AddAzureKeyVault(client, new KeyVaultSecretManager());

            return builder;
        }
    }
}
```

## Program.cs Composition

Keep `Program.cs` clean by calling only extension methods:

```csharp
using Infrastructure.Extensions;

var builder = WebApplication.CreateBuilder(args);

// Configure Azure Key Vault (before building configuration)
builder.Configuration.AddAzureKeyVault(builder.Configuration);

// Add services via extension methods
builder.Services.AddOptions(builder.Configuration);       // IOptions<T> — siempre primero
builder.Services.AddPersistence(builder.Configuration);
builder.Services.AddRepositories();
builder.Services.AddServices();
builder.Services.AddExternalServices(builder.Configuration);

// Add Wolverine — especificar el assembly donde están los handlers
builder.Host.UseWolverine(opts =>
{
    opts.Discovery.IncludeAssembly(Assembly.Load("MyApp.Application"));
});
// Nota: reemplazar "MyApp.Application" con el nombre real del assembly de handlers

// Add FluentValidation
builder.Services.AddValidatorsFromAssembly(typeof(Program).Assembly);

// Add controllers and API behavior
builder.Services.AddControllers()
    .AddJsonOptions(options =>
    {
        options.JsonSerializerOptions.PropertyNamingPolicy = JsonNamingPolicy.CamelCase;
        options.JsonSerializerOptions.DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull;
    });

// Add API versioning
builder.Services.AddApiVersioning(options =>
{
    options.DefaultApiVersion = new ApiVersion(1, 0);
    options.AssumeDefaultVersionWhenUnspecified = true;
    options.ReportApiVersions = true;
});

// Add Swagger
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen(c =>
{
    c.SwaggerDoc("v1", new OpenApiInfo 
    { 
        Title = "My API", 
        Version = "v1",
        Description = "API Description"
    });
});

// Add CORS
builder.Services.AddCors(options =>
{
    options.AddPolicy("AllowAll", policy =>
    {
        policy.AllowAnyOrigin()
              .AllowAnyMethod()
              .AllowAnyHeader();
    });
});

var app = builder.Build();

// Configure middleware pipeline
if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
    app.UseDeveloperExceptionPage();
}
else
{
    app.UseExceptionHandler("/error");
    app.UseHsts();
}

app.UseHttpsRedirection();
app.UseCors("AllowAll");
app.UseAuthentication();
app.UseAuthorization();
app.MapControllers();

app.Run();
```

## Consuming Options in Services

Para consumir una opción tipada dentro de un servicio o extensión, leer directamente desde `IConfiguration` usando la constante `SectionName` del POCO:

```csharp
// En un servicio que recibe IConfiguration por DI
public class EmailService : IEmailService
{
    private readonly EmailOptions _options;

    public EmailService(IConfiguration configuration)
    {
        _options = configuration
            .GetSection(EmailOptions.SectionName)
            .Get<EmailOptions>() ?? new EmailOptions();
    }

    public async Task SendAsync(string to, string subject, string body)
    {
        // _options.SmtpServer, _options.Port, etc.
    }
}

// En un método de extensión que recibe IConfiguration como parámetro
public static IServiceCollection AddExternalServices(
    this IServiceCollection services,
    IConfiguration configuration)
{
    var rabbitOpts = configuration
        .GetSection(RabbitMqOptions.SectionName)
        .Get<RabbitMqOptions>() ?? new RabbitMqOptions();

    // usar rabbitOpts directamente...
}
```

> El registro en `AddOptions` con `ValidateOnStart()` garantiza que la app no arranque si falta configuración requerida. El consumo vía `IConfiguration.GetSection().Get<T>()` es directo y sin acoplamiento a `IOptions<T>`.

## Best Practices for Infrastructure Composition

### One Responsibility Per Extension

Each extension method should configure one cohesive area of concern.

**Good:**
- `AddPersistence` → Database and Unit of Work
- `AddRepositories` → Repository registrations
- `AddExternalServices` → HTTP clients, message brokers, caching

**Bad:**
- `AddInfrastructure` → Everything mixed together

### Clear Naming

Use descriptive names that indicate what's being registered:
- `AddPersistence` (not `AddDatabase`)
- `AddRepositories` (not `AddRepos`)
- `AddExternalServices` (not `AddClients`)

### Configuration Injection

Pass `IConfiguration` when needed; avoid accessing configuration directly in extension methods unnecessarily.

```csharp
// Good: Configuration passed as parameter
public static IServiceCollection AddPersistence(
    this IServiceCollection services, 
    IConfiguration configuration)
{
    var connectionString = configuration.GetConnectionString("DefaultConnection");
    // ...
}

// Bad: Accessing configuration globally
public static IServiceCollection AddPersistence(
    this IServiceCollection services)
{
    var configuration = new ConfigurationBuilder().Build(); // BAD!
    // ...
}
```

### Environment Variables First

Prioritize environment variables over `appsettings.json` for sensitive or environment-specific values.

```csharp
var apiKey = Environment.GetEnvironmentVariable("API_KEY") 
    ?? configuration["ExternalApi:ApiKey"]
    ?? throw new InvalidOperationException("API_KEY not configured");
```

### Error Handling

Validate required configuration and throw meaningful exceptions early (during startup).

```csharp
var connectionString = configuration.GetConnectionString("DefaultConnection")
    ?? throw new InvalidOperationException(
        "DefaultConnection connection string is required");
```

### Testability

Extension methods should be unit-testable when possible.

```csharp
[Fact]
public void AddRepositories_ShouldRegisterAllRepositories()
{
    // Arrange
    var services = new ServiceCollection();
    
    // Act
    services.AddRepositories();
    
    // Assert
    var provider = services.BuildServiceProvider();
    Assert.NotNull(provider.GetService<IUserRepository>());
    Assert.NotNull(provider.GetService<IOrderRepository>());
}
```

### Use Typed Options Over Raw IConfiguration Strings

Nunca leer `IConfiguration` con magic strings directamente. Usa siempre un POCO tipado con `SectionName` y regístralo con validación en `ExtensionOptions.AddOptions()`.

```csharp
// Bad: magic string, sin tipado, sin validación en startup
public class EmailService
{
    public EmailService(IConfiguration configuration)
    {
        var server = configuration["Email:SmtpServer"];
    }
}

// Good: tipado, validado al arrancar la app
public class EmailService
{
    public EmailService(IConfiguration configuration)
    {
        var opts = configuration
            .GetSection(EmailOptions.SectionName)
            .Get<EmailOptions>() ?? new EmailOptions();
        var server = opts.SmtpServer;
    }
}
```

### Avoid Magic Values

Extract magic strings and numbers to constants or configuration classes.

```csharp
// Bad
services.AddDbContext<AppDbContext>(options => 
    options.UseSqlServer(configuration.GetConnectionString("DefaultConnection")));

// Good
public static class ConnectionStringNames
{
    public const string Default = "DefaultConnection";
    public const string ReadOnly = "ReadOnlyConnection";
}

services.AddDbContext<AppDbContext>(options => 
    options.UseSqlServer(
        configuration.GetConnectionString(ConnectionStringNames.Default)));
```
