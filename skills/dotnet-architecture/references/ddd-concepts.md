# Domain-Driven Design: Core Concepts

## Entities

An object defined primarily by its **identity**, not its attributes.

- Has a unique identifier (ID).
- Mutable; can change over time while retaining identity.
- Exists independently in the domain.
- Example: `User`, `Order`, `Product`.

```csharp
public class Order
{
    public Guid OrderId { get; private set; } // Identity
    public DateTime CreatedAt { get; private set; }
    public OrderStatus Status { get; private set; }
    
    public void ChangeStatus(OrderStatus newStatus) { /* ... */ }
}
```

## Aggregates and Aggregate Roots

An **aggregate** is a cluster of entities and value objects bound together by a root entity (the **aggregate root**).

- The aggregate root is the **only entry point** for external modifications.
- Enforce aggregate invariants and business rules.
- Define clear boundaries; aggregates should not reference other aggregates directly (use IDs instead).
- Keep aggregates focused and reasonably sized to avoid anemic models.

### When to Create a New Aggregate

Create a new aggregate when:

- A set of objects must be treated as a single unit for consistency.
- Changes to the objects require enforcing shared business rules.
- Objects are tightly coupled in behavior or business logic.

### Example

`Order` (aggregate root) contains `OrderLine` items (entities within the aggregate).

```csharp
public class Order // Aggregate Root
{
    public Guid OrderId { get; private set; }
    private readonly List<OrderLine> _lines = new();
    public IReadOnlyList<OrderLine> Lines => _lines.AsReadOnly();
    
    public void AddLine(Product product, int quantity)
    {
        // Enforce invariants here
        if (Status != OrderStatus.Pending) 
            throw new InvalidOperationException("Cannot add lines to non-pending orders");
        
        _lines.Add(new OrderLine(product, quantity));
    }
    
    public void RemoveLine(Guid orderLineId)
    {
        if (Status != OrderStatus.Pending)
            throw new InvalidOperationException("Cannot remove lines from non-pending orders");
        
        var line = _lines.FirstOrDefault(l => l.OrderLineId == orderLineId);
        if (line != null)
            _lines.Remove(line);
    }
}

public class OrderLine // Entity within aggregate
{
    public Guid OrderLineId { get; private set; }
    public Product Product { get; private set; }
    public int Quantity { get; private set; }
    public Money Subtotal => Product.Price.Multiply(Quantity);
    
    internal OrderLine(Product product, int quantity)
    {
        if (quantity <= 0)
            throw new ArgumentException("Quantity must be positive");
        
        OrderLineId = Guid.NewGuid();
        Product = product;
        Quantity = quantity;
    }
}
```

## Value Objects

An object defined entirely by its **attributes**, with no identity.

- Immutable; equality is based on attribute values.
- Can be shared safely across aggregates.
- Examples: `Money`, `Address`, `Email`.

### Benefits of Value Objects

- Encapsulate validation logic.
- Make implicit concepts explicit.
- Type safety (can't accidentally pass wrong type).
- Immutability ensures no side effects.

### Examples

```csharp
public record Money(decimal Amount, string Currency)
{
    public Money(decimal amount, string currency)
    {
        if (amount < 0)
            throw new ArgumentException("Amount cannot be negative");
        if (string.IsNullOrWhiteSpace(currency))
            throw new ArgumentException("Currency is required");
        
        Amount = amount;
        Currency = currency.ToUpper();
    }
    
    public Money Add(Money other)
    {
        if (Currency != other.Currency)
            throw new InvalidOperationException("Cannot add different currencies");
        
        return new Money(Amount + other.Amount, Currency);
    }
    
    public Money Subtract(Money other)
    {
        if (Currency != other.Currency)
            throw new InvalidOperationException("Cannot subtract different currencies");
        
        return new Money(Amount - other.Amount, Currency);
    }
    
    public Money Multiply(int factor)
    {
        return new Money(Amount * factor, Currency);
    }
}

public record Email
{
    public string Value { get; init; }
    
    public Email(string value)
    {
        if (string.IsNullOrWhiteSpace(value))
            throw new ArgumentException("Email cannot be empty");
        
        if (!value.Contains("@") || !value.Contains("."))
            throw new ArgumentException("Invalid email format");
        
        Value = value.ToLower().Trim();
    }
}

public record Address(
    string Street,
    string City,
    string State,
    string PostalCode,
    string Country)
{
    public Address(string street, string city, string state, string postalCode, string country)
    {
        if (string.IsNullOrWhiteSpace(street))
            throw new ArgumentException("Street is required");
        if (string.IsNullOrWhiteSpace(city))
            throw new ArgumentException("City is required");
        
        Street = street;
        City = city;
        State = state;
        PostalCode = postalCode;
        Country = country;
    }
    
    public string FullAddress => $"{Street}, {City}, {State} {PostalCode}, {Country}";
}
```

## Domain Services

A stateless service that performs domain logic **not suited to entities or value objects**.

### When to Create a Domain Service

Create a domain service when:

- Logic involves multiple aggregates (but doesn't justify a new aggregate).
- A business rule is too complex for a single entity.
- A calculation or transformation spans domain concepts.
- The operation doesn't naturally belong to any single entity.

### Best Practices

- Keep domain services **stateless**.
- Depend only on other domain objects and value objects.
- Avoid dependencies on Infrastructure (no repositories in domain services).
- Use descriptive names that reflect the business operation.

### Examples

```csharp
public class PricingService // Domain Service
{
    public Money CalculateOrderTotal(Order order, PromotionPolicy policy)
    {
        var subtotal = order.Lines
            .Select(line => line.Subtotal)
            .Aggregate((a, b) => a.Add(b));
        
        var discount = policy.CalculateDiscount(subtotal);
        return subtotal.Subtract(discount);
    }
    
    public Money CalculateShipping(Order order, Address destination)
    {
        var weight = order.Lines.Sum(line => line.Product.Weight * line.Quantity);
        var distance = CalculateDistance(order.ShippingOrigin, destination);
        
        return new Money(weight * distance * 0.1m, "USD");
    }
    
    private decimal CalculateDistance(Address origin, Address destination)
    {
        // Simplified distance calculation
        return origin.State == destination.State ? 50 : 500;
    }
}

public class TransferService // Domain Service
{
    public void Transfer(Account fromAccount, Account toAccount, Money amount)
    {
        if (!fromAccount.CanWithdraw(amount))
            throw new InsufficientFundsException();
        
        fromAccount.Withdraw(amount);
        toAccount.Deposit(amount);
    }
}
```

## Aggregate Lifecycle and Persistence

### Creating Aggregates

Aggregates are created via factories or constructors in the domain layer.

- Initialize all required value objects and invariants.
- Avoid anemic initialization (no setters after construction).
- Use domain events (optional) to signal important state transitions.

```csharp
public class Order // Factory within aggregate
{
    private Order(Guid orderId, Customer customer, List<OrderLine> lines, OrderStatus status)
    {
        OrderId = orderId;
        Customer = customer;
        _lines = lines;
        Status = status;
        CreatedAt = DateTime.UtcNow;
    }
    
    public static Order CreateNew(Customer customer, IEnumerable<OrderLine> lines)
    {
        if (customer == null)
            throw new ArgumentNullException(nameof(customer));
        
        var lineList = lines.ToList();
        if (!lineList.Any())
            throw new BusinessException("Order must contain at least one line");
        
        return new Order(Guid.NewGuid(), customer, lineList, OrderStatus.Pending);
    }
}
```

### Persisting Aggregates

- **Repositories** load and save aggregate roots only; never fetch internal entities directly.
- Use repositories as the boundary between domain and persistence.
- Apply the **Unit of Work** pattern for transactional consistency across multiple aggregates.

```csharp
public interface IOrderRepository
{
    Task<Order> GetByIdAsync(Guid orderId, CancellationToken ct = default);
    Task<IEnumerable<Order>> GetByCustomerAsync(Guid customerId, CancellationToken ct = default);
    Task AddAsync(Order order, CancellationToken ct = default);
    Task UpdateAsync(Order order, CancellationToken ct = default);
    Task DeleteAsync(Guid orderId, CancellationToken ct = default);
}
```

## Cross-Cutting Patterns

### Specification Pattern (Optional)

For complex queries, encapsulate query logic in **Specification** objects.

- Define reusable query criteria without exposing internal repository logic.
- Keep query handlers simple.

```csharp
public abstract class Specification<T>
{
    public abstract Expression<Func<T, bool>> ToExpression();
    
    public bool IsSatisfiedBy(T entity)
    {
        var predicate = ToExpression().Compile();
        return predicate(entity);
    }
}

public class ActiveOrdersSpecification : Specification<Order>
{
    public override Expression<Func<Order, bool>> ToExpression()
    {
        return order => order.Status == OrderStatus.Pending || 
                       order.Status == OrderStatus.Processing;
    }
}
```

### Anti-Corruption Layers

When integrating external systems or legacy code:

- Create an **adapter** or **anti-corruption layer** that translates external models to domain models.
- Isolate the domain from external system complexity.

```csharp
public class ExternalPaymentAdapter
{
    private readonly IExternalPaymentService _externalService;
    
    public async Task<PaymentResult> ProcessPayment(Order order, PaymentMethod method)
    {
        // Translate domain model to external format
        var externalRequest = new ExternalPaymentRequest
        {
            Amount = order.Total.Amount,
            Currency = order.Total.Currency,
            // ... external format specifics
        };
        
        var externalResponse = await _externalService.ProcessAsync(externalRequest);
        
        // Translate external response back to domain
        return new PaymentResult(
            externalResponse.IsSuccess,
            externalResponse.TransactionId
        );
    }
}
```

### Saga Pattern for Distributed Transactions

For operations spanning multiple aggregates or systems:

- Orchestrate via command handlers with compensating transactions.
- Avoid distributed transactions; use eventual consistency with events.

```csharp
public class OrderSaga
{
    public async Task ProcessOrder(Order order)
    {
        try
        {
            await _inventoryService.ReserveItems(order.Lines);
            await _paymentService.Charge(order.Total);
            await _shippingService.CreateShipment(order);
            
            order.MarkAsCompleted();
        }
        catch (Exception ex)
        {
            // Compensating transactions
            await _inventoryService.ReleaseItems(order.Lines);
            await _paymentService.Refund(order.Total);
            
            order.MarkAsFailed(ex.Message);
        }
    }
}
```
