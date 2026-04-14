# Referencia: Estrategias de Testing de Base de Datos

**Problema**: EF InMemory no cubre todos los casos. SQL nativo, procedimientos almacenados y constraints requieren BD real.

---

## Matriz de decisión

| Situación | Estrategia | Realismo | Velocidad | Costo |
|---|---|---|---|---|
| CRUD simple con LINQ to Entities | **EF InMemory** | ⭐⭐⭐ | ⭐⭐⭐⭐ | Gratis |
| SQL nativo (`SqlQuery`, `ExecuteSql`) | **Testcontainers.SqlServer** | ⭐⭐⭐⭐⭐ | ⭐⭐ | Gratis (Docker) |
| Procedimientos almacenados | **Testcontainers.SqlServer** | ⭐⭐⭐⭐⭐ | ⭐⭐ | Gratis (Docker) |
| Constraints, triggers, FK | **Testcontainers.SqlServer** | ⭐⭐⭐⭐⭐ | ⭐⭐ | Gratis (Docker) |
| Tests ultrarrápidos solo lógica | **Repositorio double (fake)** | ⭐ | ⭐⭐⭐⭐ | Gratis |
| Diferencias SQL Server vs LINQ | **Testcontainers.SqlServer** | ⭐⭐⭐⭐⭐ | ⭐⭐ | Gratis (Docker) |

---

## Opción 1: EF Core InMemory (SOLO si aplica)

✅ **Usar si:**
- Proyecto usa LINQ to Entities (sin `SqlQuery`, sin stored procs)
- Validaciones están en el código, no en constraints SQL
- No importa simular comportamiento exacto de SQL Server

❌ **NO usar si:**
- Hay `context.Database.ExecuteSql(...)`
- Hay procedimientos almacenados
- Hay constraints complejos o triggers
- Necesitas validar traducción SQL

### Setup

```csharp
// En IntegrationTestBuilder:
private readonly Guid _id = Guid.NewGuid();
private static readonly InMemoryDatabaseRoot _rootDb = new();

protected override IHost CreateHost(IHostBuilder builder)
{
    builder.ConfigureServices(services =>
    {
        services.RemoveAll(typeof(DbContextOptions<[DbContext]>));
        services.AddDbContext<[DbContext]>(options =>
            options.UseInMemoryDatabase($"Testing-{_id}", _rootDb),
            ServiceLifetime.Transient);
    });
    
    return base.CreateHost(builder);
}
```

### Limitaciones explícitas

```csharp
[Fact]
public async Task ConsultarConLinq_ReturnsData()
{
    // ✅ Funciona en InMemory
    var query = context.Entidades.Where(e => e.Estado == "A");
    var resultado = await query.ToListAsync();
    Assert.NotEmpty(resultado);
}

[Fact]
public async Task ConsultarConSqlNativo_SkipEnInMemory()
{
    // ❌ NO funciona en InMemory — usar Testcontainers
    // var resultado = await context.Entidades
    //     .FromSqlRaw("SELECT * FROM Entidades WHERE Estado = 'A'")
    //     .ToListAsync();
    
    // Para ahora, saltarse:
    if (context.Database.ProviderName == "Microsoft.EntityFrameworkCore.InMemory")
    {
        return; // Skip this test in InMemory
    }
}
```

---

## Opción 2: Testcontainers.SqlServer (Recomendado para casos reales)

✅ **Usar si:**
- Hay SQL nativo o procedimientos almacenados
- Necesitas validar constraints, triggers, FKs
- Necesitas tests más realistas

### Setup completo

```csharp
using Testcontainers.MsSql;

public class IntegrationTestBuilder : IAsyncLifetime
{
    private readonly MsSqlContainer _msSqlContainer = new MsSqlBuilder()
        .WithImage("mcr.microsoft.com/mssql/server:2022-latest")
        .WithPassword("YourSecurePassword123!")
        .Build();

    public async Task InitializeAsync()
    {
        await _msSqlContainer.StartAsync();
    }

    public async Task DisposeAsync()
    {
        await _msSqlContainer.StopAsync();
    }

    public IHost CreateHost()
    {
        var connectionString = _msSqlContainer.GetConnectionString();
        var builder = Host.CreateDefaultBuilder();

        builder.ConfigureServices(services =>
        {
            services.AddDbContext<[DbContext]>(options =>
                options.UseSqlServer(connectionString),
                ServiceLifetime.Transient);
        });

        var host = builder.Build();

        // Ejecutar migraciones
        using var scope = host.Services.CreateAsyncScope();
        var context = scope.ServiceProvider.GetRequiredService<[DbContext]>();
        context.Database.Migrate();

        return host;
    }
}
```

### En la clase de test

```csharp
public class VacanteRepositoryTests : IAsyncLifetime
{
    private IntegrationTestBuilder _builder;
    private IHost _host;
    private I[Repositorio] _repository;

    public async Task InitializeAsync()
    {
        _builder = new IntegrationTestBuilder();
        await _builder.InitializeAsync();
        _host = _builder.CreateHost();
        _repository = _host.Services.GetRequiredService<I[Repositorio]>();
    }

    public async Task DisposeAsync()
    {
        await _builder.DisposeAsync();
    }

    [Fact]
    public async Task GetByStoredProc_ReturnsFilteredData()
    {
        // Arrange
        var idVacante = "VAC-001";

        // Act — ejecutar procedimiento almacenado
        var resultado = await _repository.ExecuteStoredProcAsync<Vacante>(
            "sp_ObtenerVacanteConDetalles",
            new[] { new SqlParameter("@idVacante", idVacante) });

        // Assert
        Assert.NotNull(resultado);
        Assert.Equal(idVacante, resultado.Id);
    }

    [Fact]
    public async Task InsertarVacante_ViolatesConstraint_ThrowsException()
    {
        // Arrange
        var vacante1 = new Vacante { Id = "VAC-002", Titulo = "Dev .NET" };
        var vacante2 = new Vacante { Id = "VAC-002", Titulo = "Dev Java" }; // FK duplicado

        await _repository.InsertAsync(vacante1);

        // Act & Assert
        var ex = await Record.ExceptionAsync(
            () => _repository.InsertAsync(vacante2));

        Assert.NotNull(ex);
        Assert.IsAssignableFrom<DbUpdateException>(ex);
    }
}
```

### Paquetes NuGet

```xml
<PackageReference Include="Testcontainers.MsSql" Version="3.7.0" />
<PackageReference Include="Microsoft.EntityFrameworkCore.SqlServer" Version="10.0.3" />
```

---

## Opción 3: SQLite In-Memory (Alternativa ligera a Testcontainers)

Si no puedes instalar Docker pero necesitas BD real:

```csharp
// En IntegrationTestBuilder:
services.AddDbContext<[DbContext]>(options =>
    options.UseSqlite("Filename=:memory:"),
    ServiceLifetime.Transient);
```

**Limitaciones**:
- SQLite != SQL Server (diferencias en SQL dialect)
- No cubre stored procs (SQLite tiene limitaciones)
- Útil solo si la lógica es simple

---

## Opción 4: Repositorio Double (Fake)

Para tests **unitarios** solo de lógica de negocio, sin tocar BD:

```csharp
public class FakeVacanteRepository : I[Repositorio]<Vacante>
{
    private List<Vacante> _data = new();

    public async Task<IEnumerable<Vacante>> GetAsync(
        Expression<Func<Vacante, bool>> predicate)
    {
        return _data.Where(predicate.Compile());
    }

    public async Task InsertAsync(Vacante entity)
    {
        if (_data.Any(e => e.Id == entity.Id))
            throw new InvalidOperationException("Ya existe");
        _data.Add(entity);
    }
    
    // ... resto de métodos
}

// En test:
var fakeRepo = new FakeVacanteRepository();
var service = new VacanteService(fakeRepo);

var resultado = await service.CrearVacante(new CreateVacanteCommand { ... });
Assert.NotNull(resultado);
```

**Pros**: Ultrarrápido, no requiere BD
**Contras**: No valida interacción real con BD, no cubre SQL nativo

---

## Matriz de decisión simplificada

```
¿Hay SqlQuery, ExecuteSql o stored procs?
├─ SÍ  → Testcontainers.SqlServer (única opción realista)
├─ NO  → ¿Necesitas constraints/triggers reales?
│       ├─ SÍ  → Testcontainers.SqlServer
│       └─ NO  → EF InMemory (más rápido)
└─ ¿Solo necesitas unit test de servicio?
   └─ SÍ → Repositorio double (fake)
```

---

## Ejemplo: Proyecto con SQL nativo

```csharp
// VacanteRepository usa SQL nativo:
public async Task<Vacante> ObtenerConDetallesAsync(string id)
{
    return await _context.Vacantes
        .FromSqlRaw("EXEC sp_ObtenerVacanteCompleta @Id = {0}", id)
        .FirstOrDefaultAsync();
}

// Test DEBE usar Testcontainers:
[Fact]
public async Task ObtenerConDetalles_ReturnsWithStoredProc()
{
    // Arrange
    var builder = new IntegrationTestBuilder();
    await builder.InitializeAsync();
    var repository = builder.CreateRepository();

    // Act
    var resultado = await repository.ObtenerConDetallesAsync("VAC-001");

    // Assert
    Assert.NotNull(resultado);
    Assert.NotNull(resultado.Detalles);

    // Cleanup
    await builder.DisposeAsync();
}
```

Si usaras InMemory aquí, `FromSqlRaw` fallaría silenciosamente o retornaría data vacía.

---

## Resumen: Cuándo usar cada estrategia

```
EF InMemory         → CRUD simple, LINQ only
Testcontainers      → SQL nativo, stored procs, constraints
SQLite In-Memory    → Alternativa a Docker, lógica simple
Repositorio Fake    → Unit tests de servicio, lógica pura
```

**Preferencia por realismo**: Testcontainers > EF InMemory > Fake
**Preferencia por velocidad**: EF InMemory > Testcontainers > Fake
