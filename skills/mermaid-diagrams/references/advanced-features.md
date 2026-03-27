# Advanced Mermaid Features

Advanced configuration, styling, theming, layout strategies, and integration patterns for production-quality diagrams.

---

## Layout Engine Decision Guide

Choosing the right layout engine is the single most impactful decision for diagram readability.

| Situation | Use | Why |
|---|---|---|
| Simple diagram, ≤8 nodes, few edges | `dagre` (default) | Faster render, clean for simple graphs |
| C4Container or C4Component (always) | `elk` | Avoids edge crossings through boxes |
| 10+ nodes in any diagram | `elk` | Handles density much better |
| Any node has 3+ outgoing edges | `elk` | Dagre creates crossing lines in these cases |
| Lines visually pass through unrelated boxes | `elk` | This is dagre's main failure mode |
| Complex microservices architecture | `elk` + `mergeEdges: true` | Collapses parallel edges, reduces noise |

**Default to ELK for architecture diagrams. Only use dagre for simple flows.**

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
```

### ELK Node Placement Strategies

| Strategy | Best for |
|---|---|
| `BRANDES_KOEPF` | General balanced layout — good default |
| `NETWORK_SIMPLEX` | Dense graphs with many crossing edges |
| `LINEAR_SEGMENTS` | Strict hierarchical flows (linear pipelines) |
| `SIMPLE` | Very fast render for large diagrams, lower quality |

---

## Frontmatter Configuration

Add YAML configuration at the top of any diagram:

```mermaid
---
config:
  theme: base
  layout: elk
  look: classic
  elk:
    mergeEdges: true
    nodePlacementStrategy: BRANDES_KOEPF
  themeVariables:
    primaryColor: "#6C63FF"
    primaryTextColor: "#fff"
    primaryBorderColor: "#4B44CC"
    lineColor: "#888"
    secondaryColor: "#4ecdc4"
    tertiaryColor: "#ffe66d"
---
flowchart TD
    A --> B
```

---

## Themes

### Built-in Themes

| Theme | Best for |
|---|---|
| `default` | General use, light backgrounds |
| `forest` | Green earth tones, natural feel |
| `dark` | Dark mode interfaces |
| `neutral` | Professional documents, print |
| `base` | Custom theming — start here and override |

### Theme Examples

```mermaid
---
config:
  theme: default
---
flowchart LR
    A[Start] --> B[Process] --> C{Decision}
    C -->|Yes| D[Action 1]
    C -->|No| E[Action 2]
```

```mermaid
---
config:
  theme: dark
---
flowchart LR
    A[Start] --> B[Process] --> C{Decision}
```

```mermaid
---
config:
  theme: forest
---
flowchart LR
    A[Start] --> B[Process] --> C[End]
```

### Custom Theme Variables

Override specific colors using `theme: base`:

```mermaid
---
config:
  theme: base
  themeVariables:
    primaryColor: "#ff6b6b"
    primaryTextColor: "#fff"
    primaryBorderColor: "#d63031"
    lineColor: "#74b9ff"
    secondaryColor: "#00b894"
    tertiaryColor: "#fdcb6e"
    background: "#f0f0f0"
    mainBkg: "#ffffff"
    textColor: "#333333"
    nodeBorder: "#333333"
    clusterBkg: "#f9f9f9"
    clusterBorder: "#666666"
---
flowchart TD
    A --> B --> C
```

---

## Look Options

### Classic Look (default)

```mermaid
---
config:
  look: classic
---
flowchart LR
    A --> B --> C
```

### Hand-Drawn Look

Informal, sketch-like style. Good for early-stage or internal documentation.

```mermaid
---
config:
  look: handDrawn
---
flowchart LR
    A --> B --> C
```

> **Tip:** Use `handDrawn` when sharing diagrams in discovery sessions or design reviews. It signals "this is a draft" and encourages feedback.

---

## Diagram-Specific Styling

### Flowchart — Class-based Styling

```mermaid
flowchart TD
    A[Success step]:::success
    B[Warning step]:::warning
    C[Error step]:::error

    classDef success fill:#00b894,stroke:#00a383,color:#fff
    classDef warning fill:#fdcb6e,stroke:#e8b923,color:#333
    classDef error fill:#ff6b6b,stroke:#ee5253,color:#fff

    A --> B --> C
```

### Flowchart — Node-Specific Styling

```mermaid
flowchart LR
    A[Node A]
    B[Node B]
    C[Node C]

    style A fill:#ff6b6b,stroke:#333,stroke-width:2px,color:#fff
    style B fill:#4ecdc4,stroke:#333,stroke-width:2px,color:#fff
    style C fill:#ffe66d,stroke:#333,stroke-width:2px,color:#333

    A --> B --> C
```

### Flowchart — Link Styling

```mermaid
flowchart LR
    A --> B
    B --> C
    C --> D

    linkStyle 0 stroke:#ff6b6b,stroke-width:3px
    linkStyle 1 stroke:#4ecdc4,stroke-width:2px
    linkStyle 2 stroke:#ffe66d,stroke-width:2px
```

### Subgraph Styling

```mermaid
flowchart TB
    subgraph Frontend
        A[Web App]
        B[Mobile App]
    end

    subgraph Backend
        C[API]
        D[Database]
    end

    A & B --> C
    C --> D

    style Frontend fill:#EEF2FF,stroke:#6C63FF,stroke-width:2px
    style Backend fill:#F0FDF4,stroke:#16A34A,stroke-width:2px
```

---

## Subgraph Direction Control

Control layout direction at the subgraph level independently from the overall diagram:

```mermaid
flowchart TB
    subgraph Presentation["Presentation layer"]
        direction LR
        web[Web App] --> spa[SPA]
    end

    subgraph Backend["Backend layer"]
        direction LR
        api[API Gateway] --> svc[Service]
    end

    Presentation --> Backend
```

This pattern produces clean horizontal tiers with downward flow between them — the recommended layout for architecture diagrams.

---

## Click Events and Links

Add interactive elements to flowcharts:

```mermaid
flowchart LR
    A[GitHub Repo]
    B[Documentation]
    C[Live Editor]

    click A "https://github.com/mermaid-js/mermaid" "Open GitHub"
    click B "https://mermaid.js.org" "View Docs"
    click C "https://mermaid.live" "Open Editor"

    A --> B --> C
```

---

## Complete Configuration Example

```mermaid
---
config:
  theme: base
  look: classic
  layout: elk
  elk:
    mergeEdges: true
    nodePlacementStrategy: BRANDES_KOEPF
  themeVariables:
    primaryColor: "#6C63FF"
    primaryTextColor: "#fff"
    primaryBorderColor: "#4B44CC"
    lineColor: "#888"
    secondaryColor: "#4ecdc4"
    tertiaryColor: "#fdcb6e"
---
flowchart TD
    subgraph Presentation["Presentation layer"]
        direction LR
        web["Web App\n(React)"]
        mobile["Mobile App\n(React Native)"]
    end

    subgraph Backend["Backend layer"]
        direction LR
        api["API Gateway\n(Node.js)"]
        svc["Order Service\n(Python)"]
    end

    subgraph Data["Data layer"]
        direction LR
        db[("PostgreSQL")]
        cache[("Redis")]
    end

    web & mobile --> api
    api --> svc
    svc --> db
    api --> cache

    style Presentation fill:#EEF2FF,stroke:#6C63FF,stroke-width:2px
    style Backend fill:#F0FDF4,stroke:#16A34A,stroke-width:2px
    style Data fill:#FFF7ED,stroke:#EA580C,stroke-width:2px
```

---

## Complex Styling — Infrastructure Example

```mermaid
flowchart TB
    subgraph production["Production environment"]
        direction LR
        lb[Load Balancer]

        subgraph servers["Application servers"]
            app1[Server 1]
            app2[Server 2]
            app3[Server 3]
        end

        cache[("Redis Cache")]
        db[("PostgreSQL")]
    end

    subgraph monitoring["Monitoring"]
        logs[Log Aggregator]
        metrics[Metrics Dashboard]
    end

    users([Users]) --> lb
    lb --> app1 & app2 & app3
    app1 & app2 & app3 --> cache
    app1 & app2 & app3 --> db
    app1 & app2 & app3 --> logs
    logs --> metrics

    style production fill:#E8F5E9,stroke:#4CAF50,stroke-width:2px
    style servers fill:#FFF3E0,stroke:#FF9800,stroke-width:2px
    style monitoring fill:#E3F2FD,stroke:#2196F3,stroke-width:2px

    classDef serverClass fill:#81C784,stroke:#4CAF50,color:#000
    class app1,app2,app3 serverClass
```

---

## Rendering Environments

**Native rendering (no setup needed):**
- GitHub / GitLab — renders Mermaid code blocks in Markdown automatically
- VS Code — install [Markdown Preview Mermaid Support](https://marketplace.visualstudio.com/items?itemName=bierner.markdown-mermaid)
- Notion, Obsidian, Confluence — built-in support

**Browser-based:**
- [Mermaid Live Editor](https://mermaid.live) — instant preview, syntax validation, and export

---

## SVG Export Options

```bash
# Standard PNG export
mmdc -i diagram.mmd -o output.png

# High-resolution SVG
mmdc -i diagram.mmd -o output.svg -w 1920 -H 1080

# White background (for documents)
mmdc -i diagram.mmd -o output.svg -b "#ffffff"

# Transparent background
mmdc -i diagram.mmd -o output.svg -b "transparent"

# With icon packs (for architecture-beta diagrams)
npm install @iconify-json/logos
mmdc --iconPacks @iconify-json/logos -i diagram.mmd -o output.svg

# Docker (no local install needed)
docker run --rm -v $(pwd):/data minlag/mermaid-cli -i /data/input.mmd -o /data/output.svg
```

---

## HTML Integration

```html
<!DOCTYPE html>
<html>
<head>
    <script type="module">
        import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
        mermaid.initialize({
            startOnLoad: true,
            theme: 'base',
            look: 'classic',
            layout: 'elk'
        });
    </script>
</head>
<body>
    <pre class="mermaid">
        flowchart LR
            A --> B --> C
    </pre>
</body>
</html>
```

## React Integration

```jsx
import React, { useEffect, useRef } from 'react';
import mermaid from 'mermaid';

mermaid.initialize({
    startOnLoad: false,
    theme: 'base',
    layout: 'elk'
});

function MermaidDiagram({ chart }) {
    const ref = useRef(null);

    useEffect(() => {
        if (ref.current) {
            mermaid.render('diagram', chart).then(({ svg }) => {
                ref.current.innerHTML = svg;
            });
        }
    }, [chart]);

    return <div ref={ref} />;
}
```

---

## Accessibility

```mermaid
---
config:
  theme: base
  themeVariables:
    primaryColor: "#0066cc"
    primaryTextColor: "#ffffff"
    primaryBorderColor: "#003d7a"
    lineColor: "#333333"
    background: "#ffffff"
    mainBkg: "#f0f0f0"
---
flowchart TD
    A[High contrast text] --> B[Clear labels]
    B --> C[Meaningful colors]
```

**Accessibility checklist:**
- Use high contrast color combinations (minimum 4.5:1 ratio for text)
- Never rely solely on color to convey meaning — add text labels
- Test with color-blindness simulators (e.g., [Coblis](https://www.color-blindness.com/coblis-color-blindness-simulator/))
- Include descriptive titles on all diagrams
- Provide text descriptions for complex diagrams alongside the visual

---

## Performance for Large Diagrams

```mermaid
---
config:
  layout: elk
  elk:
    mergeEdges: true
    nodePlacementStrategy: SIMPLE
---
flowchart TD
    %% SIMPLE strategy renders faster for large diagrams
    %% at the cost of some layout quality
```

**Performance tips:**
- Use `SIMPLE` placement strategy for diagrams with 20+ nodes when render time matters
- Enable `mergeEdges: true` to collapse parallel edges
- If a diagram takes >2 seconds to render, split it — the layout complexity is a signal the diagram is too dense
- For documentation sites, pre-render diagrams to SVG at build time rather than rendering in-browser

---

## Best Practices for Advanced Features

1. **Default to ELK** — Add `layout: elk` to any C4Container, C4Component, or flowchart with 8+ nodes
2. **Use `theme: base` for custom colors** — Other themes override your variables unexpectedly
3. **Pick one theme per documentation suite** — Consistency builds trust and readability
4. **Don't over-style** — 2–3 meaningful colors maximum. More colors = more noise
5. **Prefer `classDef` over `style`** — Reusable classes are easier to maintain
6. **Test `handDrawn` for drafts** — It communicates "work in progress" without words
7. **Use ELK for anything with crossed lines** — Switching layout engine is cheaper than manual rearrangement
8. **Comment `%%` complex configurations** — Explain non-obvious styling choices for future maintainers
9. **Version control theme configs** — Track theme changes alongside diagram changes
10. **Validate before committing** — Use [mermaid.live](https://mermaid.live) to verify syntax and appearance
