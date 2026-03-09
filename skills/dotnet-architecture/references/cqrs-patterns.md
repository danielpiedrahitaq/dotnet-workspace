# CQRS: Command and Query Patterns

## Commands

A command represents an **intent to change state**.

### Command Design Principles

- **Naming:** Use imperative verbs (e.g., `CreateUserCommand`, `UpdateOrderCommand`, `CancelOrderCommand`).
- **Immutability:** Make commands immutable (use `record` type).
- **Return type:** Commands typically return `void` (fire-and-forget) or a result object (identity, confirmation, etc.).
- **Validation:** Validate command structure but not business rules; business rules are enforced in handlers or domain models.

### Command Examples

```csharp
// Simple command returning ID
public record CreateUserCommand(string Email, string Name);

// Command with complex data
public record CreateOrderCommand(
    Guid CustomerId,
    List<OrderLineDto> Lines,
    string ShippingAddress);

// Command fire-and-forget (use bus.PublishAsync)
public record UpdateUserEmailCommand(Guid UserId, string NewEmail);

// Command with result object
public record ProcessPaymentCommand(
    Guid OrderId,
    string PaymentMethod);

public record PaymentResult(bool Success, string TransactionId, string Message);
```

### Command Handlers

Command handlers orchestrate state changes and coordinate between domain and infrastructure.

```csharp
public class CreateUserCommandHandler(
    IUserRepository userRepository,
    IUnitOfWork unitOfWork)
{
    public async Task<Guid> Handle(CreateUserCommand command, CancellationToken ct)
    {
        // Create domain entity
        var user = new User(
            new Email(command.Email),
            command.Name);

        // Persist via repository
        await userRepository.AddAsync(user, ct);
        await unitOfWork.SaveChangesAsync(ct);

        return user.UserId;
    }
}
```

### Complex Command Handler Example

```csharp
public class CreateOrderCommandHandler(
    IOrderRepository orderRepository,
    ICustomerRepository customerRepository,
    IProductRepository productRepository,
    IUnitOfWork unitOfWork)
{
    public async Task<Guid> Handle(CreateOrderCommand command, CancellationToken ct)
    {
        // Fetch required aggregates
        var customer = await customerRepository.GetByIdAsync(command.CustomerId, ct)
            ?? throw new NotFoundException($"Customer {command.CustomerId} not found");

        // Build order lines
        var orderLines = new List<OrderLine>();
        foreach (var lineDto in command.Lines)
        {
            var product = await productRepository.GetByIdAsync(lineDto.ProductId, ct)
                ?? throw new NotFoundException($"Product {lineDto.ProductId} not found");

            orderLines.Add(new OrderLine(product, lineDto.Quantity));
        }

        // Create aggregate using factory method
        var order = Order.CreateNew(customer, orderLines);
        order.SetShippingAddress(new Address(command.ShippingAddress));

        // Persist and commit
        await orderRepository.AddAsync(order, ct);
        await unitOfWork.SaveChangesAsync(ct);

        return order.OrderId;
    }
}
```

### Command Handler with Domain Service

```csharp
public class ApplyDiscountCommandHandler(
    IOrderRepository orderRepository,
    IPricingService pricingService,
    IUnitOfWork unitOfWork)
{
    public async Task Handle(ApplyDiscountCommand command, CancellationToken ct)
    {
        var order = await orderRepository.GetByIdAsync(command.OrderId, ct)
            ?? throw new NotFoundException("Order not found");

        var policy = new PromotionPolicy(command.DiscountCode);

        // Use domain service for complex calculation
        var newTotal = pricingService.CalculateOrderTotal(order, policy);

        order.ApplyDiscount(newTotal);

        await orderRepository.UpdateAsync(order, ct);
        await unitOfWork.SaveChangesAsync(ct);
    }
}
```

## Queries

A query represents a **request for data with no side effects**.

### Query Design Principles

- **Naming:** Use nouns (e.g., `GetUserByIdQuery`, `ListOrdersQuery`).
- **Immutability:** Make queries immutable (use `record` type).
- **Return type:** Always returns a result (DTO or list).
- **No mutations:** Queries must never modify state. Use read-only data access patterns (`.AsNoTracking()`).

### Query Examples

```csharp
// Single entity query
public record GetUserByIdQuery(Guid UserId);

// List query
public record ListOrdersQuery;

// Filtered list query
public record GetOrdersByCustomerQuery(
    Guid CustomerId,
    DateTime? FromDate,
    DateTime? ToDate);

// Paginated query
public record SearchProductsQuery(
    string SearchTerm,
    int Page,
    int PageSize);

public record PaginatedResult<T>(
    List<T> Items,
    int TotalCount,
    int Page,
    int PageSize);
```

### Query Handlers

Query handlers fetch and project data into DTOs.

```csharp
public class GetUserByIdQueryHandler(IUserRepository userRepository)
{
    public async Task<UserDto> Handle(GetUserByIdQuery query, CancellationToken ct)
    {
        var user = await userRepository.GetByIdAsync(query.UserId, ct)
            ?? throw new NotFoundException($"User {query.UserId} not found");

        return new UserDto(
            user.UserId,
            user.Email.Value,
            user.Name,
            user.CreatedAt);
    }
}
```

## Handler Responsibilities

### Command Handler Responsibilities

- Orchestrate state changes
- Invoke domain logic
- Persist changes via repositories
- Use Unit of Work for transactions
- Return identifiers or confirmation results
- Handle domain events (if applicable)

### Query Handler Responsibilities

- Fetch and project data into DTOs
- Apply filters and sorting
- Use read-only access (AsNoTracking)
- Optimize for performance (select only needed fields)
- Handle pagination when appropriate
- Never modify state

### Keep Handlers Thin

Complex domain logic belongs in domain models, not handlers.

**Bad:**

```csharp
public async Task<Guid> Handle(CreateOrderCommand command, CancellationToken ct)
{
    var order = new Order();
    order.OrderId = Guid.NewGuid();
    order.Status = OrderStatus.Pending;

    // Business logic in handler (BAD!)
    if (command.Lines.Count == 0)
        throw new Exception("Must have lines");

    foreach (var line in command.Lines)
    {
        if (line.Quantity <= 0)
            throw new Exception("Invalid quantity");
    }

    await orderRepository.AddAsync(order, ct);
    return order.OrderId;
}
```

**Good:**

```csharp
public async Task<Guid> Handle(CreateOrderCommand command, CancellationToken ct)
{
    // Domain handles validation and business rules
    var order = Order.CreateNew(customer, orderLines);

    await orderRepository.AddAsync(order, ct);
    await unitOfWork.SaveChangesAsync(ct);

    return order.OrderId;
}
```

## DTOs (Data Transfer Objects)

DTOs are used to transfer data between layers without exposing domain models.

```csharp
public record UserDto(
    Guid UserId,
    string Email,
    string Name,
    DateTime CreatedAt);

public record OrderDto(
    Guid OrderId,
    string OrderNumber,
    OrderStatus Status,
    decimal TotalAmount,
    string Currency,
    DateTime CreatedAt);

public record OrderLineDto(
    Guid ProductId,
    int Quantity);
```

Use record types for immutability and built-in equality.
