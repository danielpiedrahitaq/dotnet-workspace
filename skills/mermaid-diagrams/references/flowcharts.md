# Flowcharts

Flowcharts visualize processes, algorithms, decision trees, and user journeys. They show step-by-step progression through a system or workflow.

---

## Size Budget

| Limit | Value |
|---|---|
| Max nodes | 10–12 |
| Max decision branches | 4–5 |
| Max subgraphs | 4 |

If you exceed these limits, split by: happy path vs error paths, phases of a process (e.g., validation → processing → notification), or user role.

---

## Basic Syntax

```mermaid
flowchart TD
    A --> B
```

**Directions:**
- `TD` or `TB` — Top to Bottom (default, best for processes)
- `LR` — Left to Right (good for pipelines)
- `BT` — Bottom to Top
- `RL` — Right to Left

---

## Layered Layout Pattern

This is the recommended layout for any diagram with multiple tiers (frontend/backend/data, presentation/logic/storage). It avoids crossing lines by keeping arrows between layers only — never across siblings.

```mermaid
flowchart TD
    subgraph Presentation["Presentation layer"]
        direction LR
        web["Web App\n(React)"]
        mobile["Mobile App\n(React Native)"]
    end

    subgraph Logic["Business logic layer"]
        direction LR
        api["API Gateway\n(Node.js)"]
        svc["Order Service\n(Python)"]
    end

    subgraph Storage["Storage layer"]
        direction LR
        db[("PostgreSQL")]
        cache[("Redis")]
    end

    web & mobile --> api
    api --> svc
    svc --> db
    api --> cache

    style Presentation fill:#EEF2FF,stroke:#6C63FF,stroke-width:2px
    style Logic fill:#F0FDF4,stroke:#16A34A,stroke-width:2px
    style Storage fill:#FFF7ED,stroke:#EA580C,stroke-width:2px
```

**Why it works:**
- `direction LR` inside each subgraph lines up siblings horizontally
- Parent direction `TD` ensures layers flow top-to-bottom
- Arrows only connect across layers, never within the same layer horizontally
- Result: zero crossing lines regardless of the number of services per tier

---

## Node Shapes

### Common shapes

```mermaid
flowchart LR
    A[Rectangle — process step]
    B([Rounded — start or end])
    C{Diamond — decision}
    D[(Cylinder — database)]
    E((Circle — event or endpoint))
    F[[Double border — subroutine]]
    G[/Parallelogram — input or output/]
    H>"Flag — annotation"]
```

### Shape reference

| Shape | Syntax | Use for |
|---|---|---|
| Rectangle | `[Label]` | Process steps, actions |
| Rounded rectangle | `([Label])` | Start and end nodes |
| Stadium / pill | `(Label)` | Soft start/end variants |
| Diamond | `{Label?}` | Decisions, conditions |
| Cylinder | `[(Label)]` | Databases, storage |
| Circle | `((Label))` | Events, states |
| Double border | `[[Label]]` | Subroutine calls |
| Parallelogram | `[/Label/]` | Input / output |
| Flag | `>Label]` | Annotations, notes |

---

## Connections

```mermaid
flowchart LR
    A --> B                    %% Solid arrow
    C --- D                    %% Open line, no arrow
    E -->|Label| F             %% Arrow with label
    G -.-> H                   %% Dotted arrow
    I -.Label.-> J             %% Dotted arrow with label
    K ==> L                    %% Thick arrow
    M ==Label==> N             %% Thick arrow with label
```

### Chaining (cleaner syntax for linear flows)

```mermaid
flowchart LR
    A --> B --> C --> D

    %% Multi-target
    E --> F & G --> H
```

---

## Subgraphs

Group related nodes with a visual boundary:

```mermaid
flowchart TB
    Start([Start])

    subgraph Validation["Input validation"]
        Check{Valid?}
        Error[Show errors]
        Check -->|No| Error --> Check
    end

    subgraph Processing["Core processing"]
        Save[(Save to DB)]
        Notify[Send notification]
    end

    End([Done])

    Start --> Check
    Check -->|Yes| Save
    Save --> Notify
    Notify --> End
```

### Nested subgraphs

```mermaid
flowchart TB
    subgraph Outer["Production environment"]
        subgraph Inner["Application servers"]
            A[Server 1]
            B[Server 2]
        end
        C[(Database)]
    end
    Inner --> C
```

### Subgraph direction override

```mermaid
flowchart LR
    subgraph one
        direction TB
        A1 --> A2
    end

    subgraph two
        direction TB
        B1 --> B2
    end

    one --> two
```

---

## Styling

### Class-based (preferred — reusable)

```mermaid
flowchart LR
    A[Success]:::success
    B[Warning]:::warning
    C[Error]:::error

    classDef success fill:#00b894,stroke:#00a383,color:#fff
    classDef warning fill:#fdcb6e,stroke:#e8b923,color:#333
    classDef error fill:#ff6b6b,stroke:#ee5253,color:#fff

    A --> B --> C
```

### Node-specific styling

```mermaid
flowchart LR
    A[Node A]
    B[Node B]

    style A fill:#6C63FF,stroke:#4B44CC,color:#fff
    style B fill:#4ecdc4,stroke:#2ab7b0,color:#fff

    A --> B
```

### Link styling

```mermaid
flowchart LR
    A --> B
    B --> C

    linkStyle 0 stroke:#ff6b6b,stroke-width:3px
    linkStyle 1 stroke:#4ecdc4,stroke-width:2px,stroke-dasharray:5,5
```

---

## Examples

### User registration flow

```mermaid
flowchart TD
    Start([User opens registration]) --> Form[Show registration form]
    Form --> Input[User enters details]
    Input --> Validate{Input valid?}

    Validate -->|No| Errors[Show validation errors]
    Errors --> Form

    Validate -->|Yes| CheckEmail{Email exists?}
    CheckEmail -->|Yes| EmailError[Email already registered]
    EmailError --> Form

    CheckEmail -->|No| CreateAccount[Create account]
    CreateAccount --> HashPassword[Hash password]
    HashPassword --> SaveDB[(Save to database)]
    SaveDB --> SendEmail[Send verification email]
    SendEmail --> Success([Show success — check your email])

    style Start fill:#6C63FF,stroke:#4B44CC,color:#fff
    style Success fill:#00b894,stroke:#00a383,color:#fff
    style EmailError fill:#ff6b6b,stroke:#ee5253,color:#fff
```

### CI/CD pipeline

```mermaid
flowchart LR
    subgraph Dev["Developer"]
        direction TB
        commit[Commit code]
        push[Push to repo]
        commit --> push
    end

    subgraph CI["Continuous integration"]
        direction TB
        trigger[Trigger pipeline]
        lint[Lint]
        test[Run tests]
        build[Build image]
        trigger --> lint --> test --> build
    end

    subgraph CD["Continuous deployment"]
        direction TB
        staging[Deploy to staging]
        e2e[E2E tests]
        approval{QA approved?}
        staging --> e2e --> approval
    end

    subgraph Prod["Production"]
        direction TB
        deploy[Deploy to production]
        health{Health check?}
        rollback[Rollback]
        deploy --> health
        health -->|Fail| rollback
    end

    push --> trigger
    build --> staging
    approval -->|Yes| deploy
    approval -->|No| fix[Fix issues] --> Dev

    test -->|Fail| notify[Notify developer] --> fix

    style CI fill:#EEF2FF,stroke:#6C63FF,stroke-width:2px
    style CD fill:#F0FDF4,stroke:#16A34A,stroke-width:2px
    style Prod fill:#FFF7ED,stroke:#EA580C,stroke-width:2px
```

### Decision matrix

```mermaid
flowchart TD
    Start([Choose deployment strategy]) --> Env{Environment?}

    Env -->|Development| DevCheck{Tests pass?}
    DevCheck -->|Yes| DevDeploy[Auto-deploy to dev]
    DevCheck -->|No| Block[Block deployment]

    Env -->|Staging| StageCheck{All checks pass?}
    StageCheck -->|Yes| StageDeploy[Deploy to staging]
    StageCheck -->|No| Block

    Env -->|Production| ProdType{Change type?}
    ProdType -->|Hotfix| Urgent{Critical bug?}
    Urgent -->|Yes| FastTrack[Emergency approval + deploy]
    Urgent -->|No| Normal

    ProdType -->|Feature| Normal{Approved?}
    Normal -->|Yes| Schedule{Deploy window?}
    Normal -->|Pending| Wait[Wait for approval]
    Normal -->|Rejected| Block

    Schedule -->|Now| Immediate[Deploy now]
    Schedule -->|Scheduled| Queue[Queue for window]

    DevDeploy & StageDeploy & FastTrack & Immediate & Queue --> Monitor[Monitor metrics]
    Monitor --> Done([Complete])
```

---

## Anti-patterns to Avoid

### ❌ Feedback loops drawn as rings

Placing stages around a circle creates collision and spacing problems in Mermaid. The ring shape is an illustration, not a flowchart — Mermaid's engine places shapes on a Cartesian grid, not a ring.

```
%% BAD — don't do this with circular flows
flowchart LR
    A --> B --> C --> D --> A   %% looks ok with 4 nodes but breaks with more
```

✅ **Fix:** Use a stepper or show the loop as a return arrow on a linear layout:

```mermaid
flowchart LR
    A[Initialize] --> B[Process] --> C{Continue?}
    C -->|Yes| B
    C -->|No| D[Exit]
```

---

### ❌ All nodes the same shape

```mermaid
%% BAD — no visual distinction between actions, decisions, and databases
flowchart TD
    A[Check user] --> B[Is valid?] --> C[Save to DB] --> D[Send email]
```

✅ **Fix:** Use shape conventions consistently:

```mermaid
flowchart TD
    A[Check user] --> B{Is valid?}
    B -->|Yes| C[(Save to DB)]
    C --> D[Send email]
    B -->|No| E[Show error]
```

---

### ❌ Too many nodes per diagram

```mermaid
%% BAD — 15+ nodes in one diagram makes it impossible to follow
flowchart TD
    A --> B --> C --> D --> E --> F --> G --> H --> I --> J --> K --> L --> M --> N --> O
```

✅ **Fix:** Split by phase. Each phase gets its own diagram. Link them in documentation.

---

## Best Practices

1. **Use `TD` for processes, `LR` for pipelines** — Match direction to how humans read the flow
2. **Enforce shape conventions** — Rectangles for actions, diamonds for decisions, cylinders for storage
3. **Layer with subgraphs** — Use `direction LR` inside subgraphs with a `TD` parent for tier layouts
4. **Color code meaningfully** — Green for success, red for error, yellow for warning — and use `classDef`
5. **Start and end with rounded nodes** — `([Start])` and `([End])` mark entry and exit clearly
6. **Keep decision labels short** — `|Yes|` and `|No|`, not `|Validation passed|`
7. **Don't draw rings** — Use return arrows for loops, not circular topology
8. **Split at 10+ nodes** — One diagram per happy path, one per error path
9. **Use `layout: elk`** when the diagram has 8+ nodes or any node with 3+ connections
10. **Group with subgraphs** — Visual boundaries help readers orient themselves before reading individual steps
