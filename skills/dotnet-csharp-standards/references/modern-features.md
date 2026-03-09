# Modern C# 12 Features

## Primary Constructors

Use primary constructors for dependency injection and concise initialization in classes, structs, and records.

```csharp
// Services with primary constructor for DI
public class OrderService(
    IOrderRepository orderRepository,
    ILogger<OrderService> logger)
{
    // Parameters are in scope for the entire class
    public async Task<Order> GetOrderAsync(Guid id)
    {
        logger.LogInformation("Fetching order {OrderId}", id);
        return await orderRepository.GetByIdAsync(id);
    }
}

// Record with primary constructor
public record CreateOrderCommand(
    Guid CustomerId,
    List<OrderLineDto> Lines
) : IRequest<Guid>;

// Complex initialization
public class PaymentProcessor(IPaymentGateway gateway, ILogger<PaymentProcessor> logger)
{
    private readonly decimal _surchargeRate = 0.03m;
    
    public async Task<PaymentResult> ProcessAsync(Payment payment)
    {
        var totalWithSurcharge = payment.Amount * (1 + _surchargeRate);
        return await gateway.ChargeAsync(totalWithSurcharge);
    }
}

// Command handler with DI
public class CreateUserCommandHandler(
    IUserRepository userRepository,
    IPasswordHasher passwordHasher,
    IUnitOfWork unitOfWork,
    ILogger<CreateUserCommandHandler> logger) 
    : IRequestHandler<CreateUserCommand, Guid>
{
    public async Task<Guid> Handle(CreateUserCommand command, CancellationToken ct)
    {
        var hashedPassword = passwordHasher.Hash(command.Password);
        var user = new User(command.Email, command.Name, hashedPassword);
        
        await userRepository.AddAsync(user);
        await unitOfWork.SaveChangesAsync(ct);
        
        logger.LogInformation("User created: {UserId}", user.Id);
        return user.Id;
    }
}
```

## Collection Expressions

Use modern collection expressions for initializing arrays, lists, and spans (C# 12).

```csharp
// Arrays
int[] numbers = [1, 2, 3, 4, 5];

// Lists
List<string> names = ["Alice", "Bob", "Charlie"];

// Spans
Span<char> chars = ['a', 'b', 'c'];

// Spread operator for combining collections
int[] array1 = [1, 2, 3];
int[] array2 = [4, 5, 6];
int[] combined = [.. array1, .. array2]; // [1, 2, 3, 4, 5, 6]

// Jagged arrays
int[][] matrix = [[1, 2], [3, 4], [5, 6]];
```

## Raw String Literals

Use raw string literals for multi-line strings without escape sequences.

```csharp
// Raw string literal for multi-line text
var jsonTemplate = """
{
    "userId": "{userId}",
    "email": "{email}",
    "createdAt": "{createdAt:O}"
}
""";

// Interpolated raw string
var message = $"""
Dear {customerName},

Your order #{orderId} has been confirmed.
Thank you for shopping with us!
""";

// String interpolation for simple cases
string orderSummary = $"Order {order.Id} for {order.Customer.Name}: ${order.Total:F2}";

// Modern style (C# 12) replaces verbatim strings
var path = """C:\Users\Name\Documents""";
```

## Required Properties

Use `required` to force initialization of critical properties.

```csharp
public class LabelledContainer<T>
{
    public string Label { get; init; }
    
    public required T Contents { get; init; }
}

// Usage: Must specify Contents
var container = new LabelledContainer<string>
{
    Label = "Important",
    Contents = "Data" // Required, compiler enforces this
};

// Records with required properties
public record OrderDto
{
    public required Guid OrderId { get; init; }
    public required string CustomerName { get; init; }
    public decimal Total { get; init; }
}
```

## Pattern Matching

Use modern pattern matching for cleaner conditionals and type checks.

```csharp
// Pattern matching on types
public decimal CalculateDiscount(Customer customer)
{
    return customer switch
    {
        VipCustomer vip => vip.AnnualSpend > 10000m ? 0.20m : 0.15m,
        RegularCustomer => 0.05m,
        NewCustomer => 0.0m,
        _ => 0.0m
    };
}

// Property patterns
public bool IsOrderReady(Order order)
{
    return order is { Status: OrderStatus.Shipped, TrackingNumber: not null };
}

// List patterns (C# 11+)
public bool HasConsecutiveOrders(int[] orderIds)
{
    return orderIds is [.., > 100, > 100, ..];
}

// Logical patterns
public string CategorizeAge(int age)
{
    return age switch
    {
        < 0 => "Invalid",
        < 13 => "Child",
        < 18 => "Teenager",
        < 65 => "Adult",
        _ => "Senior"
    };
}

// Type and null pattern
public string GetDisplayName(object obj)
{
    return obj switch
    {
        null => "No name",
        string name => name,
        IHasName { Name: not null } named => named.Name,
        _ => obj.ToString() ?? "Unknown"
    };
}
```

## Using Declarations

Use the simplified `using` statement for resource management.

```csharp
// Modern using declaration (no braces needed)
using var connection = new SqlConnection(connectionString);
await connection.OpenAsync();
var data = await FetchDataAsync(connection);

// Using statement block (still valid)
using (var stream = File.OpenRead("data.txt"))
{
    var content = await ReadStreamAsync(stream);
}

// Multiple using declarations
using var file1 = File.OpenRead("file1.txt");
using var file2 = File.OpenRead("file2.txt");
await ProcessFiles(file1, file2);
```
