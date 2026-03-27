# Class Diagrams

Class diagrams model object-oriented designs and domain models. They show entities (classes), their attributes and methods, and the relationships between them.

---

## Size Budget

| Limit | Value |
|---|---|
| Max classes per diagram | 8 |
| Max relationships | 12 |

If your domain has more than 8 classes, split by aggregate (DDD) or by layer (entities / value objects / repositories / services).

> **Direction default:** Use `direction LR` when there are 4+ classes. Produces the classic horizontal UML layout, more readable than the default `direction TB`.

---

## Basic Syntax

```mermaid
classDiagram
    class BankAccount {
        +String owner
        +Decimal balance
        -String accountNumber
        +deposit(amount)
        +withdraw(amount)
        +getBalance() Decimal
    }
```

**Visibility modifiers:**
- `+` Public
- `-` Private
- `#` Protected
- `~` Package / Internal

**Member syntax:**
- `+type attribute` — attribute with type
- `+method(params) ReturnType` — method with parameters and return type

---

## Relationships

### Association (`--`)
Loose relationship where entities use each other but exist independently.

```mermaid
classDiagram
    Title -- Genre
```

### Composition (`*--`)
Strong ownership — child cannot exist without parent. Deleting the parent deletes the children.

```mermaid
classDiagram
    Order *-- LineItem
    House *-- Room
```

### Aggregation (`o--`)
Weaker ownership — child can exist independently. Represents "has-a".

```mermaid
classDiagram
    Department o-- Employee
    Playlist o-- Song
```

### Inheritance (`<|--`)
"Is-a" relationship. Child class inherits from parent.

```mermaid
classDiagram
    Animal <|-- Dog
    Animal <|-- Cat

    class Animal {
        +String name
        +makeSound()
    }

    class Dog {
        +bark()
    }
```

### Dependency (`<..`)
One class depends on another, often as a method parameter or local variable.

```mermaid
classDiagram
    OrderProcessor <.. PaymentGateway
```

### Realization / Implementation (`<|..`)
Class implements an interface.

```mermaid
classDiagram
    class Drawable {
        <<interface>>
        +draw()
    }
    Drawable <|.. Circle
    Drawable <|.. Rectangle
```

---

## Multiplicity

Show how many instances participate in a relationship:

```mermaid
classDiagram
    Customer "1" --> "0..*" Order : places
    Order "1" *-- "1..*" LineItem : contains
    Author "1..*" -- "1..*" Book : writes
```

**Common multiplicities:**
- `1` — Exactly one
- `0..1` — Zero or one (optional)
- `0..*` or `*` — Zero or many
- `1..*` — One or many (required)
- `m..n` — Between m and n

---

## Class Stereotypes

Mark special class types with `<<stereotype>>`:

```mermaid
classDiagram
    class IRepository {
        <<interface>>
        +save(entity)
        +findById(id)
    }

    class UserService {
        <<service>>
        +createUser()
    }

    class UserDTO {
        <<dataclass>>
        +String name
        +String email
    }

    class OrderStatus {
        <<enumeration>>
        PENDING
        PAID
        SHIPPED
        DELIVERED
        CANCELLED
    }
```

---

## Abstract Classes

```mermaid
classDiagram
    class Shape {
        <<abstract>>
        +int x
        +int y
        +draw()* 
        +move(x, y)
    }

    Shape <|-- Circle
    Shape <|-- Rectangle
```

---

## Generic Classes

```mermaid
classDiagram
    class List~T~ {
        +add(item: T)
        +get(index: int) T
        +size() int
    }

    List~String~ <-- StringProcessor
```

---

## Comprehensive Example — E-Commerce Domain

```mermaid
classDiagram
    class Customer {
        +UUID id
        +String email
        +String name
        +placeOrder(cart: Cart) Order
        +getOrderHistory() List~Order~
    }

    class Order {
        +UUID id
        +DateTime orderDate
        +OrderStatus status
        +Decimal total
        +calculateTotal() Decimal
        +ship()
        +cancel()
    }

    class LineItem {
        +int quantity
        +Decimal pricePerUnit
        +getSubtotal() Decimal
    }

    class Product {
        +UUID id
        +String name
        +Decimal price
        +int stockQuantity
        +isAvailable() bool
    }

    class Cart {
        +addItem(product: Product, qty: int)
        +removeItem(product: Product)
        +getTotal() Decimal
        +clear()
    }

    class OrderStatus {
        <<enumeration>>
        PENDING
        PAID
        SHIPPED
        DELIVERED
        CANCELLED
    }

    Customer "1" --> "0..*" Order : places
    Customer "1" --> "1" Cart : has
    Order "1" *-- "1..*" LineItem : contains
    LineItem "1" --> "1" Product : references
    Cart "1" o-- "0..*" Product : contains
    Order --> OrderStatus
```

> ✅ 6 classes + 1 enum — within budget. Complex domain? Split into separate diagrams per aggregate.

---

## Domain-Driven Design Patterns

### Entity

```mermaid
classDiagram
    class User {
        <<entity>>
        -UUID id
        +String email
        +String name
    }
```

### Value Object

```mermaid
classDiagram
    class Money {
        <<value object>>
        +Decimal amount
        +String currency
        +add(other: Money) Money
        +equals(other: Money) bool
    }

    class Address {
        <<value object>>
        +String street
        +String city
        +String postalCode
    }
```

### Aggregate Root

```mermaid
classDiagram
    class Order {
        <<aggregate root>>
        -UUID id
        +addLineItem(item)
        +removeLineItem(item)
        +confirm()
    }

    Order *-- LineItem
```

---

## Design Patterns

### Repository Pattern

```mermaid
classDiagram
    class IRepository~T~ {
        <<interface>>
        +save(entity: T)
        +findById(id: UUID) T
        +delete(entity: T)
        +findAll() List~T~
    }

    class UserRepository {
        +findByEmail(email: String) User
        +findActiveUsers() List~User~
    }

    IRepository~User~ <|.. UserRepository
```

### Strategy Pattern

```mermaid
classDiagram
    class PaymentProcessor {
        -PaymentStrategy strategy
        +setStrategy(s: PaymentStrategy)
        +processPayment(amount: Decimal)
    }

    class PaymentStrategy {
        <<interface>>
        +pay(amount: Decimal) bool
    }

    PaymentStrategy <|.. CreditCardPayment
    PaymentStrategy <|.. PayPalPayment
    PaymentStrategy <|.. BankTransfer
    PaymentProcessor --> PaymentStrategy
```

### Factory Pattern

```mermaid
classDiagram
    class ShapeFactory {
        +createShape(type: String) Shape
    }

    class Shape {
        <<abstract>>
        +draw()*
        +area() float
    }

    ShapeFactory ..> Shape : creates
    Shape <|-- Circle
    Shape <|-- Rectangle
    Shape <|-- Triangle
```

---

## Anti-patterns to Avoid

### ❌ Too many classes in one diagram

```mermaid
%% BAD — 12 classes + all their relationships = unreadable spider web
classDiagram
    Customer -- Order
    Order -- LineItem
    LineItem -- Product
    Product -- Category
    Category -- Tag
    Customer -- Address
    Order -- Payment
    Payment -- Invoice
    Invoice -- Tax
    Customer -- Review
    Review -- Product
    Order -- Shipment
    %% ... and so on
```

✅ **Fix:** Split by aggregate. Order aggregate: `Order`, `LineItem`, `OrderStatus`. Product aggregate: `Product`, `Category`, `Inventory`.

---

### ❌ Showing every getter and setter

```mermaid
%% BAD — noise, not signal
classDiagram
    class User {
        -String name
        +getName() String
        +setName(name: String)
        -String email
        +getEmail() String
        +setEmail(email: String)
        -String password
        +getPassword() String
        +setPassword(pwd: String)
    }
```

✅ **Fix:** Show only attributes and meaningful business methods:

```mermaid
classDiagram
    class User {
        +String name
        +String email
        -String passwordHash
        +authenticate(password: String) bool
        +changePassword(newPwd: String)
    }
```

---

## Best Practices

1. **Respect the 8-class limit** — Split by aggregate root or by layer when over budget
2. **Show only meaningful methods** — Business logic, not getters/setters
3. **Use stereotypes** — `<<interface>>`, `<<abstract>>`, `<<enumeration>>`, `<<service>>` clarify intent instantly
4. **Choose relationships carefully** — Composition vs aggregation vs association have different ownership semantics
5. **Add multiplicity** — `"1"` to `"0..*"` tells the reader whether a relationship is required or optional
6. **Use DDD vocabulary** — `<<aggregate root>>`, `<<value object>>`, `<<entity>>` align the diagram with your domain language
7. **Group related classes** — Document which classes belong to which aggregate in prose alongside the diagram
8. **Keep names consistent** — Class names must match the actual code (case-sensitive)
9. **One diagram per aggregate** — When in doubt, start with one aggregate and its immediate relationships
10. **Add relationship labels** — `Customer "1" --> "0..*" Order : places` reads like a sentence and is self-documenting
