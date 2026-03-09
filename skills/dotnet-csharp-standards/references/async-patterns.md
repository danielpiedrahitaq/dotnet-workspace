# Asynchronous Programming and LINQ

## Async/Await Best Practices

### Always Use async/await for I/O

All operations involving I/O (database, HTTP, file system) **MUST** be `async`.

```csharp
// ✅ Async for database calls
public async Task<User?> GetUserByIdAsync(Guid id, CancellationToken cancellationToken = default)
{
    return await _context.Users
        .AsNoTracking()
        .FirstOrDefaultAsync(u => u.Id == id, cancellationToken);
}

// ✅ Async for HTTP calls
public async Task<OrderDetailsDto> FetchOrderDetailsAsync(Guid orderId)
{
    var response = await _httpClient.GetAsync($"/orders/{orderId}");
    response.EnsureSuccessStatusCode();
    return await response.Content.ReadAsAsync<OrderDetailsDto>();
}

// ✅ Async for file I/O
public async Task<string> ReadFileAsync(string path)
{
    using var stream = File.OpenRead(path);
    using var reader = new StreamReader(stream);
    return await reader.ReadToEndAsync();
}

// ❌ NEVER: Blocking calls with .Result or .Wait()
var user = GetUserByIdAsync(id).Result; // Deadlock risk
GetUserByIdAsync(id).Wait(); // Deadlock risk
```

### CancellationToken

Always include `CancellationToken` in async methods to support cancellation.

```csharp
public async Task<List<Order>> GetOrdersAsync(
    Guid customerId,
    CancellationToken cancellationToken = default)
{
    return await _context.Orders
        .Where(o => o.CustomerId == customerId)
        .ToListAsync(cancellationToken);
}

// Handler pattern
public class GetOrdersQueryHandler(ApplicationDbContext context)
    : IRequestHandler<GetOrdersQuery, List<OrderDto>>
{
    public async Task<List<OrderDto>> Handle(
        GetOrdersQuery request,
        CancellationToken cancellationToken)
    {
        return await context.Orders
            .Where(o => o.CustomerId == request.CustomerId)
            .Select(o => new OrderDto(o.Id, o.Total))
            .ToListAsync(cancellationToken);
    }
}
```

### ConfigureAwait

In library code, use `ConfigureAwait(false)` to avoid capturing context.

```csharp
// Library/infrastructure code
public async Task<string> FetchDataAsync(string url)
{
    var response = await _httpClient.GetAsync(url).ConfigureAwait(false);
    return await response.Content.ReadAsStringAsync().ConfigureAwait(false);
}

// Application/UI code: No ConfigureAwait needed (capture context)
public async Task<IActionResult> GetUser(Guid id)
{
    var user = await _mediator.Send(new GetUserQuery(id));
    return Ok(user);
}
```

### Multiple Async Operations

```csharp
// Sequential (when order matters)
var order = await GetOrderAsync(orderId);
var customer = await GetCustomerAsync(order.CustomerId);
var invoice = await GenerateInvoiceAsync(order, customer);

// Parallel (when operations are independent)
var orderTask = GetOrderAsync(orderId);
var customerTask = GetCustomerAsync(customerId);
var productTask = GetProductAsync(productId);

await Task.WhenAll(orderTask, customerTask, productTask);

var order = orderTask.Result;
var customer = customerTask.Result;
var product = productTask.Result;
```

## LINQ Best Practices

### Method-Chain Over Query Syntax

Use method-chain LINQ for consistency.

```csharp
// ✅ Method-chain LINQ
public async Task<List<OrderDto>> GetPendingOrdersAsync()
{
    var pendingOrders = await _context.Orders
        .AsNoTracking()
        .Where(o => o.Status == OrderStatus.Pending)
        .OrderByDescending(o => o.CreatedAt)
        .Select(o => new OrderDto(o.Id, o.CustomerId, o.Total))
        .ToListAsync();
    
    return pendingOrders;
}

// ❌ Query syntax (less consistent)
var orders = (from order in _context.Orders
              where order.Status == OrderStatus.Pending
              select order).ToList();
```

### AsNoTracking for Read-Only Queries

Always use `.AsNoTracking()` for read-only EF Core queries.

```csharp
// ✅ Read-only query
public async Task<List<ProductDto>> GetProductsAsync()
{
    return await _context.Products
        .AsNoTracking() // No change tracking overhead
        .Select(p => new ProductDto(p.Id, p.Name, p.Price))
        .ToListAsync();
}

// ❌ Tracking unnecessary overhead
public async Task<List<ProductDto>> GetProductsAsync()
{
    return await _context.Products // Tracking enabled by default
        .Select(p => new ProductDto(p.Id, p.Name, p.Price))
        .ToListAsync();
}
```

### Filter Early

Apply filters as early as possible to reduce data processing.

```csharp
// ✅ Filter early
var activeUsers = await _context.Users
    .Where(u => u.IsActive) // Filter first
    .OrderBy(u => u.LastName)
    .Select(u => new UserDto(u.Id, u.FullName))
    .ToListAsync();

// ❌ Filter late (processes more data)
var activeUsers = await _context.Users
    .OrderBy(u => u.LastName)
    .Select(u => new UserDto(u.Id, u.FullName))
    .Where(dto => dto.IsActive) // Too late
    .ToListAsync();
```

### Projections with Select

Use projections to fetch only needed data.

```csharp
// ✅ Project to DTO
public async Task<List<OrderSummaryDto>> GetOrderSummariesAsync()
{
    return await _context.Orders
        .AsNoTracking()
        .Select(o => new OrderSummaryDto(
            o.Id,
            o.CustomerId,
            o.Total,
            o.Status
        ))
        .ToListAsync();
}

// ❌ Fetch entire entities
public async Task<List<Order>> GetOrdersAsync()
{
    return await _context.Orders
        .Include(o => o.Items) // Unnecessary data
        .ToListAsync();
}
```

### Avoid Multiple Enumerations

Materialize queries when needed multiple times.

```csharp
// ✅ Materialize once
var orders = await _context.Orders
    .Where(o => o.Status == OrderStatus.Pending)
    .ToListAsync(); // Materialize

var totalCount = orders.Count;
var totalAmount = orders.Sum(o => o.Total);

// ❌ Multiple database queries
var ordersQuery = _context.Orders.Where(o => o.Status == OrderStatus.Pending);
var totalCount = await ordersQuery.CountAsync(); // Query 1
var totalAmount = await ordersQuery.SumAsync(o => o.Total); // Query 2
```

### Common LINQ Patterns

```csharp
// Any - Check existence
var hasOrders = await _context.Orders
    .AnyAsync(o => o.CustomerId == customerId);

// FirstOrDefault - Get first match or null
var order = await _context.Orders
    .FirstOrDefaultAsync(o => o.Id == orderId);

// SingleOrDefault - Ensure only one match
var user = await _context.Users
    .SingleOrDefaultAsync(u => u.Email == email);

// Distinct - Remove duplicates
var customerIds = await _context.Orders
    .Select(o => o.CustomerId)
    .Distinct()
    .ToListAsync();

// GroupBy - Group data
var ordersByStatus = await _context.Orders
    .GroupBy(o => o.Status)
    .Select(g => new { Status = g.Key, Count = g.Count() })
    .ToListAsync();

// Skip/Take - Pagination
var orders = await _context.Orders
    .OrderByDescending(o => o.CreatedAt)
    .Skip((page - 1) * pageSize)
    .Take(pageSize)
    .ToListAsync();
```

## Exception Handling in Async Code

```csharp
// ✅ Specific exceptions
public async Task<Order> ProcessOrderAsync(Guid orderId)
{
    try
    {
        return await _repository.GetByIdAsync(orderId);
    }
    catch (SqlException ex)
    {
        _logger.LogError(ex, "Database error for order {OrderId}", orderId);
        throw new DataAccessException("Failed to fetch order", ex);
    }
    catch (TimeoutException ex)
    {
        _logger.LogWarning(ex, "Query timeout for order {OrderId}", orderId);
        throw;
    }
}

// ❌ Catching Exception (too broad)
try
{
    await ProcessOrderAsync(orderId);
}
catch (Exception ex) // Too broad
{
    _logger.LogError(ex, "Error");
}
```
