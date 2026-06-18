---
inclusion: fileMatch
fileMatchPattern: ["**/*Tests*/**", "**/*Test*.cs", "**/*.Tests.csproj"]
---

# .NET Testing Conventions

Applies automatically when working with test files.

## Test Naming

Follow the pattern: `[Accion]_[Contexto]_[ResultadoEsperado]`

```csharp
// ✅ Descriptive — a failed test communicates what broke
CrearActivacion_DatosValidos_RetornaOk()
ObtenerUsuario_NoExiste_RetornaNotFound()
ProcesarPago_MontoNegativo_LanzaValidationException()

// ❌ Vague — requires reading the body to understand
Test1()
TestCrear()
DeberieFuncionar()
```

## AAA Pattern (Arrange / Act / Assert)

Every test follows AAA with explicit separation:

```csharp
[Fact]
public async Task CrearOrden_ClienteValido_RetornaGuid()
{
    // Arrange
    var command = new CreateOrderCommandBuilder().Build();

    // Act
    var result = await _handler.Handle(command, CancellationToken.None);

    // Assert
    result.Should().NotBeEmpty();
}
```

## Builders with Valid Defaults

Builders must produce a valid object from `.Build()` without any configuration:

```csharp
public class CreateOrderCommandBuilder
{
    private Guid _customerId = Guid.NewGuid();
    private List<OrderLineDto> _lines = [new("Product-A", 2, 50.00m)];

    public CreateOrderCommandBuilder WithCustomerId(Guid id) { _customerId = id; return this; }
    public CreateOrderCommandBuilder WithLines(List<OrderLineDto> lines) { _lines = lines; return this; }

    public CreateOrderCommand Build() => new(_customerId, _lines);
}
```

## Minimum Test Cases

Every class under test needs at minimum:

1. **Happy path** — successful execution with valid data
2. **Validation failure** — invalid input triggers expected error
3. **Edge case** — boundary condition, null, empty, duplicate

## Test Independence

- Tests must not depend on execution order
- Each test creates its own state (no shared mutable state)
- Use unique database names per test instance: `Guid.NewGuid().ToString()`

## Realistic Test Data

- Use realistic values, not empty strings or magic numbers
- Names that look like names, emails that look like emails
- Amounts that make business sense

```csharp
// ✅ Realistic
var email = "maria.garcia@empresa.com";
var amount = 150_000m;

// ❌ Lazy
var email = "test";
var amount = 1m;
```

## Assertions

- Use FluentAssertions for readable assertions
- Assert on specific properties, not entire objects
- One logical assertion per test (multiple `Should()` calls are fine if testing one behavior)

## Project Naming

```
[App].[Capa].Tests       → MiApp.Application.Tests
[App].[Capa].Tests.csproj
```
