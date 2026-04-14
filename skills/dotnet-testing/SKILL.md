---
name: dotnet-testing
description: |
  Genera pruebas .NET 10 con xUnit para proyectos empresariales siguiendo patrones reales:
  pruebas unitarias (xUnit + NSubstitute), de integración API (WebApplicationFactory + InMemory DB
  + WireMock cuando existan dependencias HTTP externas) y de workers/mediadores (Wolverine + IHost).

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

---

## Qué explorar en el código fuente

Antes de generar, busca:

| Lo que buscas | Para qué sirve |
|---|---|
| Entidades de dominio (`*.cs` en `Domain/Entities`) | Crear builders y seeds |
| Commands/Queries (`*Command.cs`, `*Query.cs`) | Saber qué probar en unit/worker tests |
| Controllers (`*Controller.cs`) | Definir rutas y DTOs en integration tests |
| DbContext (`*Context.cs`) | Nombre real para reemplazar con InMemory |
| `Program.cs` | Entender configuración de DI y autenticación JWT |
| Clientes HTTP (`IHttpClientFactory`, `HttpClient`) | Saber si debes integrar WireMock |
| Repositorios (`IGenericRepository<T>`, `ITransaRepository<T>`) | Para acceso en worker tests |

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
```xml
<PackageReference Include="coverlet.collector" Version="8.0.0">
  <IncludeAssets>runtime; build; native; contentfiles; analyzers; buildtransitive</IncludeAssets>
  <PrivateAssets>all</PrivateAssets>
</PackageReference>
<PackageReference Include="Microsoft.NET.Test.Sdk" Version="18.3.0" />
<PackageReference Include="xunit" Version="2.9.3" />
<PackageReference Include="xunit.runner.visualstudio" Version="3.1.5">
  <IncludeAssets>runtime; build; native; contentfiles; analyzers; buildtransitive</IncludeAssets>
  <PrivateAssets>all</PrivateAssets>
</PackageReference>
```

### Paquetes adicionales por tipo
| Tipo | Paquetes adicionales |
|---|---|
| `/unit-testing` | `NSubstitute` 5.3.0 |
| `/integration-test` | `Microsoft.AspNetCore.Mvc.Testing` 10.0.3, `Microsoft.EntityFrameworkCore.InMemory` 10.0.3, `WireMock.Net` 1.6.6 (solo si hay HTTP clients) |
| `/worker-test` | `Microsoft.EntityFrameworkCore.InMemory` 10.0.3 |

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

## Manejo de autenticación JWT (integration-test)

Si el `Program.cs` usa `AddAuthentication().AddJwtBearer()`, debes:
1. Generar el `TokenTestBuilder.cs` con clave RSA/HMAC para tests
2. En `IntegrationTestBuilder`, sobreescribir la configuración JWT para aceptar el token de test:
```csharp
// En Program.cs, cuando el ambiente sea "Testing":
if (builder.Environment.IsEnvironment("Testing"))
{
    // Reemplazar issuer/key con los de TokenTestBuilder
    services.PostConfigure<JwtBearerOptions>(JwtBearerDefaults.AuthenticationScheme, options =>
    {
        options.TokenValidationParameters.IssuerSigningKey = TokenTestBuilder.SecurityKey;
        options.TokenValidationParameters.ValidIssuer = TokenTestBuilder.Issuer;
    });
}
```

---

## Preguntas que debes hacer si no es obvio

- "¿Qué clase o feature específica quieres probar?"
- "¿El proyecto de test ya existe, o lo creo desde cero?"
- "¿La API usa autenticación JWT?"
- "¿Hay llamadas a APIs externas que necesiten ser mockeadas?"
