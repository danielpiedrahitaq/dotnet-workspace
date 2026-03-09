# Refactoring Examples and Patterns

## Cyclomatic Complexity Reduction

### Example 1: Nested Conditionals

**Before (Complexity: 12):**
```csharp
public bool ValidateOrder(Order order)
{
    if (order != null)
    {
        if (order.Items != null && order.Items.Count > 0)
        {
            foreach (var item in order.Items)
            {
                if (item.Quantity > 0 && item.Price > 0)
                {
                    if (item.Product != null)
                    {
                        if (!item.Product.IsDiscontinued)
                        {
                            if (item.Product.Stock >= item.Quantity)
                            {
                                // validation passes
                            }
                            else
                            {
                                return false;
                            }
                        }
                        else
                        {
                            return false;
                        }
                    }
                    else
                    {
                        return false;
                    }
                }
                else
                {
                    return false;
                }
            }
            return true;
        }
    }
    return false;
}
```

**After (Complexity: 3):**
```csharp
public bool ValidateOrder(Order order)
{
    if (!IsValidOrderStructure(order))
        return false;
    
    return order.Items.All(item => IsValidItem(item));
}

private bool IsValidOrderStructure(Order order)
{
    return order != null 
        && order.Items != null 
        && order.Items.Count > 0;
}

private bool IsValidItem(OrderItem item)
{
    if (item.Quantity <= 0 || item.Price <= 0)
        return false;
    
    return IsValidProduct(item.Product, item.Quantity);
}

private bool IsValidProduct(Product product, int requestedQuantity)
{
    if (product == null || product.IsDiscontinued)
        return false;
    
    return product.Stock >= requestedQuantity;
}
```

### Example 2: Multiple Return Paths

**Before (Complexity: 8):**
```csharp
public string GetOrderStatus(Order order)
{
    string status = "";
    
    if (order.IsPaid)
    {
        if (order.IsShipped)
        {
            if (order.IsDelivered)
            {
                status = "Delivered";
            }
            else
            {
                status = "Shipped";
            }
        }
        else
        {
            if (order.IsProcessing)
            {
                status = "Processing";
            }
            else
            {
                status = "Paid";
            }
        }
    }
    else
    {
        if (order.IsCancelled)
        {
            status = "Cancelled";
        }
        else
        {
            status = "Pending Payment";
        }
    }
    
    return status;
}
```

**After (Complexity: 2):**
```csharp
public string GetOrderStatus(Order order)
{
    if (order.IsCancelled)
        return "Cancelled";
    
    if (!order.IsPaid)
        return "Pending Payment";
    
    if (order.IsDelivered)
        return "Delivered";
    
    if (order.IsShipped)
        return "Shipped";
    
    if (order.IsProcessing)
        return "Processing";
    
    return "Paid";
}

// Even better: Use pattern matching
public string GetOrderStatus(Order order) => order switch
{
    { IsCancelled: true } => "Cancelled",
    { IsPaid: false } => "Pending Payment",
    { IsDelivered: true } => "Delivered",
    { IsShipped: true } => "Shipped",
    { IsProcessing: true } => "Processing",
    { IsPaid: true } => "Paid",
    _ => "Unknown"
};
```

### Example 3: Complex Boolean Logic

**Before (Complexity: 10):**
```csharp
public bool CanProcessOrder(Order order, User user)
{
    if (order != null && user != null)
    {
        if (order.Status == OrderStatus.Pending)
        {
            if (user.IsActive)
            {
                if (user.HasPermission("ProcessOrders"))
                {
                    if (order.Total > 0)
                    {
                        if (order.Total <= user.AuthorizedLimit || user.IsAdmin)
                        {
                            return true;
                        }
                    }
                }
            }
        }
    }
    return false;
}
```

**After (Complexity: 2):**
```csharp
public bool CanProcessOrder(Order order, User user)
{
    if (!IsValidRequest(order, user))
        return false;
    
    if (!HasProcessingPermissions(user))
        return false;
    
    return IsWithinAuthorizedLimit(order.Total, user);
}

private bool IsValidRequest(Order order, User user)
{
    return order != null 
        && user != null 
        && order.Status == OrderStatus.Pending 
        && order.Total > 0;
}

private bool HasProcessingPermissions(User user)
{
    return user.IsActive && user.HasPermission("ProcessOrders");
}

private bool IsWithinAuthorizedLimit(decimal orderTotal, User user)
{
    return user.IsAdmin || orderTotal <= user.AuthorizedLimit;
}
```

## Large Method Decomposition

### Example: Extract Method Pattern

**Before (80 lines):**
```csharp
public async Task<OrderResult> ProcessOrderAsync(CreateOrderRequest request)
{
    // Validation (15 lines)
    if (request == null) throw new ArgumentNullException(nameof(request));
    if (string.IsNullOrEmpty(request.CustomerId)) throw new ArgumentException("Customer ID required");
    if (request.Items == null || request.Items.Count == 0) throw new ArgumentException("Order must have items");
    
    var customer = await _customerRepository.GetByIdAsync(request.CustomerId);
    if (customer == null) throw new NotFoundException("Customer not found");
    if (!customer.IsActive) throw new BusinessException("Customer account is inactive");
    
    // Calculate totals (20 lines)
    decimal subtotal = 0;
    decimal tax = 0;
    decimal shipping = 0;
    
    foreach (var item in request.Items)
    {
        var product = await _productRepository.GetByIdAsync(item.ProductId);
        if (product == null) throw new NotFoundException($"Product {item.ProductId} not found");
        if (product.Stock < item.Quantity) throw new BusinessException("Insufficient stock");
        
        subtotal += product.Price * item.Quantity;
    }
    
    tax = subtotal * 0.1m;
    shipping = subtotal > 100 ? 0 : 10;
    var total = subtotal + tax + shipping;
    
    // Create order (25 lines)
    var order = new Order
    {
        CustomerId = customer.Id,
        OrderDate = DateTime.UtcNow,
        Subtotal = subtotal,
        Tax = tax,
        Shipping = shipping,
        Total = total,
        Status = OrderStatus.Pending
    };
    
    foreach (var item in request.Items)
    {
        var product = await _productRepository.GetByIdAsync(item.ProductId);
        order.Items.Add(new OrderItem
        {
            ProductId = product.Id,
            Quantity = item.Quantity,
            UnitPrice = product.Price,
            Total = product.Price * item.Quantity
        });
    }
    
    await _orderRepository.AddAsync(order);
    await _unitOfWork.SaveChangesAsync();
    
    // Send notifications (20 lines)
    await _emailService.SendOrderConfirmationAsync(customer.Email, order.Id);
    await _notificationService.NotifyWarehouseAsync(order.Id);
    
    // Logging
    _logger.LogInformation("Order {OrderId} created for customer {CustomerId}", order.Id, customer.Id);
    
    return new OrderResult { OrderId = order.Id, Total = total };
}
```

**After (decomposed):**
```csharp
public async Task<OrderResult> ProcessOrderAsync(CreateOrderRequest request)
{
    var customer = await ValidateAndGetCustomerAsync(request);
    var orderCalculation = await CalculateOrderTotalsAsync(request);
    var order = await CreateOrderAsync(customer, request, orderCalculation);
    await SendNotificationsAsync(customer, order);
    
    _logger.LogInformation("Order {OrderId} created for customer {CustomerId}", 
        order.Id, customer.Id);
    
    return new OrderResult { OrderId = order.Id, Total = order.Total };
}

private async Task<Customer> ValidateAndGetCustomerAsync(CreateOrderRequest request)
{
    if (request == null) throw new ArgumentNullException(nameof(request));
    if (string.IsNullOrEmpty(request.CustomerId)) 
        throw new ArgumentException("Customer ID required");
    if (request.Items == null || request.Items.Count == 0) 
        throw new ArgumentException("Order must have items");
    
    var customer = await _customerRepository.GetByIdAsync(request.CustomerId)
        ?? throw new NotFoundException("Customer not found");
    
    if (!customer.IsActive) 
        throw new BusinessException("Customer account is inactive");
    
    return customer;
}

private async Task<OrderCalculation> CalculateOrderTotalsAsync(CreateOrderRequest request)
{
    decimal subtotal = 0;
    
    foreach (var item in request.Items)
    {
        var product = await _productRepository.GetByIdAsync(item.ProductId)
            ?? throw new NotFoundException($"Product {item.ProductId} not found");
        
        if (product.Stock < item.Quantity) 
            throw new BusinessException("Insufficient stock");
        
        subtotal += product.Price * item.Quantity;
    }
    
    var tax = subtotal * 0.1m;
    var shipping = subtotal > 100 ? 0 : 10;
    var total = subtotal + tax + shipping;
    
    return new OrderCalculation(subtotal, tax, shipping, total);
}

private async Task<Order> CreateOrderAsync(
    Customer customer, 
    CreateOrderRequest request, 
    OrderCalculation calculation)
{
    var order = new Order
    {
        CustomerId = customer.Id,
        OrderDate = DateTime.UtcNow,
        Subtotal = calculation.Subtotal,
        Tax = calculation.Tax,
        Shipping = calculation.Shipping,
        Total = calculation.Total,
        Status = OrderStatus.Pending
    };
    
    foreach (var item in request.Items)
    {
        var product = await _productRepository.GetByIdAsync(item.ProductId);
        order.Items.Add(new OrderItem
        {
            ProductId = product.Id,
            Quantity = item.Quantity,
            UnitPrice = product.Price,
            Total = product.Price * item.Quantity
        });
    }
    
    await _orderRepository.AddAsync(order);
    await _unitOfWork.SaveChangesAsync();
    
    return order;
}

private async Task SendNotificationsAsync(Customer customer, Order order)
{
    await _emailService.SendOrderConfirmationAsync(customer.Email, order.Id);
    await _notificationService.NotifyWarehouseAsync(order.Id);
}

private record OrderCalculation(decimal Subtotal, decimal Tax, decimal Shipping, decimal Total);
```

## God Class Refactoring

**Before (God Class):**
```csharp
public class OrderManager
{
    // 50+ methods handling: validation, calculation, email, payment, inventory, shipping, notifications
    public bool ValidateOrder(Order order) { }
    public decimal CalculateTotal(Order order) { }
    public void SendEmail(string email) { }
    public bool ProcessPayment(Payment payment) { }
    public void UpdateInventory(OrderItem item) { }
    public void CalculateShipping(Address address) { }
    public void SendNotification(string message) { }
    // ... 43 more methods
}
```

**After (Single Responsibility):**
```csharp
public class OrderValidator
{
    public bool ValidateOrder(Order order) { }
}

public class OrderCalculator
{
    public decimal CalculateTotal(Order order) { }
    public decimal CalculateShipping(Address address) { }
}

public class EmailService
{
    public void SendOrderConfirmation(string email, Guid orderId) { }
}

public class PaymentProcessor
{
    public bool ProcessPayment(Payment payment) { }
}

public class InventoryManager
{
    public void UpdateInventory(OrderItem item) { }
}

public class NotificationService
{
    public void SendNotification(string message) { }
}

// Orchestrator (thin coordinator)
public class OrderService(
    OrderValidator validator,
    OrderCalculator calculator,
    PaymentProcessor payment,
    InventoryManager inventory,
    EmailService email,
    NotificationService notifications)
{
    public async Task<OrderResult> ProcessOrderAsync(Order order)
    {
        if (!validator.ValidateOrder(order))
            throw new ValidationException("Invalid order");
        
        var total = calculator.CalculateTotal(order);
        await payment.ProcessPayment(new Payment(order.Id, total));
        
        await inventory.UpdateInventory(order.Items);
        await email.SendOrderConfirmation(order.CustomerEmail, order.Id);
        await notifications.SendNotification($"Order {order.Id} processed");
        
        return new OrderResult(order.Id, total);
    }
}
```
