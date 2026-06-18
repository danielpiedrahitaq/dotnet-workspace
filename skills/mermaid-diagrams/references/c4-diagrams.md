# C4 Model Diagrams

The C4 model provides a hierarchical way to visualize software architecture at four levels of abstraction: Context, Container, Component, and Code. Each level has a specific audience and a specific scope — never mix them in one diagram.

---

## The C4 Hierarchy

```
C4Context    → System + external actors         → Stakeholders, PMs
     ↓
C4Container  → Internal apps, DBs, services     → Architects, tech leads
     ↓
C4Component  → Internals of one container       → Developers
     ↓
classDiagram → Implementation details           → Developers (use class diagram)
```

**One rule above all:** each level shows only what belongs to that level. A Context diagram never reveals container internals. A Container diagram never expands external systems. A Component diagram focuses on exactly one container.

---

## ⚠️ Size Limits and When to Split

These are hard limits. Exceeding them produces diagrams with crossing lines that are impossible to read.

| Level | Max elements | Max `Rel()` lines | Split strategy |
|---|---|---|---|
| C4Context | 8–10 total | 10 | One diagram per system |
| C4Container | 6–8 per boundary | 12 | One diagram per bounded context |
| C4Component | 6–8 per boundary | 10 | One diagram per container |

### When to split a Container diagram

If your system has many services, split by **bounded context** (domain area), not arbitrarily:

```
containers-auth.md       → Auth Service, User Service, Session DB, User DB
containers-orders.md     → Order Service, Payment Service, Order DB, Message Queue
containers-catalog.md    → Catalog Service, Search Service, Product DB, Search Index
```

Each diagram starts with: `Person(user, "User")` and the relevant external systems as simple boxes — never expanded.

---

## Layout Strategy for C4

### Problem: why C4 native gets cluttered

The native C4 layout algorithm places elements and draws straight lines between them. With 8+ services and 12+ relationships, lines cross each other and pass through unrelated boxes.

### Solution 1 — Use ELK layout (MANDATORY for all C4Container and C4Component)

⛔ **MANDATORY** — No C4Container or C4Component diagram is acceptable without this config block:

```mermaid
---
config:
  layout: elk
  elk:
    mergeEdges: true
    nodePlacementStrategy: BRANDES_KOEPF
---
C4Container
    ...
```

ELK's algorithm routes edges around boxes instead of through them. `mergeEdges: true` collapses parallel edges between the same two nodes into one, reducing visual noise.

### Solution 2 — Recognize topologies where native C4 always fails

ELK layout helps, but it cannot save diagrams where the **topology itself** produces crossing lines. Before reaching for ELK, identify the topology:

| Topology | Problem in native C4 | Fix |
|---|---|---|
| **Hub-and-spoke** — one node (e.g. API Gateway) routes to 4+ services | Hub becomes a tangle of lines in all directions | `flowchart TD` with the hub as its own horizontal row |
| **Bow-tie** — actors → central system → many external systems | Central node buried under 7+ converging/diverging lines | `flowchart TD` with subgraph per group (actors / system / externals) |
| **Named layers** — HTTP → App → Domain → Infra | Lines cross because C4 doesn't know about layers | `flowchart TD` with one subgraph per layer |
| **Small flat** — ≤ 6 containers, no dominant hub | ELK works fine | Native C4Container or C4Context + ELK |

**Rule: if any node has 4+ connections, or the diagram has a clear "groups" structure, use `flowchart TD` with subgraphs. Native C4 is only safe for small, flat, non-hub diagrams.**

#### Bow-tie pattern — C4Context with many actors and external systems

This is the most common failure case. A system with 3 internal users and 6 external dependencies produces a node with 9 lines — always unreadable. Fix with `flowchart TD`:

```mermaid
flowchart TD
    subgraph Actors["Usuarios internos"]
        direction LR
        asegurado(["Asegurado\n(gestiona pólizas)"])
        agente(["Agente de Venta\n(vende seguros)"])
        admin(["Administrador\n(configura sistema)"])
    end

    sgs["Sistema de Gestión\nde Seguros"]

    subgraph Externos["Sistemas externos"]
        direction LR
        redeban["Redeban\n(pagos)"]
        cedula["Validación Identidad\n(cédula digital)"]
        fasecolda["FASECOLDA\n(expedición pólizas)"]
        sms["SMS\n(notificaciones)"]
        sendgrid["SendGrid\n(email)"]
        core["Core Legado\n(historial)"]
    end

    Actors --> sgs
    sgs --> Externos

    style Actors   fill:#EEF2FF,stroke:#6C63FF,stroke-width:1.5px
    style Externos fill:#FFF7ED,stroke:#EA580C,stroke-width:1.5px
```

**Why this works:** The 9 relationships collapse into 2 group-to-group arrows. Each group's members line up horizontally with `direction LR`. Zero crossing lines regardless of the number of actors or external systems.

#### Hub-and-spoke pattern — C4Container with a central API Gateway

When one container (an API gateway, a message broker, a BFF) routes traffic to 4+ services, native C4Container produces a star explosion. Fix with `flowchart TD`:

```mermaid
flowchart TD
    subgraph Actors["Usuarios"]
        direction LR
        customer(["Customer"])
        admin_user(["Admin"])
    end

    gateway["API Gateway\n(Node.js)"]

    subgraph Services["Backend Services"]
        direction LR
        auth["Auth Service\n(Node.js)"]
        orders["Order Service\n(Python/FastAPI)"]
        catalog["Catalog Service\n(Python)"]
        notification["Notification Service\n(Node.js)"]
        payment["Payment Service\n(Go)"]
    end

    subgraph Data["Data Layer"]
        direction LR
        orders_db[("Orders DB\n(PostgreSQL)")]
        users_db[("Users DB\n(PostgreSQL)")]
        cache[("Session Store\n(Redis)")]
        queue[/"Message Queue\n(RabbitMQ)"/]
    end

    stripe["Stripe\n(externo)"]
    sendgrid["SendGrid\n(externo)"]

    Actors --> gateway
    gateway --> auth & orders & catalog
    auth --> users_db & cache
    orders --> orders_db & queue & payment
    payment --> stripe
    queue --> notification
    notification --> sendgrid

    style Actors   fill:#EEF2FF,stroke:#6C63FF,stroke-width:1.5px
    style Services fill:#F0FDF4,stroke:#16A34A,stroke-width:1.5px
    style Data     fill:#FFF7ED,stroke:#EA580C,stroke-width:1.5px
```

**Why this works:** The API gateway sits between two layers instead of being a central explosion. Arrows flow downward, never cross siblings. Adding more services to a layer doesn't create new crossing lines.

### Solution 3 — Use flowchart with subgraph layers (most readable for named-layer architectures)

For Container-level documentation where readability is critical, model the architecture as a layered `flowchart TD` instead of native C4. This gives you full control over layout:

```mermaid
flowchart TD
    %% External actors
    user([Customer])
    admin([Administrator])

    subgraph Presentation["Presentation layer"]
        direction LR
        web["Web App\n(React)"]
        mobile["Mobile App\n(React Native)"]
    end

    subgraph API["API layer"]
        direction LR
        gateway["API Gateway\n(Node.js)"]
        auth["Auth Service\n(Node.js)"]
        orders["Order Service\n(Python/FastAPI)"]
    end

    subgraph Data["Data layer"]
        direction LR
        db[("PostgreSQL")]
        cache[("Redis")]
        queue[/"Message Queue\n(RabbitMQ)"/]
    end

    %% External systems at the bottom
    payment["Stripe\n(external)"]
    email["SendGrid\n(external)"]

    %% Connections — arrows only travel between layers, never across siblings
    user & admin --> web
    user --> mobile
    web & mobile --> gateway
    gateway --> auth & orders
    auth --> cache
    orders --> db
    orders --> queue
    queue --> email
    orders --> payment

    %% Styling
    style Presentation fill:#EEF2FF,stroke:#6C63FF,stroke-width:1px
    style API fill:#F0FDF4,stroke:#16A34A,stroke-width:1px
    style Data fill:#FFF7ED,stroke:#EA580C,stroke-width:1px
```

**Why this is better than native C4 for large systems:**
- Arrows only travel downward between layers — none cross siblings
- `direction LR` inside each `subgraph` lines up siblings horizontally
- External systems sit clearly outside the boundary
- You can add color coding per layer

### Solution 4 — Explicit `UpdateLayoutConfig` in native C4

When you need native C4 styling but have many elements, control the grid:

```mermaid
C4Container
    ...
    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="2")
```

This tells C4 to place max 3 shapes per row and max 2 boundaries per row, preventing everything from collapsing into a single column.

---

## C4 Context Diagram

Shows the big picture: your system and its relationships with users and external systems. No internals.

### Elements

```
Person(id, "Name", "Description")            — Internal user
Person_Ext(id, "Name", "Description")        — External user
System(id, "Name", "Description")            — Your system (the subject)
System_Ext(id, "Name", "Description")        — External system
SystemDb(id, "Name", "Description")          — Database system
SystemQueue(id, "Name", "Description")       — Message queue system
```

### Relationships

```
Rel(from, to, "Label")
Rel(from, to, "Label", "Technology")
BiRel(a, b, "Label")                         — Bidirectional
```

### Offset labels to avoid overlap

When labels crowd each other, use `UpdateRelStyle` to nudge them:

```mermaid
C4Context
    UpdateRelStyle(customer, platform, $offsetX="-40", $offsetY="-20")
    UpdateRelStyle(admin, platform, $offsetX="40", $offsetY="-20")
```

### Good Context diagram example

```mermaid
C4Context
    title System context — E-commerce platform

    Person(customer, "Customer", "Browses and purchases products online")
    Person(admin, "Administrator", "Manages catalog and reviews orders")

    System(platform, "E-Commerce Platform", "Core online shopping platform")

    System_Ext(payment, "Payment Gateway", "Processes credit card payments (Stripe)")
    System_Ext(email, "Email Service", "Delivers transactional emails (SendGrid)")
    System_Ext(shipping, "Shipping API", "Calculates rates and tracks deliveries")

    Rel(customer, platform, "Browses, orders, tracks")
    Rel(admin, platform, "Manages catalog and orders")
    Rel(platform, payment, "Processes payments", "HTTPS/REST")
    Rel(platform, email, "Sends notifications", "SMTP")
    Rel(platform, shipping, "Gets shipping rates", "REST API")

    UpdateRelStyle(customer, platform, $offsetX="-50", $offsetY="-20")
    UpdateRelStyle(admin, platform, $offsetX="50", $offsetY="-20")
```

> ✅ This diagram has 6 elements and 5 relationships — well within budget.

---

## C4 Container Diagram

Zooms into the system boundary to show the major deployable pieces: web apps, mobile apps, APIs, databases, message queues, etc.

### Elements

```
Container(id, "Name", "Technology", "Description")
ContainerDb(id, "Name", "Technology", "Description")
ContainerQueue(id, "Name", "Technology", "Description")
Container_Ext(id, "Name", "Technology", "Description")
Container_Boundary(id, "Label") { ... }
```

### Good Container diagram — small system (native C4 + ELK)

```mermaid
---
config:
  layout: elk
  elk:
    mergeEdges: true
---
C4Container
    title Containers — E-commerce platform (core services)

    Person(customer, "Customer")
    Person(admin, "Administrator")

    Container_Boundary(frontend, "Frontend") {
        Container(web, "Web App", "React / Next.js", "Server-rendered storefront")
        Container(mobile, "Mobile App", "React Native", "iOS and Android")
    }

    Container_Boundary(backend, "Backend") {
        Container(api, "API Gateway", "Node.js / Express", "Auth, routing, rate limiting")
        Container(orders, "Order Service", "Python / FastAPI", "Order processing logic")
        Container(catalog, "Catalog Service", "Python / FastAPI", "Product and inventory")
    }

    Container_Boundary(data, "Data") {
        ContainerDb(postgres, "Main DB", "PostgreSQL", "Users and orders")
        ContainerDb(redis, "Cache", "Redis", "Sessions and hot data")
        ContainerQueue(queue, "Message Queue", "RabbitMQ", "Async events")
    }

    System_Ext(payment, "Payment Gateway", "Stripe")
    System_Ext(email, "Email Service", "SendGrid")

    Rel(customer, web, "Uses", "HTTPS")
    Rel(customer, mobile, "Uses", "HTTPS")
    Rel(admin, web, "Manages via", "HTTPS")
    Rel(web, api, "Calls", "HTTPS/JSON")
    Rel(mobile, api, "Calls", "HTTPS/JSON")
    Rel(api, orders, "Routes to", "REST")
    Rel(api, catalog, "Routes to", "REST")
    Rel(orders, postgres, "Reads/writes", "SQL")
    Rel(orders, queue, "Publishes events", "AMQP")
    Rel(orders, payment, "Processes payment", "HTTPS/REST")
    Rel(queue, email, "Triggers notifications", "AMQP")
    Rel(api, redis, "Caches sessions", "Redis protocol")

    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="2")
```

> ✅ 11 containers + 2 external. ELK handles the routing cleanly.

### When this system grows — split by domain

If the above system adds 6+ more services, do NOT add them to this diagram. Split:

**File `containers-auth.md`:**
```mermaid
---
config:
  layout: elk
  elk:
    mergeEdges: true
---
C4Container
    title Containers — Auth domain

    Person(customer, "Customer")

    Container_Boundary(auth_domain, "Auth Domain") {
        Container(api, "API Gateway", "Node.js", "Entry point, JWT validation")
        Container(auth, "Auth Service", "Node.js", "Login, register, tokens")
    }

    Container_Boundary(data, "Auth Data") {
        ContainerDb(user_db, "User DB", "PostgreSQL", "Credentials and profiles")
        ContainerDb(session, "Session Store", "Redis", "Active sessions")
    }

    Rel(customer, api, "Authenticates", "HTTPS")
    Rel(api, auth, "Delegates auth", "gRPC")
    Rel(auth, user_db, "Reads/writes users", "SQL")
    Rel(auth, session, "Stores sessions", "Redis protocol")
```

**File `containers-orders.md`:**
```mermaid
---
config:
  layout: elk
  elk:
    mergeEdges: true
---
C4Container
    title Containers — Orders domain

    Container_Ext(api, "API Gateway", "Node.js", "Already documented in auth diagram")
    System_Ext(payment, "Payment Gateway", "Stripe")
    System_Ext(email, "Email Service", "SendGrid")

    Container_Boundary(orders_domain, "Orders Domain") {
        Container(orders, "Order Service", "Python/FastAPI", "Order lifecycle")
        Container(notification, "Notification Service", "Node.js", "Email/SMS dispatch")
    }

    Container_Boundary(data, "Orders Data") {
        ContainerDb(order_db, "Order DB", "PostgreSQL", "Orders and line items")
        ContainerQueue(queue, "Message Queue", "RabbitMQ", "Async events")
    }

    Rel(api, orders, "Creates orders", "REST")
    Rel(orders, order_db, "Persists orders", "SQL")
    Rel(orders, queue, "Publishes OrderCreated", "AMQP")
    Rel(orders, payment, "Charges customer", "HTTPS/REST")
    Rel(queue, notification, "Consumes events", "AMQP")
    Rel(notification, email, "Sends confirmation", "SMTP")
```

---

## C4 Component Diagram

Zooms into one container to show its internal components.

### Elements

```
Component(id, "Name", "Technology", "Description")
Component_Ext(id, "Name", "Technology", "Description")
```

### Good Component diagram example

```mermaid
---
config:
  layout: elk
  elk:
    mergeEdges: true
---
C4Component
    title Components — Order Service

    Container_Ext(api_gateway, "API Gateway", "Node.js", "Entry point")
    ContainerDb_Ext(postgres, "Order DB", "PostgreSQL", "")
    ContainerQueue_Ext(queue, "Message Queue", "RabbitMQ", "")
    System_Ext(payment, "Payment Gateway", "Stripe")
    Container_Ext(inventory, "Inventory Service", "Python", "")

    Container_Boundary(order_service, "Order Service") {
        Component(controller, "REST Controllers", "FastAPI", "HTTP endpoints")
        Component(validator, "Order Validator", "Pydantic", "Input validation")
        Component(order_mgr, "Order Manager", "Service layer", "Core business logic")
        Component(payment_client, "Payment Client", "HTTP client", "Stripe integration")
        Component(inventory_client, "Inventory Client", "HTTP client", "Stock checks")
        Component(repository, "Order Repository", "SQLAlchemy", "DB operations")
        Component(publisher, "Event Publisher", "aio-pika", "Publishes domain events")
    }

    Rel(api_gateway, controller, "Routes requests", "HTTPS/REST")
    Rel(controller, validator, "Validates input")
    Rel(controller, order_mgr, "Delegates to")
    Rel(order_mgr, payment_client, "Charges customer")
    Rel(order_mgr, inventory_client, "Checks stock")
    Rel(order_mgr, repository, "Persists order")
    Rel(order_mgr, publisher, "Publishes event")
    Rel(payment_client, payment, "Calls", "HTTPS/REST")
    Rel(inventory_client, inventory, "Calls", "HTTPS/REST")
    Rel(repository, postgres, "Reads/writes", "SQL/TCP")
    Rel(publisher, queue, "Publishes to", "AMQP")
```

> ✅ 7 components inside the boundary — at the upper limit. If this service grows, split into "command side" and "query side" diagrams.

### Proyectos con arquitectura por capas (Clean Architecture, DDD, Hexagonal)

Cuando un componente tiene capas explícitas — Controllers → Handlers/UseCases → Domain Services → Repositories/Infrastructure — el layout nativo de C4Component produce cruces de líneas porque no conoce esas capas.

**Solución: usa `flowchart TD` con un `subgraph` por capa en lugar de C4Component.**

La regla es simple: si puedes nombrar las capas de tu arquitectura, úsalas como filas del diagrama. Las flechas solo viajan hacia abajo, nunca cruzan hermanos en la misma capa.

**Mapeo de capas por arquitectura:**

| Arquitectura | Capas (de arriba a abajo) |
|---|---|
| Clean Architecture (.NET, Java) | HTTP → Application → Domain → Infrastructure |
| Hexagonal / Ports & Adapters | Driving Adapters → Application Core → Driven Adapters |
| MVC clásico | Controllers → Services → Repositories → DB |
| CQRS + MediatR (.NET) | Controllers → MediatR Pipeline → Handlers → Domain → Repos + External |

**Ejemplo — Clean Architecture con CQRS y MediatR (.NET):**

```mermaid
flowchart TD
    subgraph HTTP["HTTP layer — ASP.NET Controllers"]
        direction LR
        ctrlSolicitudes["SolicitudesCtrl\n(POST /solicitudes-firma)"]
        ctrlValidarT["ValidarTCtrl\n(OTP y huella)"]
        filter["AppExceptionFilter\n(Manejo excepciones)"]
    end

    subgraph App["Application layer — MediatR"]
        direction LR
        mediator["MediatR Pipeline\n(Validación + despacho)"]
        handlers["Command Handlers\n(IniciarSolicitud, GenerarOtp…)"]
    end

    subgraph Domain["Domain layer"]
        direction LR
        svcSolicitud["ServicioInicioSolicitud\n(Reglas de negocio)"]
        svcValidarT["Servicios ValidarT\n(OTP / biometría)"]
    end

    subgraph Infra["Infrastructure layer"]
        direction LR
        uow["UnitOfWork\n(Repos + SaveChanges)"]
        extIntegracion["IntegracionSvc\n(Cliente externo)"]
        extBlob["BlobStorageSvc\n(Upload huella)"]
    end

    %% Flechas solo entre capas — ninguna cruza hermanos
    ctrlSolicitudes & ctrlValidarT --> mediator
    mediator --> handlers
    handlers --> svcSolicitud & svcValidarT
    handlers -.-> uow
    svcSolicitud -.-> extIntegracion
    svcValidarT -.-> extIntegracion
    svcSolicitud -.-> extBlob

    style HTTP   fill:#EEF2FF,stroke:#6C63FF,stroke-width:1.5px
    style App    fill:#F0FDF4,stroke:#16A34A,stroke-width:1.5px
    style Domain fill:#FFF7ED,stroke:#EA580C,stroke-width:1.5px
    style Infra  fill:#F8F8F8,stroke:#888,stroke-width:1.5px
```

**Por qué esto es mejor que C4Component nativo aquí:**
- Las capas son la información más importante — merecen ser la estructura visual
- Flechas sólidas (`-->`) para llamadas síncronas, punteadas (`-.->`) para dependencias hacia infraestructura externa
- El color por capa hace inmediatamente visible si hay una dependencia que "salta" capas (violación de arquitectura limpia)
- Escala sin cruce de líneas hasta ~5 componentes por capa

**Cuándo volver a C4Component nativo:**
- El componente no tiene capas claras (un worker simple, un servicio utilitario)
- Hay menos de 6 componentes en total y sin dependencias cruzadas
- El diagrama es para stakeholders que no conocen Clean Architecture (C4 nativo es más neutral)

---

## Common Architecture Patterns (right-sized)

### Monolith

```mermaid
C4Container
    title Containers — Monolithic application

    Person(user, "User")

    Container_Boundary(system, "Application") {
        Container(app, "Web Application", "Ruby on Rails", "All-in-one application")
        ContainerDb(db, "Database", "PostgreSQL", "All application data")
        ContainerDb(cache, "Cache", "Redis", "Session store")
    }

    Rel(user, app, "Uses", "HTTPS")
    Rel(app, db, "Reads/writes", "SQL")
    Rel(app, cache, "Caches sessions", "Redis protocol")
```

### Three-tier

```mermaid
C4Container
    title Containers — Three-tier architecture

    Person(user, "User")

    Container_Boundary(presentation, "Presentation tier") {
        Container(web, "Web Server", "Nginx", "Static files and reverse proxy")
        Container(app, "App Server", "Node.js", "Server-side rendering")
    }

    Container_Boundary(business, "Business tier") {
        Container(api, "API Server", "Java / Spring Boot", "Business logic and REST API")
    }

    Container_Boundary(data, "Data tier") {
        ContainerDb(db, "Database", "MySQL", "Persistent data storage")
    }

    Rel(user, web, "Uses", "HTTPS")
    Rel(web, app, "Proxies to", "HTTP")
    Rel(app, api, "Calls", "REST/HTTP")
    Rel(api, db, "Reads/writes", "SQL/TCP")
```

### Event-driven (small)

```mermaid
---
config:
  layout: elk
  elk:
    mergeEdges: true
---
C4Container
    title Containers — Event-driven core

    Person(user, "User")
    Container(frontend, "Frontend", "React", "User interface")
    Container(api, "API Gateway", "Kong", "Routing and auth")

    Container_Boundary(services, "Services") {
        Container(order, "Order Service", "Java", "Order lifecycle")
        Container(inventory, "Inventory Service", "Go", "Stock management")
        Container(notification, "Notification Service", "Node.js", "Email and SMS")
    }

    ContainerQueue(events, "Event Bus", "Kafka", "Async event streaming")

    Rel(user, frontend, "Uses", "HTTPS")
    Rel(frontend, api, "Calls", "HTTPS")
    Rel(api, order, "Routes to", "REST")
    Rel(order, events, "Publishes OrderCreated", "Kafka")
    Rel(events, inventory, "Consumes events", "Kafka")
    Rel(events, notification, "Consumes events", "Kafka")
```

---

## Anti-patterns to Avoid

### ❌ Too many services in one diagram

```mermaid
%% BAD — 12 services + 20 relationships = unreadable
C4Container
    Container_Boundary(b, "System") {
        Container(s1, "Service 1", "Tech")
        Container(s2, "Service 2", "Tech")
        Container(s3, "Service 3", "Tech")
        Container(s4, "Service 4", "Tech")
        Container(s5, "Service 5", "Tech")
        Container(s6, "Service 6", "Tech")
        Container(s7, "Service 7", "Tech")
        Container(s8, "Service 8", "Tech")
        Container(s9, "Service 9", "Tech")
        Container(s10, "Service 10", "Tech")
        Container(s11, "Service 11", "Tech")
        Container(s12, "Service 12", "Tech")
    }
    %% 20+ Rel() lines here → spaghetti
```

✅ **Fix:** Split into 3–4 diagrams by bounded context (Auth, Orders, Catalog, Notifications).

---

### ❌ Mixing C4 levels

```mermaid
%% BAD — Context diagram that also shows internal containers
C4Context
    System_Boundary(platform, "Platform") {
        Container(api, "API", "Node.js")   %% WRONG: containers inside a context diagram
        ContainerDb(db, "DB", "Postgres")  %% WRONG: same
    }
```

✅ **Fix:** Context diagram shows `System(platform, ...)` as a single opaque box. Internals belong in C4Container.

---

### ❌ Long relationship labels without offsets

```mermaid
%% BAD — labels overlap because they're placed at the same midpoint
C4Context
    Rel(a, b, "Sends authentication tokens and session data")
    Rel(b, a, "Returns validated user identity and permissions")
```

✅ **Fix:** Keep labels short (verb + noun, max 5 words) and use `UpdateRelStyle` offsets:

```mermaid
C4Context
    Rel(a, b, "Authenticates via", "HTTPS")
    Rel(b, a, "Returns token", "JSON")
    UpdateRelStyle(a, b, $offsetX="-30", $offsetY="-10")
    UpdateRelStyle(b, a, $offsetX="30", $offsetY="10")
```

---

## Best Practices

1. **Always use ELK for Container and Component** — Add the `layout: elk` config block by default. This is not optional — every C4Container and C4Component diagram requires it.
2. **Always add `UpdateLayoutConfig`** — End every C4Container diagram with `UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="2")` to prevent single-column collapse.
3. **One level per diagram** — Never mix Context and Container logic in the same diagram.
4. **Respect the size budget** — 6–8 containers per boundary, 8–10 elements in Context.
5. **Split by bounded context** — When a Container diagram grows, split by domain area.
6. **Keep names consistent** — The same service must have the same name at every level.
7. **Show key relationships only** — Every `Rel()` must convey something important. Omit CRUD noise.
8. **Use `Container_Ext` for known services** — When referencing a service documented in another diagram, show it as `_Ext`.
9. **Use `UpdateRelStyle` offsets** — Prevent label collisions on bidirectional or close relationships.
10. **Add technology to Container/Component** — The third parameter (technology) is mandatory at these levels.
11. **Link your diagrams** — Include a navigation section in your docs pointing from Context → Container → Component.
