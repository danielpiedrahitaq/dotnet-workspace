---
inclusion: fileMatch
fileMatchPattern: "**/*.cs"
---

# C# Coding Standards (.NET 10 / C# 14)

These conventions apply automatically when working with any C# source file.

## Target Platform

| Element | Target | C# Version |
|---------|--------|------------|
| Framework | `net10.0` | C# 14 |
| Nullable | Enabled | Required |

## Type Safety

- Declare types explicitly. Use `var` only when the type is obvious from the right-hand side (`var list = new List<int>()`)
- Enable nullable reference types. Use `?` for nullable references: `string?`, `User?`
- Use `??` and `?.` operators appropriately

## Immutability

- Use `record` for DTOs, Commands, Queries, Events
- Use `init` properties (not `set`) for immutable data
- Use `private set` only for controlled mutations
- Default to `internal sealed` classes

```csharp
public record CreateUserCommand(string Email, string FullName, int Age);
public record UserDto(Guid Id, string Email, string FullName);
```

## Dependency Injection

- Use primary constructors for all DI
- Inject interfaces, not concrete types

```csharp
public class OrderService(
    IOrderRepository repository,
    ILogger<OrderService> logger)
{
    public async Task<Order> GetAsync(Guid id)
    {
        logger.LogInformation("Fetching {OrderId}", id);
        return await repository.GetByIdAsync(id);
    }
}
```

## Async Operations

- Use `async`/`await` for ALL I/O (database, HTTP, file system)
- Include `CancellationToken` parameter in async methods
- NEVER use `.Result`, `.Wait()`, or `.GetAwaiter().GetResult()` (deadlock risk)

## Naming Conventions

| Element | Convention | Example |
|---------|-----------|---------|
| Classes/Records/Methods/Properties | PascalCase | `OrderService`, `GetUser()` |
| Parameters/Variables | camelCase | `userId`, `customerEmail` |
| Private Fields | _camelCase | `_logger`, `_repository` |
| Async Methods | Verb + "Async" | `GetUserAsync()`, `ProcessAsync()` |

## File Organization

- Use file-scoped namespaces (no braces)
- Place `using` directives at top of file
- One class per file (filename = classname)

```csharp
using Microsoft.EntityFrameworkCore;
using MyCompany.Orders.Domain;

namespace MyCompany.Orders.Application;

public record CreateOrderCommand(Guid CustomerId, List<OrderLine> Lines);
```

## Member Order

1. Constants
2. Static fields
3. Fields
4. Constructors
5. Properties
6. Methods (public first, then private)
7. Nested types

## Code Formatting

- 4 spaces for indentation (never tabs)
- Allman brace style (opening brace on its own line)
- One blank line between method definitions
- Max line length ~120 characters

## Security (NEVER violate)

- NEVER log PII, credentials, or tokens
- NEVER use string concatenation for SQL queries
- NEVER catch generic `Exception` without rethrowing (use specific exceptions)

## Modern C# Features to Prefer

- Primary constructors for DI
- Collection expressions: `int[] numbers = [1, 2, 3]`
- Raw string literals for multi-line strings: `"""`
- Pattern matching with `switch` expressions
- `using` declarations (no braces needed)
- `required` keyword for mandatory properties
- Extension members (C# 14): extend types with properties and static members, not just methods
- Spread operator in collections: `[..existing, newItem]`
