# Unit Tests

## Principles

- Follow **AAA (Arrange / Act / Assert)** in every test method.
- Use **builder classes** to construct all test data — no inline object creation in tests.
- Use **NSubstitute** for mocking dependencies (interfaces/ports).
- Use **FluentAssertions** for readable assertions.
- Test class name: `{Subject}Tests` (e.g., `CrearSolicitudCommandHandlerTests`).
- Test method name: `{Method}_{Scenario}_{ExpectedResult}`.

---

## Handler Test Structure

```csharp
public class CrearSolicitudCommandHandlerTests
{
    private readonly ISolicitudRepository _repository;
    private readonly IUnitOfWork          _unitOfWork;
    private readonly CrearSolicitudCommandHandler _handler;

    public CrearSolicitudCommandHandlerTests()
    {
        _repository = Substitute.For<ISolicitudRepository>();
        _unitOfWork = Substitute.For<IUnitOfWork>();
        _handler    = new CrearSolicitudCommandHandler(_repository, _unitOfWork);
    }

    [Fact]
    public async Task Handle_CommandValido_GuardaSolicitudYRetornaId()
    {
        // Arrange
        var command = new CrearSolicitudCommandBuilder().Build();

        _repository
            .AddAsync(Arg.Any<Solicitud>(), Arg.Any<CancellationToken>())
            .Returns(Task.CompletedTask);

        _unitOfWork
            .SaveChangesAsync(Arg.Any<CancellationToken>())
            .Returns(Task.CompletedTask);

        // Act
        var result = await _handler.Handle(command, CancellationToken.None);

        // Assert
        result.Should().NotBeEmpty();
        await _repository.Received(1).AddAsync(Arg.Any<Solicitud>(), Arg.Any<CancellationToken>());
        await _unitOfWork.Received(1).SaveChangesAsync(Arg.Any<CancellationToken>());
    }

    [Fact]
    public async Task Handle_SolicitudNoExiste_LanzaNotFoundException()
    {
        // Arrange
        var command = new CrearSolicitudCommandBuilder().Build();

        _repository
            .GetByIdAsync(Arg.Any<Guid>(), Arg.Any<CancellationToken>())
            .Returns((Solicitud?)null);

        // Act
        var act = () => _handler.Handle(command, CancellationToken.None);

        // Assert
        await act.Should().ThrowAsync<NotFoundException>();
    }
}
```

---

## Builder Pattern

Create one builder per aggregate or command. Builders provide sensible defaults and fluent overrides.

```csharp
public class CrearSolicitudCommandBuilder
{
    private Guid   _clienteId   = Guid.NewGuid();
    private int    _tipoCredito = 1;
    private decimal _monto      = 5_000_000;

    public CrearSolicitudCommandBuilder ConClienteId(Guid clienteId)
    {
        _clienteId = clienteId;
        return this;
    }

    public CrearSolicitudCommandBuilder ConTipoCredito(int tipoCredito)
    {
        _tipoCredito = tipoCredito;
        return this;
    }

    public CrearSolicitudCommandBuilder ConMonto(decimal monto)
    {
        _monto = monto;
        return this;
    }

    public CrearSolicitudCommand Build()
        => new(_clienteId, _tipoCredito, _monto);
}
```

Domain entity builder example:

```csharp
public class SolicitudBuilder
{
    private Guid    _id          = Guid.NewGuid();
    private decimal _monto       = 5_000_000;
    private int     _tipoCredito = 1;
    private EstadoSolicitudEnum _estado = EstadoSolicitudEnum.Pendiente;

    public SolicitudBuilder ConEstado(EstadoSolicitudEnum estado)
    {
        _estado = estado;
        return this;
    }

    public SolicitudBuilder ConMonto(decimal monto)
    {
        _monto = monto;
        return this;
    }

    public Solicitud Build()
        => new(_id, _monto, _tipoCredito, _estado);
}
```

---

## Parameterized Tests (Theory)

Use `[Theory]` + `[InlineData]` for boundary and equivalence cases:

```csharp
[Theory]
[InlineData(0)]
[InlineData(-1)]
[InlineData(-1_000_000)]
public async Task Handle_MontoInvalido_LanzaDomainException(decimal monto)
{
    // Arrange
    var command = new CrearSolicitudCommandBuilder().ConMonto(monto).Build();

    // Act
    var act = () => _handler.Handle(command, CancellationToken.None);

    // Assert
    await act.Should().ThrowAsync<DomainException>();
}
```

---

## NSubstitute Quick Reference

```csharp
// Mock without return value
_repository.AddAsync(Arg.Any<Solicitud>(), Arg.Any<CancellationToken>())
           .Returns(Task.CompletedTask);

// Mock with return value
_repository.GetByIdAsync(id, Arg.Any<CancellationToken>())
           .Returns(new SolicitudBuilder().Build());

// Verify call was made exactly once
await _repository.Received(1).AddAsync(Arg.Any<Solicitud>(), Arg.Any<CancellationToken>());

// Verify call was never made
await _repository.DidNotReceive().DeleteAsync(Arg.Any<Guid>(), Arg.Any<CancellationToken>());

// Capture argument to inspect
Solicitud? capturedSolicitud = null;
await _repository.AddAsync(
    Arg.Do<Solicitud>(s => capturedSolicitud = s),
    Arg.Any<CancellationToken>());
capturedSolicitud!.Estado.Should().Be(EstadoSolicitudEnum.Pendiente);
```

---

## Checklist

- [ ] Each handler/service/domain class has a corresponding `*Tests` class
- [ ] All dependencies mocked with `Substitute.For<T>()`
- [ ] Test data built with builder classes — no `new Entity { Prop = val }` in tests
- [ ] Method names follow `Method_Scenario_ExpectedResult` convention
- [ ] Happy path + at least one error path tested per handler
- [ ] Minimum 80% coverage
