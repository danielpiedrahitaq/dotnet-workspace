---
name: dotnet-testing
description: |
  Genera pruebas .NET 10 con xUnit para proyectos empresariales siguiendo patrones reales:
  pruebas unitarias (xUnit + NSubstitute), de integración API (WebApplicationFactory +
  Testcontainers cuando haya infraestructura como Redis/RabbitMQ/SQL Server nativo +
  WireMock cuando existan dependencias HTTP externas) y de workers/mediadores (Wolverine + IHost).

  Usa esta skill SIEMPRE que el usuario invoque:
  - /unit-testing → pruebas unitarias de servicios, handlers o domain logic
  - /integration-test → pruebas de controllers ASP.NET Core con base de datos en memoria
  - /worker-test → pruebas de workers o message handlers con Wolverine

  También actívate cuando el usuario diga: "crear pruebas", "generar tests", "hacer unit test",
  "hacer integration test", "probar el controller", "probar el handler", "escribir tests .NET",
  "agregar cobertura de pruebas", o cualquier variante en español o inglés sobre testing en .NET.
---

# Skill: dotnet-testing

Genera código completo de pruebas .NET 10 + xUnit siguiendo los patrones empresariales del
repositorio. El objetivo es que el usuario pueda hacer `dotnet test` inmediatamente después.

## Flujo de trabajo

Al recibir el comando, sigue este orden **siempre**:

1. **Explorar** el código fuente del proyecto (no generes nada sin leer el código primero)
2. **Preguntar** si hay ambigüedad (feature a probar, ¿existe ya el proyecto de test?)
3. **Generar** todos los archivos siguiendo el template del tipo de prueba
4. **Informar** qué referencia de paquetes NuGet agregar si es proyecto nuevo

Lee el archivo de referencia correspondiente al tipo de prueba **antes** de generar código:
- `/unit-testing` → lee `references/unit-testing.md`
- `/integration-test` → lee `references/integration-test.md`
- `/worker-test` → lee `references/worker-test.md`

Para temas de infraestructura o decisiones complejas, consulta estas referencias adicionales:
- `references/authentication-strategy.md` — matriz de decisión para autenticación
- `references/infrastructure-config.md` — configurar Redis, RabbitMQ, Key Vault, etc.
- `references/wolverine-guide.md` — detalles específicos de Wolverine en tests
- `references/database-strategies.md` — EF InMemory vs Testcontainers vs alternativas

---

## Qué explorar en el código fuente

Antes de generar, busca:

| Lo que buscas | Para qué sirve |
|---|---|
| Entidades de dominio (`*.cs` en `Domain/Entities`) | Crear builders y seeds |
| Commands/Queries (`*Command.cs`, `*Query.cs`) | Saber qué probar en unit/worker tests |
| Controllers (`*Controller.cs`) | Definir rutas y DTOs en integration tests |
| DbContext (`*Context.cs`) | Nombre real para reemplazar con InMemory |
| `Program.cs` | Entender configuración de DI y autenticación |
| **Wolverine handlers y pipelines** | Detectar si es proyecto con message bus |
| **AuthenticationHandler custom** | Si existe, usar en lugar de TokenTestBuilder |
| **Clientes HTTP** (`IHttpClientFactory`, `HttpClient`) | Saber si debes integrar WireMock |
| **Repositorios con SQL nativo** | Si usan `SqlQuery`, `Exec`, stored procs → limitaciones de InMemory |
| **Configuración de infraestructura** | Redis (`IDistributedCache`), Key Vault, `ValidateOnStart` |
| **Middleware global** | Exception handlers, error mapping, serialización de errores |

---

## Convenciones de nomenclatura (obligatorias)

```
Proyecto:    [App].[Capa].Tests         → MiApp.Application.Tests
Archivo:     [NombreClase]Tests.cs      → ActivacionServiceTests.cs
Método:      [Accion]_[Contexto]_[ResultadoEsperado]
             → CrearActivacion_DatosValidos_RetornaOk
             → ObtenerActivacion_NoExiste_RetornaNotFound
Builder:     [Entidad]Builder.cs        → InsertActivacionCommandBuilder.cs
Fixture:     TestContextFixture.cs      (uno por proyecto)
Data:        DataProvider.cs            (métodos estáticos async)
```

---

## Stack tecnológico (.NET 10)

### Paquetes base (todos los tipos)

Instalar con `dotnet add package` (sin especificar versión = última estable):

```bash
dotnet add package Microsoft.NET.Test.Sdk
dotnet add package xunit
dotnet add package xunit.runner.visualstudio
dotnet add package coverlet.collector
```

Nota: `xunit.runner.visualstudio` y `coverlet.collector` requieren configuración de assets en el `.csproj`:

```xml
<PackageReference Include="coverlet.collector">
  <IncludeAssets>runtime; build; native; contentfiles; analyzers; buildtransitive</IncludeAssets>
  <PrivateAssets>all</PrivateAssets>
</PackageReference>
<PackageReference Include="xunit.runner.visualstudio">
  <IncludeAssets>runtime; build; native; contentfiles; analyzers; buildtransitive</IncludeAssets>
  <PrivateAssets>all</PrivateAssets>
</PackageReference>
```

### Paquetes adicionales por tipo

| Tipo | Paquetes (instalar sin `--version`) |
|---|---|
| `/unit-testing` | `NSubstitute` |
| `/integration-test` | `Microsoft.AspNetCore.Mvc.Testing`, `Microsoft.EntityFrameworkCore.InMemory`, `WireMock.Net` (solo si hay HTTP clients) |
| `/worker-test` | `Microsoft.EntityFrameworkCore.InMemory` |
| **Infraestructura**: RabbitMQ | `Testcontainers.RabbitMq` |
| **Infraestructura**: Redis | `Testcontainers.Redis` |
| **Infraestructura**: SQL Server | `Testcontainers.SqlServer` |
| **Infraestructura**: General | `Testcontainers` (base library) |

> **Regla**: Nunca hardcodear versiones en el `.csproj` generado. Usar `dotnet add package <nombre>` que resuelve la última estable. Si necesitás generar un `.csproj` con `<PackageReference>`, consultá la API de NuGet para obtener la versión actual (ver skill `dotnet-nuget-packages`).

---

## 🔐 Decisión: Autenticación para Integration Tests

**Lee `references/authentication-strategy.md` para la matriz completa.**

### Resumen rápido

El feedback real muestra que **no todos los proyectos necesitan `TokenTestBuilder`**. Algunos tienen autenticación custom ya existente.

| Estrategia | Cuándo usarla | Complejidad |
|---|---|---|
| **TokenTestBuilder** | JWT real, proyecto nuevo sin auth custom | Media |
| **AuthHandler custom (fake)** | Ya existe `CustomAuthHandlerTest` o auth pipeline custom | Baja (extender existente) |
| **Mock de autorización** | Solo necesitas bypassear roles/permisos | Baja |

**Pregunta siempre**: ¿Existe ya un `AuthenticationHandler` custom o una rama de testing?

---

## 🔌 Configuración de Infraestructura en IntegrationTestBuilder

⚠️ **Aclaración importante**: Esto **NO es crear tests para la infraestructura**. Es **configurar dependencias reales en el contenedor DI** para que los integration tests funcionen.

**Estrategia recomendada: Testcontainers** (levanta contenedores Docker locales, sin credenciales, limpieza automática)

```csharp
// En IntegrationTestBuilder.ConfigureServices:
services.ConfigureTestInfrastructure(TestInfrastructureMode.Testcontainers);
```

Esto reemplaza automáticamente:
- **RabbitMQ** → contenedor local `rabbitmq:4-management-alpine`
- **Redis** → contenedor local `redis:7-alpine`
- **SQL Server** → contenedor local `mcr.microsoft.com/mssql/server:2022-latest`

**Ventajas**: Sin credenciales externas, reproducible, rápido, funciona en CI/CD

**Paquetes NuGet necesarios**:
```xml
<PackageReference Include="Testcontainers" Version="3.7.0" />
<PackageReference Include="Testcontainers.RabbitMq" Version="3.7.0" />
<PackageReference Include="Testcontainers.Redis" Version="3.7.0" />
<PackageReference Include="Testcontainers.SqlServer" Version="3.7.0" />
```

**Requisito**: Docker instalado localmente (disponible en casi todos lados, incluso en CI/CD como GitHub Actions).

**Lee `references/infrastructure-config.md`** para patrones detallados y setup completo.

---

## 🐺 Wolverine: Handlers y Message Bus

**Lee `references/wolverine-guide.md` para ejemplos concretos.**

Si el proyecto usa Wolverine (`IMessageBus`), los tests son **diferentes** a tests de API tradicional:

- No hay HTTP → invocas handlers directamente con `await Bus.InvokeAsync(command)`
- El pipeline de Wolverine y validación de FluentValidation se ejecutan realmente
- Usa **scopes separados** de EF para capturar antes/después (evita cache)
- El `IntegrationTestBuilder` debe descubrir handlers con `opts.Discovery.IncludeAssembly(...)`

**Patrón clave**: El mensaje se procesa en el handler registrado + el pipeline de Wolverine valida.

---

## 💾 Database: EF InMemory vs Alternativas

**Lee `references/database-strategies.md` para la matriz completa.**

**EF InMemory es suficiente SOLO si**:
- Usas LINQ to Entities (sin `SqlQuery`, sin procedimientos almacenados)
- Las validaciones y constraints están en el código, no en la BD
- No importa simular el comportamiento exacto de SQL Server

**Usa Testcontainers.SqlServer si**:
- Hay SQL nativo (`context.Database.ExecuteSql(...)`)
- Hay procedimientos almacenados
- Necesitas validar constraints, triggers, o comportamiento real de SQL Server

**Usa repositorio double (fake) si**:
- Necesitas tests ultrarrápidos para CICD
- La lógica de BD es muy simple
- Aceptas no validar interacción real con la BD

---

## 🔄 Middleware y Manejo Global de Errores

**Lee `references/middleware-and-errors.md` para patrones.**

Si el proyecto tiene middleware global (exception handler, error mapping), agrega tests específicos:

```csharp
// ✅ Prueba que ValidationException se mapea a status 400
// ✅ Prueba que NotFoundException se mapea a status 404
// ✅ Prueba que excepciones no manejadas retornan 500 con estructura estándar
```

El middleware es crítico porque **es lo que el cliente ve**. Un test de controller sin middleware
no valida la respuesta final.

---

## Checklist de calidad (verificar antes de entregar)

- [ ] Todos los tests siguen patrón **AAA** (Arrange / Act / Assert) — la separación explícita de
  secciones hace que el test sea legible como especificación y facilita diagnosticar fallas
- [ ] Nombres descriptivos: `[Accion]_[Contexto]_[ResultadoEsperado]` — un test que falla debe
  comunicar exactamente qué rompió sin necesidad de leer el cuerpo
- [ ] Mínimo **3 casos** por clase: éxito, error de validación, caso borde — un solo happy path
  no valida comportamiento real; los errores de validación y bordes son donde el código falla en prod
- [ ] Builders tienen **valores por defecto válidos** en el constructor — si el builder requiere
  configuración manual para compilar, cualquier test nuevo se vuelve frágil desde el inicio
- [ ] DataProvider con **datos realistas** (no strings vacíos ni GUIDs aleatorios) — los datos
  de seed deben representar escenarios reales para que los asserts tengan sentido de negocio
- [ ] Tests **independientes entre sí** (sin dependencias de estado compartido) — si un test
  depende del orden de ejecución, las fallas son no deterministas y difíciles de reproducir
- [ ] InMemory DB usa `Guid.NewGuid()` por instancia de `WebApplicationFactory` — garantiza
  que cada corrida del test parte de un estado limpio sin interferencia entre tests paralelos
- [ ] El ambiente "Testing" nunca afecta producción — la sobreescritura de JWT y DbContext
  debe estar condicionada al environment para evitar filtrar configuración de test a prod
- [ ] **Si hay infraestructura (Testcontainers)**: se levanta antes de los tests y se detiene
  correctamente al finalizar
- [ ] **Si hay SQL nativo o stored procs**: verifica que el test usa BD real (Testcontainers)
  no InMemory
- [ ] **Si hay middleware**: agrega tests del middleware además de tests de controller
- [ ] Si es proyecto nuevo: incluir archivo `.csproj` completo

---

## Regla sobre WireMock (integration-test)

Incluye `WireMock.Net` **solo si** encuentras en el código fuente:
- Inyección de `HttpClient` o `IHttpClientFactory`
- Llamadas a APIs externas configuradas en `appsettings.json`
- Clases que terminan en `Client`, `Gateway`, `Proxy`, o `HttpService`

Si hay dependencias HTTP externas, usa WireMock.Net como mecanismo exclusivo para simularlas.
La razón: WireMock levanta un servidor HTTP real en memoria, lo que significa que el código bajo
prueba ejerce exactamente el mismo stack de serialización, headers y retry logic que en producción.
Los stubs manuales o clientes fake omiten ese stack y dan falsa confianza — el test pasa pero el
código real puede fallar con un servidor real.

Si no hay dependencias HTTP externas, no incluyas WireMock — cada dependencia innecesaria es
complejidad de setup que ralentiza los tests y oscurece su intención.

---

## Preguntas que debes hacer si no es obvio

- "¿Qué clase o feature específica quieres probar?"
- "¿El proyecto de test ya existe, o lo creo desde cero?"
- "¿La API usa autenticación JWT o existe un `AuthenticationHandler` custom?"
- "¿Hay llamadas a APIs externas que necesiten ser mockeadas?"
- "¿El proyecto usa **Wolverine** como message bus?"
- "¿Hay repositorios que usan **SQL nativo** o **procedimientos almacenados**?"
- "¿El proyecto **usa** Redis, RabbitMQ, Key Vault u otra infraestructura que deba estar disponible durante los tests?"
- "¿Hay **middleware de excepciones** que se deba probar?"

---

## Gotchas

- `InMemoryDatabase` no soporta transacciones, constraints, ni SQL nativo. Si el handler usa `SaveChangesAsync` con un `try/catch` que depende de `DbUpdateException` por unique constraint, el test pasa pero producción falla.
- `WebApplicationFactory` reutiliza el host entre tests si usás `IClassFixture`. Si un test modifica estado global (ej: registra un singleton), todos los tests posteriores lo ven. Usá una factory nueva o limpiá el estado.
- `NSubstitute` no puede mockear métodos `static`, `sealed`, o extension methods. Si el código bajo test llama a `DateTime.UtcNow` directamente, necesitás `TimeProvider` como abstracción.
- El `Environment.SetEnvironmentVariable` en un test afecta a TODOS los tests que corren en paralelo en el mismo proceso. Usá `IConfiguration` overrides en vez de variables de entorno para test config.
- Si Wolverine discovery no encuentra los handlers en tests, es porque `IncludeAssembly` apunta al assembly de producción. Verificá que el `IntegrationTestBuilder` configure el mismo assembly.
- `WireMock.Server` se levanta en un puerto random. Si hardcodeás el puerto y otro test ya lo usa, explota con `AddressAlreadyInUse`. Siempre usá `WireMockServer.Start()` sin puerto fijo.
- Los tests de integration con `WebApplicationFactory` no ejecutan `Program.cs` de la misma forma que producción — `IHostedService` se ejecuta, pero timing puede variar. No dependas de side effects de background services en assertions.
