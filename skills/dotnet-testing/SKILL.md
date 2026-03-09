---
name: dotnet-testing
description: "Unit and integration testing standards for .NET projects following AAA pattern with builder classes and WebApplicationFactory. Use when: (1) Creating or reviewing unit tests for business logic, commands, or handlers, (2) Setting up integration tests for API endpoints, (3) Implementing test builders for complex test data, (4) Configuring WebApplicationTestFactory with in-memory DB and seeding, (5) Questions about test coverage (80% minimum), or (6) Structuring test projects and test organization."
---

# Testing Standards for .NET

## Unit Testing

- **Required** for all handlers, commands, queries, and domain logic.
- Follow **AAA (Arrange / Act / Assert)** in every test.
- Use **builder classes** for all test data — no inline object creation in tests.
- Use **NSubstitute** for mocking interfaces/ports.
- Use **FluentAssertions** for readable assertions.
- Minimum **80% code coverage**.

For detailed patterns, examples, and NSubstitute reference:
→ See [references/unit-tests.md](references/unit-tests.md)

---

## Integration Testing

- **Required** to verify API endpoints and cross-layer behavior.
- Use **`WebApplicationFactory<Program>`** — override `CreateHost` (not `ConfigureWebHost`) for full control.
- Use **in-memory database** (`UseInMemoryDatabase`) with a unique GUID per factory instance for isolation.
- Seed test data via `DataProviderMockAsync` + `AddEntitiesAsync` generic helper.
- Replace external HTTP APIs with stubs or WireMock.
- Replace message brokers (`IConnection`, etc.) with stubs — **never use real credentials in test code**.
- Set environment to `"Testing"` via `builder.UseEnvironment("Testing")`.

For full factory setup, seeding pattern, WireMock, and auth bypass:
→ See [references/integration-tests.md](references/integration-tests.md)

---

## Project Structure

```
tests/
  MyApp.UnitTests/
    Handlers/
      CrearSolicitudCommandHandlerTests.cs
    Builders/
      CrearSolicitudCommandBuilder.cs
      SolicitudBuilder.cs

  MyApp.IntegrationTests/
    WebApplicationTestFactory.cs
    DataProviderMockAsync.cs
    Endpoints/
      SolicitudEndpointTests.cs
```

---

## References

- [Unit Tests](references/unit-tests.md)
- [Integration Tests](references/integration-tests.md)
