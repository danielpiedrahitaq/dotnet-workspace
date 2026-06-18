---
name: dotnet-elastic-apm
description: "Elasticsearch and Elastic APM integration with Serilog structured logging for .NET applications. Use when: (1) Implementing or configuring Serilog with Elasticsearch sink, (2) Setting up Elastic APM with data streams and authentication, (3) Creating logging extension methods in Infrastructure layer, (4) Enriching logs with app-name and app-type properties, (5) Configuring log levels and environment-specific logging, (6) Questions about logging security (PII, credentials), or (7) Troubleshooting observability and monitoring setup."
---

# Elasticsearch and Elastic APM Integration

## Logging and Observability Standards

- **Logging Standard**: All logging must be implemented using **Serilog** with structured logging.
- **Centralized Destination**: All logs must be centralized in **Elasticsearch**, using Elastic APM authentication and Data Streams configuration.
- **Enriched Information**: Logs must be enriched with context properties such as `app-name` and `app-type`.
- **Bootstrapping**: Serilog initialization must be **COMPLETELY OMITTED IN `Program.cs`** and performed through an **Extension Method** from the Infrastructure layer.

## Security and Data Privacy

- **Sensitive Information**: **PII (Personally Identifiable Information), credentials, and tokens must NEVER be logged**.
- Sanitize sensitive data before logging.
- Use log filters to exclude sensitive endpoints or data.

## ElasticOptions POCO

Crea el POCO en `Infrastructure/Options/ElasticOptions.cs`:

```csharp
namespace Infrastructure.Options
{
    public class ElasticOptions
    {
        public const string SectionName = "Global:Elastic";

        public string? Url      { get; set; }
        public string? Env      { get; set; }
        public string? User     { get; set; }
        public string? Pass     { get; set; }
        public int     LogLevel { get; set; } = 4; // Error
        public string? AppName  { get; set; }
        public string? AppType  { get; set; }
    }
}
```

Registra la validación en `ExtensionOptions.AddOptions()`:

```csharp
services.AddOptions<ElasticOptions>()
    .Bind(configuration.GetSection(ElasticOptions.SectionName))
    .Validate(s => !string.IsNullOrWhiteSpace(s.Url),     "Global:Elastic:Url es requerido")
    .Validate(s => !string.IsNullOrWhiteSpace(s.Env),     "Global:Elastic:Env es requerido")
    .Validate(s => !string.IsNullOrWhiteSpace(s.User),    "Global:Elastic:User es requerido")
    .Validate(s => !string.IsNullOrWhiteSpace(s.Pass),    "Global:Elastic:Pass es requerido")
    .Validate(s => s.LogLevel >= 0,                       "Global:Elastic:LogLevel es requerido")
    .Validate(s => !string.IsNullOrWhiteSpace(s.AppName), "Global:Elastic:AppName es requerido")
    .Validate(s => !string.IsNullOrWhiteSpace(s.AppType), "Global:Elastic:AppType es requerido")
    .ValidateOnStart();
```

## Serilog Configuration Extension Method

Create an extension method in `Infrastructure/Extensions/ExtensionLogging.cs`:

```csharp
using Serilog;
using Serilog.Events;
using Serilog.Sinks.Elasticsearch;
using Elastic.Ingest.Elasticsearch.DataStreams;
using Elastic.Ingest.Elasticsearch;
using Elastic.Transport;
using Infrastructure.Options;

namespace Infrastructure.Extensions
{
    /// <summary>
    /// Extension class for configuring Serilog with Elasticsearch and Elastic APM.
    /// </summary>
    public static class ExtensionLogging
    {
        /// <summary>
        /// Configures Serilog with Elasticsearch using Elastic APM.
        /// </summary>
        /// <param name="configuration">Application configuration.</param>
        public static void AddLog(IConfiguration configuration)
        {
            var opts = configuration
                .GetSection(ElasticOptions.SectionName)
                .Get<ElasticOptions>() ?? new ElasticOptions();

            LogEventLevel logEventLevel = (LogEventLevel)opts.LogLevel;

            Log.Logger = new LoggerConfiguration()
                .Enrich.FromLogContext()
                .Enrich.WithProperty("app-name", opts.AppName)
                .Enrich.WithProperty("app-type", opts.AppType)
                .WriteTo.Console()
                .WriteTo.Elasticsearch([new Uri(opts.Url!)], sinkOpts =>
                {
                    // Use DataStream for Elastic APM compatibility
                    sinkOpts.DataStream = new DataStreamName("app", opts.Env!, "logs");
                    sinkOpts.BootstrapMethod = BootstrapMethod.None;
                    sinkOpts.MinimumLevel = logEventLevel;
                }, transport =>
                {
                    // Basic Authentication
                    transport.Authentication(new BasicAuthentication(opts.User!, opts.Pass!));
                    // Callback to accept certificates (e.g., in development)
                    transport.ServerCertificateValidationCallback((a, b, c, d) => true);
                })
                .CreateLogger();
        }
    }
}
```

## Program.cs Configuration

Configure Serilog and Elastic APM in `Program.cs` only for development:

```csharp
if (app.Environment.IsDevelopment())
{
    builder.Services.AddLogging(loggingBuilder => loggingBuilder.AddSerilog(dispose: true));
    ExtensionLogging.AddLog(builder.Configuration);
    builder.Services.AddAllElasticApm();
}
```

## Required NuGet Packages

- **Serilog.AspNetCore**
- **Serilog.Sinks.Elasticsearch**
- **Elastic.Apm.NetCoreAll**
- **Elastic.Ingest.Elasticsearch**
- **Elastic.Ingest.Elasticsearch.DataStreams**
- **Elastic.Transport**

## Configuration Settings (appsettings.json)

```json
{
  "Global": {
    "Elastic": {
      "AppName": "your-app-name",
      "AppType": "api",
      "Url": "https://your-elastic-url:9200",
      "Env": "development",
      "User": "elastic_user",
      "Pass": "elastic_password",
      "LogLevel": 4
    }
  }
}
```

## Log Level Values

- 0 = Verbose
- 1 = Debug
- 2 = Information
- 3 = Warning
- 4 = Error
- 5 = Fatal

## Best Practices

- Use structured logging with named properties: `Log.Information("User {UserId} logged in", userId);`
- Avoid string interpolation in log messages.
- Use log context to enrich logs with request-specific data.
- Configure appropriate log levels for different environments.
- Monitor APM metrics alongside logs for complete observability.

## Gotchas

- `ServerCertificateValidationCallback = (a, b, c, d) => true` está bien para desarrollo pero NUNCA debe llegar a producción. Si necesitás un cert custom, cargá el CA explícitamente.
- El `DataStreamName("app", env, "logs")` debe coincidir con el patrón configurado en tu cluster Elastic. Si el índice no existe y `BootstrapMethod = None`, los logs se pierden silenciosamente.
- Serilog con string interpolation (`$"User {name}"`) genera un template diferente por cada valor — mata el agrupamiento en Kibana. Siempre usá named placeholders: `Log.Information("User {Name}", name)`.
- `AddAllElasticApm()` instrumenta TODO: HTTP, EF Core, SQL Client, gRPC. En testing esto causa errores porque no hay APM server. Condicioná siempre con `if (!env.IsEnvironment("Testing"))`.
- Si `LogLevel` está en 4 (Error), no vas a ver Info/Warning/Debug en Elastic. En desarrollo usá 2 (Information) o 1 (Debug) para diagnosticar problemas. En producción, 3 (Warning) o 4 (Error) para reducir volumen.
- La sección `Global:Elastic` en appsettings tiene credenciales. NUNCA commitearla con valores reales — usá user-secrets o variables de entorno.
