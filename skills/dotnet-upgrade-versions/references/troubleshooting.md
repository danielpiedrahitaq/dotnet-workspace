# Troubleshooting - Soluciones a Problemas Comunes

Esta guía cubre problemas frecuentes encontrados durante migraciones a .NET 10 y sus soluciones.

## Fase 1: Upgrade Base

### "Paquete X no tiene versión compatible con .NET 10"

**Síntoma**: `dotnet restore` falla con error de incompatibilidad de TFM.

**Causa**: Un paquete NuGet que usa como dependencia no ofrece soporte para `net10.0`.

**Solución**:

1. Verificar en nuget.org si existe una versión más nueva que soporte .NET 10:
   ```bash
   dotnet package search <paquete> --exact
   ```

2. Si existe versión compatible, actualizar:
   ```bash
   dotnet add package <paquete> --version <version_compatible>
   ```

3. Si NO existe versión compatible:
   - **Opción A**: Investigar si existe alternativa mantenida
   - **Opción B**: Mantener el paquete en una versión anterior que compile en .NET 10
   - **Opción C**: Remplacer la funcionalidad con código propio o librería alternativa

**Ejemplo real**: `Owin` no soporta .NET 10 → migrar a ASP.NET Core middleware nativo o `Microsoft.AspNetCore.Owin`.

---

### "dotnet build falla después de actualizar TFM"

**Síntoma**: Errores de compilación tras cambiar a `net10.0`.

**Causa**: APIs removidas o renombradas en .NET 10.

**Solución**:

1. Leer el error completo — usualmente indica qué API fue removida
2. Consultar [.NET Breaking Changes](https://docs.microsoft.com/en-us/dotnet/core/compatibility/) para tu versión
3. Buscar patrón de reemplazo:
   ```csharp
   // Antes (.NET 8)
   var task = Task.Factory.StartNew(() => { ... });
   
   // Después (.NET 10)
   var task = Task.Run(() => { ... });
   ```

4. Si el cambio es extenso, aplicar por proyecto (no todos a la vez)

---

### "Dockerfile dice 'aspnet:10.0 image not found'"

**Síntoma**: Docker build falla con imagen base inexistente.

**Causa**: Confundir versión de imagen Docker con versión de .NET.

**Solución**:

- Verificar que uses imágenes oficiales de Microsoft:
  ```dockerfile
  # ✓ Correcto
  FROM mcr.microsoft.com/dotnet/aspnet:10.0
  FROM mcr.microsoft.com/dotnet/sdk:10.0
  
  # ✗ Incorrecto (no existen estas versiones)
  FROM aspnet:10.0
  FROM dotnet:10.0
  ```

- Si la imagen sigue sin existir, es posible que .NET 10 aún no tenga imagen Alpine/Windows específica — usa la imagen general hasta que esté disponible.

---

## Fase 2: NuGet Completo

### "Conflicto de versiones transitivas de paquetes"

**Síntoma**: Error tipo `Could not resolve PackageX version Y due to conflict with PackageZ`.

**Causa**: Dos dependencias requieren versiones incompatibles del mismo paquete.

**Solución**:

1. Usar `dotnet list package --include-transitive` para ver el árbol completo
2. Identificar cuál paquete introduce la versión conflictiva:
   ```bash
   dotnet package search <paquete> --exact --prerelease
   ```

3. Actualizar uno de los paquetes principales a una versión que resuelva el conflicto:
   ```bash
   dotnet add package PackageA --version X.Y.Z  # que incluya versión compatible de dependency
   ```

4. Si el conflicto es irsoluble, esperar a que ambas dependencias se actualicen (documentar bloqueante)

---

### "Paquete tiene vulnerabilidad conocida"

**Síntoma**: `dotnet list package --vulnerable` muestra CVEs.

**Causa**: Paquete tiene parche de seguridad disponible.

**Solución**:

1. Actualizar a versión parche:
   ```bash
   dotnet add package <paquete> --version <version_parche>
   ```

2. Si no es posible actualizar sin breaking changes, documentar el riesgo y crear ticket para migración

---

## Fase 3: Serialización (Newtonsoft.Json → System.Text.Json)

### "No puedo encontrar equivalente para [JsonConverter] personalizado"

**Síntoma**: Tienes un `JsonConverter` de Newtonsoft que System.Text.Json no tiene equivalente directo.

**Causa**: System.Text.Json es más estricto; algunos patrones de Newtonsoft no se trasladan directamente.

**Solución**:

1. Para converters simple (ej: parsing custom):
   ```csharp
   // Newtonsoft
   public class DateTimeConverter : JsonConverter {
       public override object ReadJson(...) { ... }
   }
   
   // System.Text.Json
   public class DateTimeJsonConverter : JsonConverter<DateTime> {
       public override DateTime Read(ref Utf8JsonReader reader, ...) { ... }
   }
   ```

2. Para converters complejos con lógica de negocio:
   - Considerar si la lógica puede moverse a un helper método
   - O mantener Newtonsoft solo para ese caso (híbrido temporal)

3. Documentar y planificar migración en fase posterior si es caso especial

---

### "ReferenceLoopHandling infinito con System.Text.Json"

**Síntoma**: Error `System.Text.Json does not support self-referential types`.

**Causa**: System.Text.Json no soporta referencias circulares por defecto.

**Solución**:

1. Opción A — Usar `[JsonIgnore]` en propiedades circulares:
   ```csharp
   public class Node {
       public int Id { get; set; }
       [JsonIgnore]
       public Node Parent { get; set; }  // Ignorar para evitar ciclo
   }
   ```

2. Opción B — Usar DTO sin referencias circulares (recomendado):
   ```csharp
   public class NodeDto {
       public int Id { get; set; }
       // Sin referencias circulares
   }
   ```

3. Opción C — Implementar `ReferenceHandler` personalizado (avanzado):
   ```csharp
   var options = new JsonSerializerOptions { ReferenceHandler = ReferenceHandler.Preserve };
   ```

---

## Fase 4: MediatR → WolverineFx

### "Send() vs PublishAsync() — ¿cuál usar?"

**Síntoma**: No está claro si reemplazar `mediator.Send()` por `messageBus.InvokeAsync()` o `PublishAsync()`.

**Regla**: 
- **Send()** espera **una respuesta** del handler (Command/Query) → usa **InvokeAsync()**
- **Publish()** es **fire-and-forget** (Notification) → usa **PublishAsync()**

**Ejemplo**:
```csharp
// MediatR
var result = await _mediator.Send(new GetUserQuery(userId));  // Espera respuesta
await _mediator.Publish(new UserCreatedNotification(user));   // Fire-and-forget

// Wolverine
var result = await _messageBus.InvokeAsync<GetUserQuery, UserDto>(query);  // Respuesta
await _messageBus.PublishAsync(notification);  // Fire-and-forget
```

---

### "Pipeline behavior de MediatR no tiene equivalente en Wolverine"

**Síntoma**: Tienes un behavior personalizado (ej: validación, logging) que no existe en Wolverine.

**Causa**: Wolverine usa middleware; la arquitectura es diferente.

**Solución**:

1. Documentar qué hace el behavior:
   - Validación → migrar a FluentValidation en handler
   - Logging/Tracing → migrar a middleware de Wolverine
   - Transacciones → usar UnitOfWork pattern

2. Ejemplo — ValidationBehavior:
   ```csharp
   // MediatR
   public class ValidationBehavior<TRequest, TResponse> : IPipelineBehavior<TRequest, TResponse> {
       public async Task<TResponse> Handle(...) {
           var validationResult = await _validator.ValidateAsync(request);
           if (!validationResult.IsValid) throw new ValidationException(...);
       }
   }
   
   // Wolverine → Middleware
   public class ValidationMiddleware {
       public async Task Handle(IMessage message) {
           var result = await _validator.ValidateAsync(message);
           if (!result.IsValid) throw new ValidationException(...);
       }
   }
   ```

---

## Fase 5: AutoMapper → LINQ

### "ProjectTo no funciona con mi query — necesito materializar en memoria"

**Síntoma**: `query.ProjectTo<DTO>()` genera SQL inválido.

**Causa**: AutoMapper no puede traducir cierta lógica a SQL (cálculos complejos, llamadas a funciones C#).

**Solución**:

1. Opción A — Simplificar el mapping para que sea SQL-traducible:
   ```csharp
   // ✗ No funciona (ToUpper() no se traduce bien en EF Core 8)
   .ProjectTo<UserDto>(cfg => cfg.PropertyMap.SourcePropertyMap = u => u.Name.ToUpper())
   
   // ✓ Funciona
   .Select(u => new UserDto { Name = u.Name.ToUpper() })  // LINQ directo
   ```

2. Opción B — Materializar solo cuando sea necesario:
   ```csharp
   var users = await dbContext.Users.ToListAsync();  // Traer a memoria
   var dtos = users.Select(u => new UserDto { ... }).ToList();  // Mapear en C#
   ```

3. Opción C — Mantener AutoMapper solo para ciertos mappings complejos (solución temporal):
   ```csharp
   // Fases 5+ → Migrar progresivamente los complejos
   ```

---

### "Mapping inverso con ReverseMap — cómo hacerlo con LINQ"

**Síntoma**: AutoMapper `CreateMap<A, B>().ReverseMap()` no tiene equivalente en LINQ.

**Causa**: LINQ requiere mapeos explícitos en ambas direcciones.

**Solución**:

```csharp
// AutoMapper (bidirecional)
_mapper.CreateMap<User, UserDto>().ReverseMap();

// LINQ (explícito en ambas direcciones)
// User → UserDto
public static UserDto ToDto(this User user) => new UserDto {
    Id = user.Id,
    Name = user.Name
};

// UserDto → User
public static User ToEntity(this UserDto dto) => new User {
    Id = dto.Id,
    Name = dto.Name
};
```

---

### "Custom resolver en AutoMapper — cómo migrarlo"

**Síntoma**: Tienes `CustomResolver` que aplica lógica durante mapeo.

**Causa**: Los resolvers personalizados no existen en LINQ directo.

**Solución**:

```csharp
// AutoMapper
public class UserResolver : IValueResolver<User, UserDto, string> {
    public string Resolve(User source, UserDto destination, string destMember, ...) {
        return source.FirstName + " " + source.LastName;  // Lógica compleja
    }
}

// LINQ
public static UserDto ToDto(this User user) => new UserDto {
    FullName = $"{user.FirstName} {user.LastName}"  // Lógica inline
};

// O con método helper
public static string GetFullName(string firstName, string lastName) => 
    $"{firstName} {lastName}";
```

---

## Tests

### "Mocks de IMediator/IMapper rompen tras migración"

**Síntoma**: Tests fallan porque IMediator/IMapper ya no existen.

**Solución**:

```csharp
// Antes (MediatR)
var mockMediator = new Mock<IMediator>();
mockMediator.Setup(m => m.Send(It.IsAny<GetUserQuery>(), default))
    .ReturnsAsync(expectedUser);

// Después (Wolverine)
var mockMessageBus = new Mock<IMessageBus>();
mockMessageBus.Setup(m => m.InvokeAsync<GetUserQuery, UserDto>(It.IsAny<GetUserQuery>()))
    .ReturnsAsync(expectedUser);
```

---

## Validación Final

### "dotnet test falla con errores extraños post-migración"

**Síntoma**: Tests que pasaban ahora fallan sin razón obvia.

**Causa**: Cambios en comportamiento de .NET 10, dependencias, o configuración de tests.

**Solución**:

1. Ejecutar un test individual en verbose:
   ```bash
   dotnet test --filter "TestName" --verbosity detailed
   ```

2. Leer el error completo — usualmente indica:
   - Dependencia no encontrada
   - Comportamiento de API cambió
   - Configuración de DI rota

3. Si es behavior de .NET 10, consultar [.NET 10 Breaking Changes](https://docs.microsoft.com/en-us/dotnet/core/compatibility/10.0)

4. Aplicar fix y ejecutar nuevamente

---

## Checklist de Validación Post-Migración

Antes de dar la migración por completada:

- [ ] `dotnet restore` sin errores
- [ ] `dotnet build` sin warnings/errors
- [ ] `dotnet test` con cobertura >= 80% (si aplica)
- [ ] Aplicación se inicia sin errores en runtime
- [ ] Dockerfiles se construyen y corren sin errors
- [ ] Endpoints/APIs responden correctamente
- [ ] No hay referencias a librerías removidas en código
- [ ] Tests de integración pasan contra BD real (si aplica)
