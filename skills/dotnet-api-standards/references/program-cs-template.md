# Program.cs — Reference Template

Template completo de `Program.cs` para APIs empresariales con Wolverine, Azure AD B2C,
Elastic APM, y pre-generación de código para producción.

## Template

```csharp
using System.Reflection;
using MyApp.Api.Filters;
using MyApp.Api.SecurityTest;
using MyApp.Infrastructure.Extensions;
using Elastic.Apm.DiagnosticSource;
using Elastic.Apm.EntityFrameworkCore;
using Elastic.Apm.Instrumentations.SqlClient;
using FluentValidation;
using JasperFx;
using JasperFx.CodeGeneration;
using Microsoft.AspNetCore.Http.Features;
using Microsoft.Identity.Web;
using Serilog;
using Wolverine;

var builder = WebApplication.CreateBuilder(args);

const string TITLE = "Mi API";
const string DEFINITION = "APLICATIVOS AGAVAL";
const string authenticationScheme = "AuthenticationScheme";
const int MAX_FILE_LIMITS = 10485760; // 10 MB

var config = builder.Configuration;
var env = builder.Environment;

// ═══════════════════════════════════════════════════════════════
// AUTENTICACIÓN — condicional por entorno
// ═══════════════════════════════════════════════════════════════
if (env.EnvironmentName.Equals("Testing") || Environment.GetEnvironmentVariable("SKIP_KEYVAULT") == "true")
{
    // Test environment: usar handler fake de autenticación
    builder.Services.AddAuthentication(options =>
    {
        options.DefaultScheme = authenticationScheme;
        options.DefaultChallengeScheme = authenticationScheme;
    }).AddScheme<CustomAuthOptions, CustomAuthHandlerTest>(authenticationScheme, options => { });
}
else
{
    // Producción/Desarrollo: Azure AD B2C + Key Vault
    config.AddAzureKeyVaultConfiguration(config);
    builder.Configuration["AzureAdB2C:ClientId"] = config.GetValue<string>("AzureAdB2C:MenuPrincipalClientId")!;
    builder.Configuration["AzureAdB2C:Audience"] = config.GetValue<string>("AzureAdB2C:MenuPrincipalClientId")!;
    builder.Services.AddMicrosoftIdentityWebApiAuthentication(config, "AzureAdB2C");
    builder.Services.AddAuthorization();
}

// ═══════════════════════════════════════════════════════════════
// CONFIGURACIÓN DE LÍMITES
// ═══════════════════════════════════════════════════════════════
builder.Services.Configure<FormOptions>(options =>
{
    options.MultipartBodyLengthLimit = MAX_FILE_LIMITS;
});
builder.WebHost.ConfigureKestrel(options =>
{
    options.Limits.MaxRequestBodySize = MAX_FILE_LIMITS;
});

// ═══════════════════════════════════════════════════════════════
// CORS
// ═══════════════════════════════════════════════════════════════
string[] origins = Environment.GetEnvironmentVariable("ORIGINS")?.Split(",")
    ?? config.GetSection("Cors:UrlOrigins").Get<IEnumerable<string>>()!.ToArray();

builder.Services.AddCors(options =>
{
    options.AddPolicy("CorsPolicy",
        builderx => builderx
            .WithOrigins(origins)
            .AllowAnyHeader()
            .WithMethods("GET", "POST", "PUT", "DELETE")
            .AllowCredentials());
});

// ═══════════════════════════════════════════════════════════════
// SERVICIOS CORE
// ═══════════════════════════════════════════════════════════════
builder.Services.AddHttpClient();
builder.Services.AddValidatorsFromAssemblyContaining<Program>(ServiceLifetime.Singleton);
builder.Services.AddControllers(opts =>
{
    opts.Filters.Add(typeof(AppExceptionFilterAttribute));
    opts.Filters.Add(typeof(ValidateAttribute));
});
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen(options =>
{
    options.SwaggerDoc("v1", new() { Title = TITLE });
});

// ═══════════════════════════════════════════════════════════════
// WOLVERINE — Message Bus + Code Generation
// ═══════════════════════════════════════════════════════════════
builder.Host.UseWolverine(opts =>
{
    opts.Discovery.IncludeAssembly(Assembly.Load("MyApp.Application"));

    // Pre-generar handlers en producción (evita Roslyn en runtime)
    if (env.IsProduction())
    {
        opts.CodeGeneration.TypeLoadMode = TypeLoadMode.Static;
    }
});

// ═══════════════════════════════════════════════════════════════
// INFRAESTRUCTURA (Extension Methods)
// ═══════════════════════════════════════════════════════════════
builder.Services.AddDbContext(config);
builder.Services.AddRabbitSupport(config);
builder.Services.AddPersistence();
builder.Services.AddRepositories();

// ═══════════════════════════════════════════════════════════════
// OBSERVABILIDAD — solo fuera de Testing
// ═══════════════════════════════════════════════════════════════
builder.Services.AddHttpLogging(o => { });
builder.Services.AddLogging(loggingBuilder => loggingBuilder.AddSerilog(dispose: true));

if (!env.EnvironmentName.Equals("Testing") && Environment.GetEnvironmentVariable("SKIP_KEYVAULT") != "true")
{
    LogExtension.AddLog(config);
    builder.Services.AddElasticApm(
        new HttpDiagnosticsSubscriber(),
        new EfCoreDiagnosticsSubscriber(),
        new SqlClientDiagnosticSubscriber()
    );
    builder.Services.AddStorage(config);
}
else if (Environment.GetEnvironmentVariable("SKIP_KEYVAULT") == "true")
{
    // Local dev sin Key Vault: usar emulador
    builder.Services.AddSingleton(
        new Azure.Storage.Blobs.BlobServiceClient("UseDevelopmentStorage=true"));
}

// ═══════════════════════════════════════════════════════════════
// HEALTH CHECKS
// ═══════════════════════════════════════════════════════════════
builder.Services.AddHealthChecks()
    .AddSqlServer(config["ConnectionStrings:DefaultDatabase"]!);

// ═══════════════════════════════════════════════════════════════
// BUILD & MIDDLEWARE PIPELINE
// ═══════════════════════════════════════════════════════════════
var app = builder.Build();

if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI(options =>
        options.SwaggerEndpoint(config["Swagger:RutaBase"], DEFINITION));
}

// Security headers
app.Use(async (context, next) =>
{
    context.Response.Headers.Append("X-Content-Type-Options", "nosniff");
    await next();
});

app.UseHttpsRedirection();
app.UseCors("CorsPolicy");
app.UseRouting();
app.UseAuthentication();
app.UseAuthorization();
app.MapControllers();
app.MapHealthChecks("/health");

// IMPORTANTE: usar RunJasperFxCommands para habilitar codegen CLI
await app.RunJasperFxCommands(args);
```

## Orden del Middleware Pipeline

El orden es crítico. Esta es la secuencia correcta:

1. `UseSwagger` (solo dev)
2. Security headers middleware
3. `UseHttpsRedirection`
4. `UseCors`
5. `UseRouting`
6. `UseAuthentication`
7. `UseAuthorization`
8. `MapControllers`
9. `MapHealthChecks`

## Patrones Clave

### Autenticación condicional

- **Testing**: `CustomAuthHandlerTest` fake — permite integration tests sin Azure AD
- **Producción**: Azure AD B2C via `Microsoft.Identity.Web`
- **Detección**: `env.EnvironmentName == "Testing"` o `SKIP_KEYVAULT` env var

### Wolverine CodeGen

- **Desarrollo**: `TypeLoadMode.Auto` (genera en runtime, más lento pero permite hot reload)
- **Producción**: `TypeLoadMode.Static` (carga código pre-generado, no necesita Roslyn)
- **CI/CD**: ejecutar `dotnet run -- codegen write` antes del build de imagen Docker

### Variables de entorno con fallback a appsettings

```csharp
// Patrón: env var > appsettings
string[] origins = Environment.GetEnvironmentVariable("ORIGINS")?.Split(",")
    ?? config.GetSection("Cors:UrlOrigins").Get<IEnumerable<string>>()!.ToArray();
```
