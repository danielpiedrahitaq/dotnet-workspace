# Code Style and Organization

## Naming Conventions

| Element | Convention | Example |
|---------|-----------|---------|
| **Classes, Structs, Records** | PascalCase | `OrderService`, `CreateUserCommand`, `UserDto` |
| **Methods** | PascalCase | `GetUserById()`, `CalculateTotal()` |
| **Properties** | PascalCase | `OrderId`, `CustomerName` |
| **Public Constants** | PascalCase | `MaxRetries`, `DefaultTimeout` |
| **Method Parameters** | camelCase | `userId`, `customerEmail` |
| **Local Variables** | camelCase | `result`, `totalAmount` |
| **Private Fields** | _camelCase | `_logger`, `_repository` |
| **Namespaces** | PascalCase | `MyCompany.Orders.Application` |
| **Async Methods** | Verb + "Async" | `GetUserAsync()`, `ProcessOrderAsync()` |

## File Organization

### File-Scoped Namespaces

Use file-scoped namespaces (no braces).

```csharp
using Microsoft.EntityFrameworkCore;
using MyCompany.Orders.Domain;
using MyCompany.Shared.Extensions;

namespace MyCompany.Orders.Application.Commands;

public record CreateOrderCommand(Guid CustomerId, List<OrderLine> Lines) : IRequest<Guid>;
```

### Using Directives

Place `using` directives at the **top of the file**, outside the namespace.

```csharp
// ✅ At top of file
using System;
using System.Collections.Generic;
using Microsoft.Extensions.Logging;

namespace MyCompany.Orders;

public class OrderService { }

// ❌ Inside namespace
namespace MyCompany.Orders
{
    using System;
    using Microsoft.Extensions.Logging;
    
    public class OrderService { }
}
```

### One Class Per File

Each public type gets its own file. The file name matches the type name.

- `OrderService.cs` → `public class OrderService`
- `CreateOrderCommand.cs` → `public record CreateOrderCommand`
- `UserDto.cs` → `public record UserDto`

## Code Formatting

### Indentation and Spacing

- Use **4 spaces** for indentation (never tabs)
- Maximum line length: ~120 characters
- One statement per line
- One declaration per line

```csharp
// ✅ Proper spacing
public class OrderService
{
    private readonly IOrderRepository _repository;
    private readonly ILogger<OrderService> _logger;
    
    public OrderService(IOrderRepository repository, ILogger<OrderService> logger)
    {
        _repository = repository;
        _logger = logger;
    }
    
    public async Task<Order> GetOrderAsync(Guid id)
    {
        _logger.LogInformation("Fetching order {OrderId}", id);
        return await _repository.GetByIdAsync(id);
    }
}

// ❌ Poor spacing
public class OrderService{
private readonly IOrderRepository _repository;private readonly ILogger<OrderService> _logger;
public OrderService(IOrderRepository repository,ILogger<OrderService> logger){_repository=repository;_logger=logger;}
}
```

### Brace Style - Allman

Opening brace on its own line.

```csharp
// ✅ Allman style
public class OrderService
{
    public async Task<Order> GetOrderAsync(Guid id)
    {
        if (id == Guid.Empty)
        {
            throw new ArgumentException("Order ID cannot be empty");
        }
        
        return await _repository.GetByIdAsync(id);
    }
}

// ❌ K&R style (avoid)
public class OrderService {
    public async Task<Order> GetOrderAsync(Guid id) {
        if (id == Guid.Empty) {
            throw new ArgumentException("Order ID cannot be empty");
        }
        return await _repository.GetByIdAsync(id);
    }
}
```

### Blank Lines

- One blank line between method definitions
- One blank line between logical sections within a method
- No multiple consecutive blank lines

```csharp
public class OrderProcessor
{
    private readonly IOrderRepository _repository;
    
    public OrderProcessor(IOrderRepository repository)
    {
        _repository = repository;
    }
    
    public async Task ProcessAsync(Order order)
    {
        var isValid = ValidateOrder(order);
        if (!isValid)
            return;
        
        await _repository.UpdateAsync(order);
        await NotifyCustomerAsync(order.CustomerId);
    }
    
    private bool ValidateOrder(Order order)
    {
        return order.Items.Any();
    }
}
```

## Comments and Documentation

### Inline Comments

Use single-line comments (`//`) sparingly. Code should be self-documenting. Comments explain **why**, not **what**.

```csharp
// ✅ Explains non-obvious business rule
public decimal CalculateShipping(Order order)
{
    // Free shipping for orders over $100 to encourage larger purchases
    if (order.Total > 100m)
        return 0m;
    
    return order.Total * 0.05m;
}

// ❌ States the obvious
public decimal CalculateTotal(Order order)
{
    decimal total = 0; // Set total to zero
    
    // Loop through each item
    foreach (var item in order.Items)
    {
        total += item.Price; // Add price to total
    }
    
    return total; // Return the total
}
```

### XML Documentation Comments

Use XML comments for public APIs.

```csharp
/// <summary>
/// Retrieves an order by its unique identifier.
/// </summary>
/// <param name="id">The order ID</param>
/// <param name="cancellationToken">Cancellation token</param>
/// <returns>The order if found, null otherwise</returns>
/// <exception cref="ArgumentException">Thrown when id is empty</exception>
public async Task<Order?> GetOrderAsync(Guid id, CancellationToken cancellationToken = default)
{
    if (id == Guid.Empty)
        throw new ArgumentException("Order ID cannot be empty", nameof(id));
    
    return await _repository.GetByIdAsync(id, cancellationToken);
}
```

### TODO Comments

Use TODO for temporary code or future improvements.

```csharp
// TODO: Implement caching layer
public async Task<User> GetUserAsync(Guid id)
{
    return await _repository.GetByIdAsync(id);
}

// TODO: Extract to configuration
private const int MaxRetries = 3;
```

## Security and Data Protection

### Never Log Sensitive Data

**NEVER** log PII, credentials, tokens, secrets.

```csharp
// ✅ Safe logging
_logger.LogInformation("User login attempt for email {Email}", "***@***.***");
_logger.LogInformation("Processing payment for order {OrderId}", orderId);

// ❌ NEVER log sensitive data
_logger.LogInformation("User {Email} password is {Password}", email, password);
_logger.LogInformation("API key: {ApiKey}", apiKey);
_logger.LogInformation("Credit card: {CardNumber}", cardNumber);
```

### Sanitize Inputs

Validate and escape user input.

```csharp
// ✅ Parameterized query (Entity Framework)
var user = await _context.Users
    .Where(u => u.Email == userEmail) // Safe from SQL injection
    .FirstOrDefaultAsync();

// ✅ Input validation
public record CreateUserCommand(string Email, string Name)
{
    public CreateUserCommand Sanitize()
    {
        var sanitizedEmail = Email.Trim().ToLowerInvariant();
        var sanitizedName = Name.Trim();
        return this with { Email = sanitizedEmail, Name = sanitizedName };
    }
}

// ❌ String concatenation in SQL (SQL injection risk)
var sql = $"SELECT * FROM Users WHERE Email = '{userEmail}'";
```

## Member Order

Organize class members in this order:

1. Constants
2. Static fields
3. Fields
4. Constructors
5. Properties
6. Methods (public first, then private)
7. Nested types

```csharp
public class OrderService
{
    // 1. Constants
    private const int MaxRetries = 3;
    
    // 2. Static fields
    private static readonly TimeSpan Timeout = TimeSpan.FromSeconds(30);
    
    // 3. Fields
    private readonly IOrderRepository _repository;
    private readonly ILogger<OrderService> _logger;
    
    // 4. Constructor
    public OrderService(IOrderRepository repository, ILogger<OrderService> logger)
    {
        _repository = repository;
        _logger = logger;
    }
    
    // 5. Properties
    public int RetryCount { get; private set; }
    
    // 6. Public methods
    public async Task<Order> GetOrderAsync(Guid id)
    {
        return await GetOrderWithRetryAsync(id);
    }
    
    // 7. Private methods
    private async Task<Order> GetOrderWithRetryAsync(Guid id)
    {
        return await _repository.GetByIdAsync(id);
    }
}
```
