# Referencia: Matriz de Decisión para Autenticación en Tests

**Problema**: No todos los proyectos usan JWT real. Algunos tienen autenticación custom. Otros solo necesitan bypassear roles.

---

## Matriz de decisión

| Situación | Estrategia | Ejemplo | Complejidad |
|---|---|---|---|
| JWT real, proyecto nuevo sin auth custom | `TokenTestBuilder` + override en Program.cs | Proyecto .NET 10 vanilla con JWT bearer | Media |
| Ya existe `AuthenticationHandler` custom | Extender el handler existente (fake) | `CustomAuthHandlerTest` en rama Testing | **Baja** |
| Solo necesitas bypassear permisos/roles | Mock de autorización en DI | `IAuthorizationService` mockeado | Baja |
| Azure AD B2C o proveedor externo | `TokenTestBuilder` + claims simulados | Azure AD B2C con roles custom | Media |

---

## Opción 1: TokenTestBuilder (JWT generado en test)

**Cuándo usarla**: Proyecto nuevo con `AddAuthentication().AddJwtBearer()`.

### Setup en IntegrationTestBuilder

```csharp
if (builder.Environment.IsEnvironment("Testing"))
{
    app.Services.PostConfigure<JwtBearerOptions>(
        JwtBearerDefaults.AuthenticationScheme, options =>
    {
        options.TokenValidationParameters.IssuerSigningKey = TokenTestBuilder.SecurityKey;
        options.TokenValidationParameters.ValidIssuer = TokenTestBuilder.Issuer;
        options.TokenValidationParameters.ValidateAudience = false;
    });
}
```

### En TestContextFixture

```csharp
Client.DefaultRequestHeaders.Authorization =
    new AuthenticationHeaderValue("Bearer", TokenTestBuilder.ObtenerToken());
```

### Pros
- ✅ No depende de servicios externos
- ✅ Control total sobre claims
- ✅ Token se genera al vuelo

### Contras
- ❌ Requiere modificar `Program.cs`
- ❌ Si el proyecto ya tiene auth custom, puede no ser la mejor opción

---

## Opción 2: AuthHandler Custom (Recomendado si existe)

**Cuándo usarla**: El proyecto ya tiene una rama `Testing` con `CustomAuthHandlerTest`.

### Setup

El proyecto ya tiene un authentication handler para testing. Úsalo directamente:

```csharp
// En IntegrationTestBuilder.ConfigureServices:
var descriptor = services.FirstOrDefault(d => 
    d.ServiceType == typeof(IAuthenticationHandler));
if (descriptor != null)
    services.Remove(descriptor);

// Registrar el handler fake que ya existe
services.AddSingleton<IAuthenticationHandler>(new CustomAuthHandlerTest());
```

O si está configurado por ambiente:

```csharp
builder.UseEnvironment("Testing");
// El builder detecta automáticamente que debe usar CustomAuthHandlerTest
```

### Pros
- ✅ Ya existe en el código
- ✅ No requiere cambios adicionales a Program.cs
- ✅ Simula exactamente el comportamiento esperado
- ✅ Más simple que TokenTestBuilder

### Contras
- ❌ Solo disponible si ya existe en el proyecto

---

## Opción 3: Mock de Autorización

**Cuándo usarla**: Solo necesitas bypassear roles/permisos, la autenticación real no importa.

### Setup con NSubstitute

```csharp
// En IntegrationTestBuilder.ConfigureServices:
var authServiceMock = Substitute.For<IAuthorizationService>();
authServiceMock
    .AuthorizeAsync(Arg.Any<ClaimsPrincipal>(), Arg.Any<IEnumerable<IAuthorizationRequirement>>())
    .Returns(AuthorizationResult.Success());

services.AddSingleton(authServiceMock);
```

### O usando una clase fake simple

```csharp
public class FakeAuthorizationService : IAuthorizationService
{
    public Task<AuthorizationResult> AuthorizeAsync(
        ClaimsPrincipal user, 
        IEnumerable<IAuthorizationRequirement> requirements)
    {
        return Task.FromResult(AuthorizationResult.Success());
    }

    public Task<AuthorizationResult> AuthorizeAsync(
        ClaimsPrincipal user, 
        object resource, 
        IEnumerable<IAuthorizationRequirement> requirements)
    {
        return Task.FromResult(AuthorizationResult.Success());
    }

    public Task<AuthorizationResult> AuthorizeAsync(
        ClaimsPrincipal user, 
        object resource, 
        string policyName)
    {
        return Task.FromResult(AuthorizationResult.Success());
    }

    public Task<AuthorizationResult> AuthorizeAsync(
        ClaimsPrincipal user, 
        string policyName)
    {
        return Task.FromResult(AuthorizationResult.Success());
    }
}
```

### Pros
- ✅ Ultrarrápido, no genera tokens
- ✅ Bypassea completamente autorización

### Contras
- ❌ No valida que el código use autorización correctamente
- ❌ No prueba el flujo de JWT o claims

---

## Opción 4: Azure AD B2C o Proveedor Externo

**Cuándo usarla**: Proyecto integrado con Azure AD B2C.

### Setup

Usar `TokenTestBuilder` pero con claims que Azure AD B2C esperaría:

```csharp
public static class TokenTestBuilder
{
    public static string ObtenerToken(string? rol = null)
    {
        var claims = new List<Claim>
        {
            new("sub", Guid.NewGuid().ToString()),
            new("oid", Guid.NewGuid().ToString()), // Object ID de Azure
            new("upn", "test@example.com"),
            new("given_name", "Test"),
            new("family_name", "User"),
            // Claims de roles de Azure
            new("roles", rol ?? "DefaultRole")
        };

        // Generar token firmado...
        return s_tokenHandler.WriteToken(new JwtSecurityToken(
            issuer: "https://login.microsoftonline.com/{tenant}/v2.0",
            audience: "YOUR_CLIENT_ID",
            claims: claims,
            expires: DateTime.UtcNow.AddMinutes(20),
            signingCredentials: SigningCredentials));
    }
}
```

---

## Recomendación Final

```csharp
// 1. Explorar el proyecto:
// ¿Existe CustomAuthHandlerTest en rama Testing?
// ¿Usa AddAuthentication().AddJwtBearer()?
// ¿Solo necesita bypassear permisos?

// 2. Elegir la estrategia más simple:
if (projectHasCustomAuthHandler)
    UseOption2_AuthHandlerCustom();
else if (projectUsesJwtBearer)
    UseOption1_TokenTestBuilder();
else if (onlyNeedsAuthorizationBypass)
    UseOption3_MockAuthorization();
```

**Pregunta siempre al usuario**: ¿Existe ya un `AuthenticationHandler` custom o una rama de testing?
