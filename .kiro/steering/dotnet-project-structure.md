---
inclusion: fileMatch
fileMatchPattern: ["**/*.csproj", "**/*.sln", "**/*.slnx", "**/Directory.Build.props", "**/Directory.Packages.props"]
---

# .NET Project Structure Conventions

Applies automatically when working with solution/project files.

## Layer Architecture

```
Solution/
├── src/
│   ├── Domain/              Pure business logic, no dependencies
│   ├── Application/         CQRS handlers, DTOs, interfaces
│   ├── Infrastructure/      EF Core, external services, DI composition
│   └── Api/                 Controllers, middleware, Program.cs
├── tests/
│   ├── Application.Tests/   Unit tests for handlers
│   └── Api.Tests/           Integration tests
└── Directory.Build.props    Shared properties
```

## Layer Dependencies (strict, one-way)

```
Api → Infrastructure → Application → Domain
         ↓
    (implements interfaces defined in Application)
```

- Domain references NOTHING
- Application references only Domain
- Infrastructure references Application (implements its interfaces)
- Api references Infrastructure (for DI registration)

## Project Naming

```
{Company}.{Product}.Domain
{Company}.{Product}.Application
{Company}.{Product}.Infrastructure
{Company}.{Product}.Api
{Company}.{Product}.Application.Tests
{Company}.{Product}.Api.Tests
```

## Target Framework

All projects target `net10.0`. No multi-targeting unless explicitly required.

```xml
<PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
</PropertyGroup>
```

## Infrastructure DI Composition

Register services via extension methods in `Infrastructure/Extensions/`:

| Extension Method | Responsibility |
|-----------------|----------------|
| `AddPersistence` | DbContext, Unit of Work |
| `AddRepositories` | Repository implementations |
| `AddServices` | Domain/application services |
| `AddExternalServices` | HTTP clients, message brokers |
| `AddConfigurations` | Options pattern (IOptions<T>) |
| `AddKeyVault` | Azure Key Vault config source |

## Program.cs Should Be Lean

Program.cs only calls extension methods. No inline service registration.

```csharp
var builder = WebApplication.CreateBuilder(args);

builder.Configuration.AddAzureKeyVault(builder.Configuration);
builder.Services.AddPersistence(builder.Configuration);
builder.Services.AddRepositories();
builder.Services.AddServices();
builder.Services.AddExternalServices(builder.Configuration);
builder.Services.AddConfigurations(builder.Configuration);
builder.Services.AddControllers();

builder.Host.UseWolverine(opts =>
{
    opts.Discovery.IncludeAssembly(Assembly.Load("MyApp.Application"));
});

var app = builder.Build();
app.MapControllers();
app.Run();
```

## File Organization Within Layers

- One class per file
- Filename matches classname
- Group by feature/domain concept, not by technical type

```
Application/
├── Orders/
│   ├── Commands/
│   │   ├── CreateOrderCommand.cs
│   │   └── CreateOrderCommandHandler.cs
│   ├── Queries/
│   │   ├── GetOrderByIdQuery.cs
│   │   └── GetOrderByIdQueryHandler.cs
│   └── Dto/
│       └── OrderDto.cs
└── Users/
    └── ...
```
