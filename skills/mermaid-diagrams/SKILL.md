---
name: mermaid-diagrams
description: Creates professional software diagrams using Mermaid syntax. Use this skill whenever users need to diagram, visualize, or document software — system architecture (C4 context/container/component), cloud infrastructure, class models, database schemas, sequence flows, flowcharts, state machines, git graphs, or Gantt charts. Trigger on "diagram", "visualize", "show the flow", "model this", "map out", or any request involving system design, code structure, database schemas, or application flows.
---

# Mermaid Diagramming

Create professional software diagrams using Mermaid's text-based syntax. Mermaid renders diagrams from simple text definitions, making diagrams version-controllable, easy to update, and maintainable alongside code.

## Core Syntax Structure

All Mermaid diagrams follow this pattern:

```mermaid
diagramType
  definition content
```

**Key principles:**
- First line declares diagram type (e.g., `classDiagram`, `sequenceDiagram`, `flowchart`)
- Use `%%` for comments
- Line breaks and indentation improve readability but aren't required
- Unknown words break diagrams; parameters fail silently

---

## Diagram Type Selection Guide

Choose based on **what you need to communicate**, not just what the subject is.

| Goal | Diagram type | When to use |
|---|---|---|
| Show a system and its users/external systems | **C4Context** | Starting point for any architecture doc |
| Show apps, databases, services inside a system | **C4Container** | For architects and tech leads |
| Show internal structure of one container | **C4Component** | For developers on a specific service |
| Any C4 level with explicit layers (Clean Arch, DDD, CQRS, Hexagonal) | **flowchart TD** with `subgraph direction LR` | When you can name the layers: HTTP → App → Domain → Infra, or similar |
| C4Context or C4Container with a hub (one node connecting to 4+ others) or bow-tie (actors → system → many externals) | **flowchart TD** with `subgraph direction LR` per group | Hub-and-spoke or bow-tie topologies are always unreadable in native C4 regardless of ELK — always use layered flowchart instead |
| Show cloud infrastructure and deployments | **architecture-beta** | AWS/GCP/K8s infra, CI/CD pipelines |
| Show step-by-step process or decision tree | **flowchart** | Workflows, algorithms, user journeys |
| Show interactions between components over time | **sequenceDiagram** | API flows, auth flows, integrations |
| Show classes, entities, and OOP relationships | **classDiagram** | Domain models, design patterns |
| Show database tables and their relationships | **erDiagram** | Schema design, data modeling |
| Show state transitions of an entity | **stateDiagram-v2** | Order lifecycle, session state |
| Show Git branching strategy | **gitGraph** | Branch models, release flows |
| Show project timeline | **gantt** | Sprint planning, roadmaps |

> **Rule of thumb:** If you're documenting *what exists* (architecture), use C4 or architecture-beta.
> If you're documenting *what happens* (a process or flow), use flowchart or sequenceDiagram.

---

## ⚠️ Diagram Size Budget — Read Before Drawing

This is the most important section. Violating these limits produces unreadable diagrams with crossing lines and overlapping labels.

### Hard limits per diagram

| Diagram type | Max nodes/elements | Max relationships |
|---|---|---|
| C4Context | 8–10 elements total | 10 |
| C4Container | 6–8 containers per boundary | 12 |
| C4Component | 6–8 components | 10 |
| flowchart | 10–12 nodes | 12 |
| sequenceDiagram | 6 participants | — |
| classDiagram | 8 classes | — |
| erDiagram | 10 entities | — |
| architecture-beta | 12 services | — |

### What to do when you exceed the budget

**Split by zoom level** — C4 is hierarchical by design. Never put everything in one diagram:
- Context → shows 1 system + external actors. No internals.
- Container → shows internals of that 1 system only. External systems are boxes, not expanded.
- Component → shows internals of 1 container only.

**Split by domain** — If a Container diagram has 12+ services, draw one diagram per bounded context (e.g., "Auth & Users", "Orders & Payments", "Catalog & Search").

**Split by flow** — For complex flowcharts, draw one diagram per happy path and one per error path.

> ✅ Three focused diagrams are always better than one dense diagram.
> ❌ Never add more than 2 `Rel()` lines per element in C4 before asking whether to split.

---

## Layout Strategy

Mermaid's automatic layout (dagre) struggles with dense diagrams. Use these strategies proactively.

### Strategy 1 — Horizontal layers (best for Container/Component)

Force top-to-bottom flow by organizing elements in clear tiers. All arrows go downward; none cross.

```mermaid
flowchart TD
    subgraph Presentation["Presentation layer"]
        direction LR
        web[Web App\nReact]
        mobile[Mobile App\nReact Native]
    end

    subgraph API["API layer"]
        direction LR
        gateway[API Gateway\nNode.js]
        auth[Auth Service\nNode.js]
    end

    subgraph Data["Data layer"]
        direction LR
        db[(PostgreSQL)]
        cache[(Redis)]
    end

    web & mobile --> gateway
    gateway --> auth
    gateway --> db
    auth --> cache
```

**Why this works:** arrows only travel between layers (downward), never cross siblings at the same level.

### Strategy 2 — ELK layout (best for complex graphs)

**REQUIRED for all C4Container and C4Component diagrams.** Apply by default — do not wait to see crossed lines. ELK's algorithm handles dense connection graphs significantly better than the default dagre layout.

```mermaid
---
config:
  layout: elk
  elk:
    mergeEdges: true
    nodePlacementStrategy: BRANDES_KOEPF
---
flowchart TD
    A --> B
    A --> C
    B --> D
    C --> D
```

**When to switch to ELK:**
- More than 10 nodes in a single diagram
- Any node has 3+ outgoing connections
- Lines are visually crossing other boxes (not their source/target)
- You are using C4Container with multiple boundaries

**ELK node placement strategies:**
| Strategy | Best for |
|---|---|
| `BRANDES_KOEPF` | General balanced layout (default) |
| `NETWORK_SIMPLEX` | Dense graphs with many edges |
| `LINEAR_SEGMENTS` | Strict hierarchical flows |

### Strategy 3 — Explicit direction per subgraph

When a flowchart mixes horizontal and vertical sections, control each subgraph independently:

```mermaid
flowchart TB
    subgraph one
        direction LR
        A --> B --> C
    end
    subgraph two
        direction TB
        D --> E
        D --> F
    end
    one --> two
```

### Strategy 4 — Split and link (for very complex systems)

For systems too large for any single diagram, create a suite of focused diagrams and link them:

```markdown
## Architecture Overview

See the diagrams below. Each links to the next level of detail.

- [System Context](./context.md) — who uses the system
- [Container: Auth Domain](./containers-auth.md) — authentication services
- [Container: Order Domain](./containers-orders.md) — order processing services
- [Sequence: Checkout Flow](./sequence-checkout.md) — step-by-step checkout
```

---

## ⛔ C4 Pre-Generation Checklist — Run Before Drawing Any C4 Diagram

Before writing a single line of C4 syntax, answer these questions:

1. **Element count** — Count the elements you plan to include. If > 8 for Context, or > 6 per boundary for Container/Component → split first, draw after.
2. **Topology check** — Identify the structure of the diagram before choosing a type:
   - **Named layers** (HTTP → App → Domain → Infra, or similar) → use `flowchart TD` with `subgraph direction LR` per layer.
   - **Hub-and-spoke** (one node with 4+ connections, e.g. an API gateway routing to 4+ services) → use `flowchart TD` with the hub in its own horizontal row. Native C4 cannot handle this cleanly regardless of ELK.
   - **Bow-tie / groups** (actors on one side, system in the middle, external systems on the other — typical C4Context with 3+ persons and 4+ external systems) → use `flowchart TD` with `subgraph` for each group. A central node with 7+ lines is always unreadable in native C4.
   - **Small flat diagram** (≤ 6 containers, no dominant hub) → native C4Container or C4Context with ELK is fine.
3. **ELK required?** — Using native C4Container or C4Component? → ELK layout is **MANDATORY**. Add the config block. No exceptions.
4. **Grid control** — Using native C4Container? → **ALWAYS** add `UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="2")` at the end of the diagram.
5. **Label length** — Keep all `Rel()` labels under 5 words. Add `UpdateRelStyle` offsets if there are bidirectional or parallel relationships.

---

## C4 Model — Choosing the Right Level

> ⚠️ **ANTES de generar cualquier diagrama C4**, leer la referencia completa en
> [references/c4-diagrams.md](references/c4-diagrams.md). Contiene reglas específicas por tipo de arquitectura
> (Clean Architecture, CQRS, Hexagonal) que tienen **prioridad** sobre los lineamientos generales de este archivo,
> incluyendo templates exactos para patrones comunes.

The C4 model's value comes from its hierarchy. Each level has a specific audience.

```
Context  →  "What is this system and who uses it?"      Audience: stakeholders, PMs
    ↓
Container → "What are the major pieces inside?"          Audience: architects, tech leads
    ↓
Component → "What's inside this one service/container?" Audience: developers
    ↓
Code      → Use classDiagram for this level
```

**Golden rules:**
1. A Context diagram never shows what's inside the system boundary.
2. A Container diagram never expands external systems — they stay as simple boxes.
3. A Component diagram focuses on exactly one container. Everything else is external context.
4. Names must be consistent across all levels. If it's called "Order Service" in Container, it's "Order Service" in Component.

See **[references/c4-diagrams.md](references/c4-diagrams.md)** for full syntax, element types, layout patterns, and anti-patterns.

---

## Quick Start Examples

### C4 Context
```mermaid
C4Context
    title System context — E-commerce platform

    Person(customer, "Customer", "Browses and buys products")
    Person(admin, "Administrator", "Manages catalog and orders")

    System(platform, "E-Commerce Platform", "Online shopping platform")

    System_Ext(payment, "Payment Gateway", "Stripe / PayU")
    System_Ext(email, "Email Service", "SendGrid / SES")

    Rel(customer, platform, "Browses and buys")
    Rel(admin, platform, "Manages")
    Rel(platform, payment, "Processes payments", "HTTPS")
    Rel(platform, email, "Sends notifications", "SMTP")
```

### C4 Container (layered approach — avoids crossing lines)

> **Nota:** Este ejemplo con `C4Container` + ELK es adecuado para sistemas sin capas explícitas.
> Si el sistema implementa Clean Architecture, DDD o CQRS, usar `flowchart TD` con subgraphs por capa.
> Ver "Proyectos con arquitectura por capas" en [references/c4-diagrams.md](references/c4-diagrams.md).

```mermaid
---
config:
  layout: elk
  elk:
    mergeEdges: true
---
C4Container
    title Containers — E-commerce platform

    Person(customer, "Customer")

    Container_Boundary(frontend, "Frontend") {
        Container(web, "Web App", "React", "Browser UI")
        Container(mobile, "Mobile App", "React Native", "iOS/Android")
    }

    Container_Boundary(backend, "Backend") {
        Container(api, "API Gateway", "Node.js", "Routes requests, validates JWT")
        Container(orders, "Order Service", "Python/FastAPI", "Creates and tracks orders")
    }

    Container_Boundary(data, "Data") {
        ContainerDb(db, "Main DB", "PostgreSQL", "Users, orders")
        ContainerDb(cache, "Cache", "Redis", "Sessions, hot data")
    }

    Rel(customer, web, "Uses", "HTTPS")
    Rel(customer, mobile, "Uses", "HTTPS")
    Rel(web, api, "Calls", "HTTPS/JSON")
    Rel(mobile, api, "Calls", "HTTPS/JSON")
    Rel(api, orders, "Routes to", "REST")
    Rel(orders, db, "Reads/writes", "SQL")
    Rel(api, cache, "Caches", "Redis protocol")
```

### Sequence Diagram
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant API
    participant DB

    User->>+API: POST /login
    API->>+DB: Query credentials
    DB-->>-API: User record

    alt Valid credentials
        API-->>-User: 200 OK + JWT
    else Invalid credentials
        API-->>User: 401 Unauthorized
    end
```

### Flowchart (layered, no crossing lines)
```mermaid
flowchart TD
    Start([User visits site]) --> Auth{Authenticated?}
    Auth -->|No| Login[Show login page]
    Auth -->|Yes| Dashboard[Show dashboard]
    Login --> Creds[Enter credentials]
    Creds --> Validate{Valid?}
    Validate -->|Yes| Dashboard
    Validate -->|No| Error[Show error]
    Error --> Login
```

### Architecture diagram (cloud infrastructure)
```mermaid
architecture-beta
    group vpc(cloud)[Private VPC]

    service lb(server)[Load Balancer]
    service api1(server)[API Server 1] in vpc
    service api2(server)[API Server 2] in vpc
    service db(database)[PostgreSQL] in vpc

    lb:R --> L:api1
    lb:R --> L:api2
    api1:R --> L:db
    api2:R --> L:db
```

### ERD
```mermaid
erDiagram
    USER ||--o{ ORDER : places
    ORDER ||--|{ LINE_ITEM : contains
    PRODUCT ||--o{ LINE_ITEM : includes

    USER {
        uuid id PK
        string email UK
        string name
        datetime created_at
    }
    ORDER {
        uuid id PK
        uuid user_id FK
        decimal total
        datetime created_at
    }
```

---

## Detailed References

For in-depth guidance on each diagram type:

- **[references/c4-diagrams.md](references/c4-diagrams.md)** — C4 syntax, layout patterns, anti-patterns, split strategies
- **[references/sequence-diagrams.md](references/sequence-diagrams.md)** — Participants, messages, alt/opt/par/loop/break, notes, autonumber
- **[references/flowcharts.md](references/flowcharts.md)** — Node shapes, connections, subgraphs, layered layout, styling
- **[references/architecture-diagrams.md](references/architecture-diagrams.md)** — Cloud infrastructure, icons, groups, CI/CD pipelines
- **[references/class-diagrams.md](references/class-diagrams.md)** — Relationships, multiplicity, stereotypes, DDD patterns
- **[references/erd-diagrams.md](references/erd-diagrams.md)** — Entities, cardinality, constraints, common schema patterns
- **[references/advanced-features.md](references/advanced-features.md)** — Themes, layout options, styling, export, accessibility

---

## Configuration, Theming and Export

For full details on themes, layout config, look options, SVG export, and rendering environments, see **[references/advanced-features.md](references/advanced-features.md)**.

Quick reference:
- Themes: `default`, `forest`, `dark`, `neutral`, `base`
- Layouts: `dagre` (default, simple) · `elk` (complex diagrams)
- Look: `classic` · `handDrawn`
- Export: `mmdc -i diagram.mmd -o output.png` (via `@mermaid-js/mermaid-cli`)
- Live preview: [mermaid.live](https://mermaid.live)

---

## Rendering Environments — Syntax by Platform

Before generating, ask or infer where the diagram will be published. Block syntax varies by platform:

| Platform | Opening | Closing |
|---|---|---|
| GitHub, GitLab, VS Code, mermaid.live | ` ```mermaid ` | ` ``` ` |
| Azure DevOps Wiki | `::: mermaid` | `:::` |
| Confluence (with plugin) | `{mermaid}` | `{mermaid}` |

> If the target is **Azure DevOps Wiki**, all blocks must use `::: mermaid` syntax. Standard ` ```mermaid ` blocks will not render and require full conversion.

---

## Common Pitfalls

| Problem | Cause | Fix |
|---|---|---|
| Lines crossing through unrelated boxes | Too many nodes, dagre layout | Switch to `layout: elk` or split diagram |
| Labels overlapping | Text too long or nodes too close | Shorten labels; use 2-line format (name + tech) |
| Diagram looks cluttered | Too many relationships | Remove non-essential `Rel()` lines; split by domain |
| C4 diagram shows everything | Mixing levels | One level per diagram — never nest Context + Container logic |
| Special characters break syntax | `{}`, `#`, `>` unescaped | Wrap labels in quotes: `["label with {braces}"]` |
| Diagram doesn't render | Syntax error | Validate at [mermaid.live](https://mermaid.live) |
| `\n` appears literal in diagram | Label with quotes: `["text\nMore"]` — `\n` only works without quotes | Use `<br/>`: `["text<br/>More"]` |
| `\n` literal in edge label | `\|"verb\ntechnology"\|` | Use separator: `\|"verb — technology"\|` |
| Mermaid edit introduces Markdown linting warnings | `replace_all` on full `.md` file affects surrounding Markdown | Use `Edit` targeting only the specific diagram block, not `replace_all` on the whole file |

---

## Best Practices

1. **Respect the size budget** — Split early, split often. See the budget table above.
2. **Use ELK for anything complex** — Default to `layout: elk` for C4Container and any diagram with 8+ nodes.
3. **Organize in layers** — Use `subgraph` with `direction LR` inside a `flowchart TD` to create clean horizontal tiers.
4. **One concept per diagram** — Don't combine a Context and Container view in the same diagram.
5. **Use meaningful names** — Labels should be self-documenting. Avoid abbreviations.
6. **Comment with `%%`** — Explain non-obvious relationships and groupings.
7. **Keep names consistent** — The same component must have the same name at every C4 level.
8. **Version control** — Store `.mmd` files alongside your code. Treat them like source.
9. **Validate often** — Check syntax in [mermaid.live](https://mermaid.live) as you write.
10. **Iterate** — Start with a skeleton (nodes only, no styling), add relationships, then refine.
11. **`classDiagram` default direction** — Use `direction LR` when there are 4+ classes. Produces the classic horizontal UML layout, more readable than the default `direction TB`.
12. **Always add `UpdateLayoutConfig`** — Every C4Container diagram gets `UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="2")` at the end to prevent single-column collapse.
