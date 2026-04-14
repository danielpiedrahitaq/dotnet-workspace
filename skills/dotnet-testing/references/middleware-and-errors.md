# Referencia: Testing de Middleware y Manejo Global de Errores

**Importante**: El middleware global es lo que el cliente ve. Probar solo el controller no valida la respuesta final.

---

## Por qué es crítico el middleware

```csharp
// Sin middleware de prueba:
var response = await client.GetAsync("/api/vacantes/invalid-id");
// Podrías asumir que retorna 404, pero si el middleware no lo mapea correctamente,
// el cliente ve una respuesta genérica 500 en lugar de 404

// CON middleware de prueba:
Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
var error = JsonSerializer.Deserialize<ErrorResponse>(response.Content);
Assert.Equal("Vacante no encontrada", error.Message);
```

---

## Estructura de tests de middleware

### 1. Exception Handling Middleware

Si el proyecto tiene un middleware que captura excepciones:

```csharp
[Fact]
public async Task ExceptionMiddleware_CatchesValidationException_ReturnsBadRequest()
{
    // Arrange
    var command = new CreateVacanteCommand { Titulo = "" }; // Inválido
    var content = new StringContent(
        JsonSerializer.Serialize(command),
        Encoding.UTF8,
        "application/json");

    // Act
    var response = await _client.PostAsync("/api/vacantes", content);

    // Assert
    Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
    var error = JsonSerializer.Deserialize<ErrorResponse>(
        await response.Content.ReadAsStringAsync(),
        new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
    Assert.Contains("Título es requerido", error.Message);
}

[Fact]
public async Task ExceptionMiddleware_CatchesNotFoundException_Returns404()
{
    // Act
    var response = await _client.GetAsync("/api/vacantes/ID-NO-EXISTE");

    // Assert
    Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
    var error = JsonSerializer.Deserialize<ErrorResponse>(
        await response.Content.ReadAsStringAsync(),
        new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
    Assert.Equal("Vacante no encontrada", error.Message);
}

[Fact]
public async Task ExceptionMiddleware_CatchesUnhandledException_Returns500()
{
    // Arrange — provocar una excepción no manejada
    var command = new CreateVacanteCommand { Titulo = "[NULL-REF]" }; // Trigger error
    var content = new StringContent(
        JsonSerializer.Serialize(command),
        Encoding.UTF8,
        "application/json");

    // Act
    var response = await _client.PostAsync("/api/vacantes", content);

    // Assert
    Assert.Equal(HttpStatusCode.InternalServerError, response.StatusCode);
    var error = JsonSerializer.Deserialize<ErrorResponse>(
        await response.Content.ReadAsStringAsync(),
        new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
    Assert.NotNull(error.TraceId); // El error incluye trace para logging
}
```

### 2. Estructura de ErrorResponse

Asume que el middleware devuelve una estructura estándar:

```csharp
public class ErrorResponse
{
    public string Message { get; set; }
    public int StatusCode { get; set; }
    public string? Details { get; set; }
    public string? TraceId { get; set; }
    public Dictionary<string, string[]>? Errors { get; set; } // Para ValidationException
}
```

### 3. Validación de campos específicos

Para `ValidationException` con múltiples errores:

```csharp
[Fact]
public async Task ExceptionMiddleware_ValidationException_ReturnDetailedErrors()
{
    // Arrange
    var command = new CreateVacanteCommand
    {
        Titulo = "", // Vacío
        Descripcion = "", // Vacío
        Salario = -100 // Negativo
    };
    var content = new StringContent(
        JsonSerializer.Serialize(command),
        Encoding.UTF8,
        "application/json");

    // Act
    var response = await _client.PostAsync("/api/vacantes", content);

    // Assert
    Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
    var error = JsonSerializer.Deserialize<ErrorResponse>(
        await response.Content.ReadAsStringAsync(),
        new JsonSerializerOptions { PropertyNameCaseInsensitive = true });

    // Verificar que cada campo tiene error
    Assert.Contains("Titulo", error.Errors.Keys);
    Assert.Contains("Descripcion", error.Errors.Keys);
    Assert.Contains("Salario", error.Errors.Keys);
}
```

---

## Patrones de middleware común

### Exception Handler Middleware (Program.cs)

```csharp
// En Program.cs:
app.UseExceptionHandler(options =>
{
    options.Run(async context =>
    {
        var exceptionHandlerPathFeature = 
            context.Features.Get<IExceptionHandlerPathFeature>();
        
        var exception = exceptionHandlerPathFeature?.Error;
        
        var response = exception switch
        {
            ValidationException vex => new ErrorResponse
            {
                StatusCode = StatusCodes.Status400BadRequest,
                Message = "Validación fallida",
                Errors = vex.Errors.ToDictionary(e => e.PropertyName, e => new[] { e.ErrorMessage })
            },
            NotFoundException nex => new ErrorResponse
            {
                StatusCode = StatusCodes.Status404NotFound,
                Message = nex.Message
            },
            _ => new ErrorResponse
            {
                StatusCode = StatusCodes.Status500InternalServerError,
                Message = "Error interno del servidor",
                TraceId = context.TraceIdentifier
            }
        };

        context.Response.StatusCode = response.StatusCode;
        await context.Response.WriteAsJsonAsync(response);
    });
});
```

**Test correspondiente**:

```csharp
[Fact]
public async Task NotFoundException_MapsTo404()
{
    var response = await _client.GetAsync("/api/vacantes/NO-EXISTE");
    Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
}
```

### Fluent Validation Middleware

Si usas FluentValidation en el pipeline de ASP.NET:

```csharp
[Fact]
public async Task FluentValidationMiddleware_InvalidRequest_ReturnsBadRequestWithErrors()
{
    var command = new CreateVacanteCommand
    {
        Titulo = "", // Falla validator
        Salario = -1 // Falla validator
    };
    
    var content = CreateJsonContent(command);
    var response = await _client.PostAsync("/api/vacantes", content);

    Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
    var body = await response.Content.ReadAsStringAsync();
    
    // Verificar que los errores están documentados
    Assert.Contains("required", body, StringComparison.OrdinalIgnoreCase);
}
```

---

## Logging y Tracing

Si el middleware loguea errores:

```csharp
[Fact]
public async Task ErrorMiddleware_LogsException()
{
    // Arrange
    using var loggerFactory = LoggerFactory.Create(builder =>
        builder.AddConsole().SetMinimumLevel(LogLevel.Debug));

    // Act
    var response = await _client.GetAsync("/api/vacantes/INVALID");

    // Assert
    Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
    // Los logs debería haber registrado la NotFoundException
}
```

---

## Testing de middleware custom

Si tienes un middleware específico (ej: validación de token):

```csharp
// Middleware personalizado:
public class TokenValidationMiddleware
{
    private readonly RequestDelegate _next;

    public TokenValidationMiddleware(RequestDelegate next)
    {
        _next = next;
    }

    public async Task InvokeAsync(HttpContext context)
    {
        var token = context.Request.Headers["Authorization"].ToString();
        
        if (string.IsNullOrEmpty(token))
        {
            context.Response.StatusCode = StatusCodes.Status401Unauthorized;
            await context.Response.WriteAsJsonAsync(new { message = "Token requerido" });
            return;
        }

        await _next(context);
    }
}

// Test del middleware:
[Fact]
public async Task TokenMiddleware_MissingToken_Returns401()
{
    // Arrange
    var request = new HttpRequestMessage(HttpMethod.Get, "/api/vacantes");
    // NO incluir Authorization header

    // Act
    var response = await _client.SendAsync(request);

    // Assert
    Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode);
    var body = JsonSerializer.Deserialize<dynamic>(
        await response.Content.ReadAsStringAsync());
    Assert.Contains("Token requerido", body.ToString());
}

[Fact]
public async Task TokenMiddleware_ValidToken_Proceeds()
{
    // Arrange
    var request = new HttpRequestMessage(HttpMethod.Get, "/api/vacantes");
    request.Headers.Add("Authorization", "Bearer valid-token");

    // Act
    var response = await _client.SendAsync(request);

    // Assert — no debe ser 401, debe continuar al siguiente middleware
    Assert.NotEqual(HttpStatusCode.Unauthorized, response.StatusCode);
}
```

---

## Casos de prueba recomendados

```csharp
public class MiddlewareTests : IClassFixture<TestContextFixture>
{
    private readonly HttpClient _client;

    public MiddlewareTests(TestContextFixture fixture)
    {
        _client = fixture.Client;
    }

    // ✅ Excepciones mapeadas correctamente
    [Theory]
    [InlineData(typeof(ValidationException), HttpStatusCode.BadRequest)]
    [InlineData(typeof(NotFoundException), HttpStatusCode.NotFound)]
    [InlineData(typeof(UnauthorizedException), HttpStatusCode.Unauthorized)]
    [InlineData(typeof(Exception), HttpStatusCode.InternalServerError)]
    public async Task ExceptionMapping_MapsCorrectly(Type exceptionType, HttpStatusCode expected)
    {
        // Arrange — crear request que lance la excepción específica
        // Act
        var response = await _client.PostAsync("/api/test-exception", ...);
        // Assert
        Assert.Equal(expected, response.StatusCode);
    }

    // ✅ ErrorResponse tiene estructura esperada
    [Fact]
    public async Task ErrorResponse_HasRequiredFields()
    {
        var response = await _client.GetAsync("/api/vacantes/NO-EXISTE");
        var error = JsonSerializer.Deserialize<ErrorResponse>(
            await response.Content.ReadAsStringAsync());
        
        Assert.NotNull(error.Message);
        Assert.True(error.StatusCode > 0);
    }

    // ✅ ValidationException lista todos los errores
    [Fact]
    public async Task ValidationException_ListsAllErrors()
    {
        var command = new CreateVacanteCommand { }; // Todos los campos vacíos
        var response = await _client.PostAsync("/api/vacantes", CreateJsonContent(command));
        var error = JsonSerializer.Deserialize<ErrorResponse>(
            await response.Content.ReadAsStringAsync());
        
        Assert.NotEmpty(error.Errors);
        Assert.True(error.Errors.Count >= 3); // Al menos 3 campos con error
    }

    // ✅ Errores no esperados retornan 500 con TraceId
    [Fact]
    public async Task UnexpectedException_Returns500WithTraceId()
    {
        var response = await _client.GetAsync("/api/vacantes/trigger-error");
        
        Assert.Equal(HttpStatusCode.InternalServerError, response.StatusCode);
        var error = JsonSerializer.Deserialize<ErrorResponse>(
            await response.Content.ReadAsStringAsync());
        Assert.NotNull(error.TraceId);
    }
}
```

---

## Integración con DataProvider

En `DataProvider.cs`, incluir datos que provoquen diferentes errores:

```csharp
public static class DataProvider
{
    public static async Task<List<Vacante>> GetVacantesAsync()
    {
        return await Task.FromResult(new List<Vacante>
        {
            new Vacante { Id = "VAC-001", Titulo = "Dev .NET", Salario = 5000 },
            new Vacante { Id = "VAC-002", Titulo = "Dev Frontend", Salario = 4500 }
            // VAC-003 no existe — para probar NotFoundException
        });
    }
}

// Test:
[Fact]
public async Task GetVacante_ExistingId_Returns200()
{
    var response = await _client.GetAsync("/api/vacantes/VAC-001");
    Assert.Equal(HttpStatusCode.OK, response.StatusCode);
}

[Fact]
public async Task GetVacante_NonExistingId_Returns404()
{
    var response = await _client.GetAsync("/api/vacantes/VAC-003");
    Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
}
```

---

## Resumen: Checklist de middleware

- [ ] Exception handler mapea ValidationException → 400
- [ ] Exception handler mapea NotFoundException → 404
- [ ] Exception handler mapea excepciones no conocidas → 500
- [ ] ErrorResponse incluye Message, StatusCode, y TraceId
- [ ] ValidationException lista todos los errores por campo
- [ ] Middleware custom se prueba aisladamente (request sin headers, etc.)
- [ ] Logging funciona y captura excepciones
