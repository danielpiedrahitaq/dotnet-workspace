# Sequence Diagrams

Sequence diagrams show interactions between participants over time. They are ideal for API flows, authentication sequences, and documenting how system components communicate with each other.

---

## Size Budget

| Limit | Value | Why |
|---|---|---|
| Max participants | 6 | More than 6 lifelines become unreadable at standard width |
| Max messages per diagram | ~20 | Beyond this, split into sub-flows |
| Max nesting depth (alt inside loop) | 2 | Deeper nesting is hard to follow |

**When to split:**
- Authentication flow → one diagram for login, one for token refresh, one for logout
- API flow → one diagram for the happy path, one for each error path
- Complex orchestration → one diagram per "phase" of the workflow

---

## Basic Syntax

```mermaid
sequenceDiagram
    participant A
    participant B
    A->>B: Message
    B-->>A: Response
```

---

## Participants and Actors

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant API
    participant Database

    User->>Frontend: Click button
    Frontend->>API: POST /data
    API->>Database: INSERT
    Database-->>API: OK
    API-->>Frontend: 201 Created
    Frontend-->>User: Show success
```

**When to use each:**
- `actor` — External entities that initiate or receive actions (end users, external systems, operators)
- `participant` — Internal system components (services, databases, queues, functions)

---

## Message Types

### Synchronous — request waits for response

```mermaid
sequenceDiagram
    Client->>Server: HTTP GET /resource
    Server-->>Client: 200 OK + body
```

| Arrow | Meaning |
|---|---|
| `->>` | Solid arrow — synchronous call (caller waits) |
| `-->>` | Dashed arrow — response / return value |

### Asynchronous — fire and forget

```mermaid
sequenceDiagram
    OrderService-)MessageQueue: Publish OrderCreated
    MessageQueue--)NotificationService: Deliver event
```

| Arrow | Meaning |
|---|---|
| `-)` | Solid open arrow — async send (caller does not wait) |
| `--)` | Dashed open arrow — async delivery or callback |

> **Document the protocol explicitly:**
> Use solid arrows (`->>`) for REST, gRPC, GraphQL.
> Use open arrows (`-)`) for message queues, pub/sub, webhooks, and event buses.

---

## Activations

Show when a participant is actively processing a request:

```mermaid
sequenceDiagram
    Client->>+API: POST /orders
    API->>+Database: INSERT order
    Database-->>-API: Order ID
    API->>+PaymentService: Charge card
    PaymentService-->>-API: Confirmation
    API-->>-Client: 201 Created
```

- `+` after the arrow activates the participant (draw activation bar)
- `-` before the arrow deactivates it

Use activations to make it clear which participants are "in a call stack" at any point in time.

---

## Conditional Logic — alt / else

```mermaid
sequenceDiagram
    User->>API: POST /login
    API->>Database: Query user by email
    Database-->>API: User record

    alt Valid credentials
        API->>Redis: Store session
        API-->>User: 200 OK + JWT
    else Invalid password
        API->>Database: Increment failed_attempts
        API-->>User: 401 Unauthorized
    else Account locked
        API-->>User: 403 Account locked
    end
```

---

## Optional — opt

```mermaid
sequenceDiagram
    API->>OrderService: Create order
    OrderService->>Database: Save order

    opt First order from this customer
        OrderService-)EmailService: Send welcome discount
    end

    OrderService-->>API: Order created
```

---

## Parallel — par

Show concurrent operations that happen at the same time:

```mermaid
sequenceDiagram
    OrderService->>Database: Save order

    par Notify customer
        OrderService-)EmailService: Send confirmation email
    and Update stock
        OrderService-)InventoryService: Reserve items
    and Track analytics
        OrderService-)AnalyticsService: Log order event
    end

    OrderService-->>API: 201 Created
```

> Use `par` when multiple operations are truly concurrent and independent. Do not use it just for visual variety.

---

## Loop

```mermaid
sequenceDiagram
    Client->>API: GET /jobs/123/status

    loop Every 5 seconds until complete
        Client->>API: GET /jobs/123/status
        API->>Database: Query job
        Database-->>API: Job status
        API-->>Client: status: pending
    end

    API-->>Client: status: complete
```

---

## Break — early exit

```mermaid
sequenceDiagram
    User->>API: Submit form
    API->>Validator: Validate input

    break Input is invalid
        API-->>User: 400 Bad Request + errors
    end

    API->>Database: Save data
    Database-->>API: OK
    API-->>User: 200 OK
```

---

## Notes

```mermaid
sequenceDiagram
    participant Client
    participant API
    participant Database

    Client->>API: GET /users/123
    Note over API: Validates JWT token and extracts user ID
    API->>Database: SELECT * FROM users WHERE id = 123
    Note right of Database: Runs on read replica
    Database-->>API: User record
    API-->>Client: 200 OK + user JSON
    Note left of Client: Caches response for 60s
```

---

## Sequence Numbers

Add `autonumber` for complex flows to make it easy to reference specific steps:

```mermaid
sequenceDiagram
    autonumber

    actor User
    participant Frontend
    participant AuthAPI
    participant Database
    participant Redis

    User->>+Frontend: Enter credentials
    Frontend->>+AuthAPI: POST /auth/login
    AuthAPI->>+Database: Query user by email
    Database-->>-AuthAPI: User record
    AuthAPI->>AuthAPI: Verify password hash
    AuthAPI->>+Redis: Store session token
    Redis-->>-AuthAPI: OK
    AuthAPI-->>-Frontend: 200 OK + JWT
    Frontend-->>-User: Redirect to dashboard
```

---

## Comprehensive Example — Checkout flow

```mermaid
sequenceDiagram
    autonumber

    actor User
    participant Frontend
    participant OrderAPI
    participant InventoryService
    participant PaymentService
    participant MessageQueue

    User->>+Frontend: Click "Place order"
    Frontend->>+OrderAPI: POST /orders

    OrderAPI->>+InventoryService: Reserve items
    InventoryService->>InventoryService: Check stock

    break Insufficient stock
        InventoryService-->>OrderAPI: 409 Out of stock
        OrderAPI-->>Frontend: 400 Items unavailable
        Frontend-->>User: Show out-of-stock error
    end

    InventoryService-->>-OrderAPI: Items reserved

    OrderAPI->>+PaymentService: POST /charges
    PaymentService->>PaymentService: Validate card

    alt Payment approved
        PaymentService-->>-OrderAPI: 200 Charge confirmed
        OrderAPI->>OrderAPI: Create order record
        OrderAPI-)MessageQueue: Publish OrderConfirmed

        par Async post-order processing
            MessageQueue-)InventoryService: Commit reservation
        and
            MessageQueue-)NotificationService: Send confirmation email
        end

        OrderAPI-->>-Frontend: 201 Order created
        Frontend-->>-User: Show order confirmation

    else Payment declined
        PaymentService-->>OrderAPI: 402 Payment declined
        OrderAPI->>InventoryService: Release reservation
        OrderAPI-->>Frontend: 402 Payment failed
        Frontend-->>User: Show payment error
    end
```

> ✅ This diagram has 6 participants (within budget), uses `autonumber` for reference, clearly separates sync and async steps, and documents the error path.

---

## Common Use Cases

### Authentication and sessions
- Login flow (email + password)
- OAuth / SSO flow
- Token refresh
- Password reset with email verification

### API operations
- CRUD (create, read, update, delete)
- Paginated list queries
- Batch processing with job polling
- Webhook delivery and retry

### System integration
- Microservice communication (sync gRPC / REST)
- Message queue publish and consume
- Event-driven processing
- Third-party API integration

### Business processes
- Order fulfillment
- Payment processing
- Multi-step approval workflow
- Notification chains

---

## Anti-patterns to Avoid

### ❌ Too many participants

```mermaid
%% BAD — 9 participants, impossible to read at standard width
sequenceDiagram
    participant A
    participant B
    participant C
    participant D
    participant E
    participant F
    participant G
    participant H
    participant I
    A->>B: ...
```

✅ **Fix:** Show only the participants relevant to this specific flow. Split into sub-flows.

---

### ❌ Mixing sync and async without visual distinction

```mermaid
%% BAD — all arrows look the same; reader can't tell what blocks and what doesn't
sequenceDiagram
    Service->>Queue: Send message
    Service->>Database: Save record
    Service->>EmailService: Send email
```

✅ **Fix:** Use open arrows for async:

```mermaid
sequenceDiagram
    Service-)Queue: Publish event        %% async: does not block
    Service->>Database: Save record      %% sync: waits for ack
    Queue--)EmailService: Deliver event  %% async delivery
```

---

### ❌ Undocumented error paths

```mermaid
%% BAD — only shows happy path
sequenceDiagram
    Client->>API: POST /orders
    API->>DB: Save
    DB-->>API: OK
    API-->>Client: 201 Created
```

✅ **Fix:** Always document at least one error path using `alt` or `break`:

```mermaid
sequenceDiagram
    Client->>API: POST /orders
    API->>DB: Save

    alt Success
        DB-->>API: Order ID
        API-->>Client: 201 Created
    else DB error
        DB-->>API: Connection error
        API-->>Client: 503 Service Unavailable
    end
```

---

## Best Practices

1. **Respect the 6-participant limit** — Split complex flows before adding a 7th lifeline
2. **Always use `autonumber` for flows with more than 8 messages** — Makes it easy to reference steps in documentation
3. **Distinguish sync vs async with arrow style** — `->>` for blocking, `-)` for fire-and-forget
4. **Document error paths** — Every `alt` happy path should have at least one `else` error path
5. **Use `par` for truly concurrent operations** — Not for visual grouping
6. **Use activations** — They make the call stack visible and reduce ambiguity
7. **Keep labels short** — `POST /orders` not `Sends a POST request to the orders endpoint with payload`
8. **One flow per diagram** — Login and token refresh are two diagrams, not one
9. **Add `Note over` for complex logic** — Explain business rules inline without crowding arrows
10. **Order participants left to right** — User → Frontend → Backend → Database / External services
