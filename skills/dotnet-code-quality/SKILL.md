---
name: dotnet-code-quality
description: "Code quality, SonarQube compliance, and performance optimization for .NET. Use when reviewing or refactoring code for cyclomatic complexity, implementing caching strategies, ensuring SonarQube rule compliance, applying SOLID principles, identifying code smells, or optimizing performance. Do NOT use for basic C# syntax (covered by steering) or architectural patterns (covered by dotnet-architecture)."
---

# Code Quality Standards

## Critical Rules (MUST Follow)

### Cyclomatic Complexity

**MUST:**
- Immediately refactor any method with complexity > **10-15**
- Break down complex methods into smaller, focused methods
- Use early returns to reduce nesting
- Extract complex conditions into well-named methods

**For refactoring examples:**  
→ See [references/refactoring-examples.md](references/refactoring-examples.md)

### EF Core Performance (Quick Reference)

When reviewing EF Core code for performance issues, flag:
- Missing `AsNoTracking()` on read-only queries
- Missing projections (`Select`) — fetching full entities for display
- Missing pagination on unbounded queries
- N+1 queries (missing `Include` or missing projection)

For detailed EF Core patterns, defer to the `dotnet-architecture` skill.

## SonarQube Integration

- Code must comply with **SonarQube/SonarCloud** rules
- Integrate with CI/CD for automatic analysis  
- Maintain passing quality gates for production
- Configure analyzers in `.editorconfig`

```ini
[*.cs]
dotnet_diagnostic.CA1806.severity = warning
dotnet_diagnostic.S1541.severity = warning # Complexity warning
```

## Caching Strategies

Implement caching for frequently accessed, rarely changing data.

```csharp
public class CachedUserService(IMemoryCache cache, IUserRepository repository)
{
    public async Task<User> GetUserAsync(int userId)
    {
        var cacheKey = $"user_{userId}";
        
        if (!cache.TryGetValue(cacheKey, out User user))
        {
            user = await repository.GetByIdAsync(userId);
            
            var options = new MemoryCacheEntryOptions()
                .SetSlidingExpiration(TimeSpan.FromMinutes(5))
                .SetAbsoluteExpiration(TimeSpan.FromHours(1));
            
            cache.Set(cacheKey, user, options);
        }
        
        return user;
    }
}
```

**Consider:**
- Distributed caching (Redis) for multi-instance deployments
- Appropriate cache expiration policies
- Cache invalidation strategies

## SOLID Principles

- **Single Responsibility**: One class, one reason to change
- **Open/Closed**: Open for extension, closed for modification
- **Liskov Substitution**: Subtypes must be substitutable for base types
- **Interface Segregation**: Many specific interfaces over one general
- **Dependency Inversion**: Depend on abstractions, not concretions

## Code Smells to Avoid

- God objects (large classes doing too much)
- Long methods (> 20-30 lines)
- Long parameter lists (> 3-4 parameters)
- Duplicate code
- Dead code
- Feature envy (excessive coupling)

**For God Class refactoring examples:**  
→ See [refactoring-examples.md](references/refactoring-examples.md) (section: God Class Refactoring)

## Performance Considerations

- Use `StringBuilder` for string concatenation in loops
- Use `ValueTask<T>` for frequently called async methods
- Use `struct` for small, immutable types
- Avoid unnecessary boxing/unboxing
- Profile before optimizing (avoid premature optimization)

## Health Checks

- **Omit during initial setup**: Do not implement health checks initially
- Add health checks when application matures and requires monitoring

## Gotchas

- SonarQube cuenta complejidad ciclomática por branch (`if`, `else`, `case`, `&&`, `||`, `catch`, ternario). Un switch con 12 cases ya supera el umbral sin que el método "se vea" largo.
- `IMemoryCache` no es thread-safe para la operación get-or-create. Usá `GetOrCreateAsync` en vez del patrón manual `TryGetValue` + `Set` para evitar race conditions que crean el valor dos veces.
- "Premature optimization" no es excusa para ignorar problemas obvios. Si hacés `ToList()` dentro de un `foreach` que se ejecuta N veces, eso es O(N²) y se nota en producción.
- `ValueTask<T>` solo da beneficio real si el método retorna sincrónicamente la mayoría del tiempo (ej: cache hit). Si siempre va a la DB, usá `Task<T>` normal.
- Las reglas de SonarQube en `.editorconfig` solo funcionan si el analyzer correspondiente está instalado como paquete NuGet. El `.editorconfig` solo configura severidad, no instala el análisis.
