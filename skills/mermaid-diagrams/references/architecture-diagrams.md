# Architecture Diagrams

Architecture diagrams (`architecture-beta`) visualize cloud infrastructure, CI/CD pipelines, and physical deployment topology. Use this diagram type instead of C4 when you need to show infrastructure components (servers, load balancers, storage, networks) rather than software containers or components.

> **When to use `architecture-beta` vs C4:**
> - Use `architecture-beta` for: AWS/GCP/Azure infrastructure, Kubernetes clusters, CI/CD pipelines, network topology, physical or virtual machine layouts.
> - Use `C4Container` for: software services, APIs, databases, and their logical relationships.
> They complement each other — a C4Container diagram documents *what* the services are; an architecture-beta diagram documents *where* they run.

---

## Basic Syntax

```mermaid
architecture-beta
    group vpc(cloud)[Private VPC]

    service lb(server)[Load Balancer]
    service api(server)[API Server] in vpc
    service db(database)[Database] in vpc

    lb:R --> L:api
    api:R --> L:db
```

---

## Building Blocks

### Groups

Group related services into logical or physical boundaries:

```
group {groupId}({icon})[{title}]
group {groupId}({icon})[{title}] in {parentGroupId}
```

```mermaid
architecture-beta
    group internet(cloud)[Internet]
    group private(cloud)[Private network]
    group db_cluster(cloud)[DB Cluster] in private
```

### Services (nodes)

Declare individual infrastructure components:

```
service {id}({icon})[{label}]
service {id}({icon})[{label}] in {groupId}
```

```mermaid
architecture-beta
    service web(server)[Web Server]
    service db(database)[Primary DB]
    service replica(database)[Read Replica] in db_cluster
```

### Edges (connections)

```
{serviceId}:{direction} {arrow} {direction}:{serviceId}
```

**Directions:** `T` (top), `B` (bottom), `L` (left), `R` (right)

**Arrow styles:**

| Pattern | Meaning |
|---|---|
| `A:R -- L:B` | Line, no arrow |
| `A:R --> L:B` | Arrow pointing to B |
| `A:R <-- L:B` | Arrow pointing to A |
| `A:R <--> L:B` | Bidirectional |

### Junctions

Four-way connection points for fan-out patterns:

```mermaid
architecture-beta
    service input(server)[Input]
    service out1(server)[Output 1]
    service out2(server)[Output 2]
    service out3(server)[Output 3]

    junction j

    input:R --> L:j
    j:T --> B:out1
    j:R --> L:out2
    j:B --> T:out3
```

---

## Icons

### Default built-in icons

| Icon name | Represents |
|---|---|
| `cloud` | Cloud provider or region |
| `database` | Any database |
| `disk` | Disk or file storage |
| `internet` | Internet or public network |
| `server` | Generic server |

### Technology brand icons (via iconify)

Install icon packs for real technology logos:

```bash
npm install @iconify-json/logos @mermaid-js/mermaid-cli
mmdc --iconPacks @iconify-json/logos -i diagram.mmd -o output.svg
```

Use them with the pack prefix:

```mermaid
architecture-beta
    service web(logos:nginx)[Nginx]
    service app(logos:nodejs)[Node.js App]
    service db(logos:postgresql)[PostgreSQL]
    service cache(logos:redis)[Redis]
    service queue(logos:rabbitmq)[RabbitMQ]
```

### Popular icon packs

| Pack | Install | Icons |
|---|---|---|
| `@iconify-json/logos` | `npm i @iconify-json/logos` | Docker, AWS, GCP, GitHub, Kubernetes, Nginx, PostgreSQL, Redis, etc. |
| `@iconify-json/mdi` | `npm i @iconify-json/mdi` | Material Design (generic cloud, server, lock, etc.) |
| `@iconify-json/simple-icons` | `npm i @iconify-json/simple-icons` | Tech brand logos (simpler style) |

Browse all icons at [iconify.design](https://iconify.design).

---

## Examples

### Web application deployment

```mermaid
architecture-beta
    group internet(internet)[Internet]
    group private_vpc(cloud)[Private VPC]
    group app_tier(server)[Application tier] in private_vpc
    group data_tier(database)[Data tier] in private_vpc

    service client(internet)[Client browser] in internet
    service cdn(cloud)[CDN] in internet

    service lb(server)[Load Balancer]
    service app1(server)[App Server 1] in app_tier
    service app2(server)[App Server 2] in app_tier

    service db_primary(database)[Primary DB] in data_tier
    service db_replica(database)[Read Replica] in data_tier
    service cache(disk)[Redis Cache] in data_tier

    client:R --> L:cdn
    cdn:R --> L:lb
    lb:R --> L:app1
    lb:R --> L:app2
    app1:R --> L:db_primary
    app2:R --> L:db_primary
    db_primary:R --> L:db_replica
    app1:B --> T:cache
    app2:B --> T:cache
```

### Microservices on Kubernetes

```mermaid
architecture-beta
    group cluster(cloud)[Kubernetes Cluster]
    group ingress_tier(server)[Ingress] in cluster
    group service_tier(server)[Services] in cluster
    group data_tier(database)[Stateful sets] in cluster

    service dns(internet)[DNS / External]
    service ingress(server)[Ingress Controller] in ingress_tier

    service auth(server)[Auth Service] in service_tier
    service orders(server)[Order Service] in service_tier
    service catalog(server)[Catalog Service] in service_tier

    service postgres(database)[PostgreSQL] in data_tier
    service redis(disk)[Redis] in data_tier
    service kafka(disk)[Kafka] in data_tier

    dns:R --> L:ingress
    ingress:R --> L:auth
    ingress:R --> L:orders
    ingress:R --> L:catalog
    auth:B --> T:redis
    orders:B --> T:postgres
    orders:B --> T:kafka
    catalog:B --> T:postgres
```

### CI/CD pipeline

```mermaid
architecture-beta
    group dev(server)[Developer]
    group ci(cloud)[CI — GitHub Actions]
    group registry(cloud)[Container Registry]
    group cd(cloud)[CD — ArgoCD]
    group prod(cloud)[Production — K8s]

    service repo(disk)[GitHub Repo] in dev
    service build(server)[Build + Test] in ci
    service scan(server)[Security Scan] in ci
    service image(disk)[Docker Image] in registry
    service argo(server)[ArgoCD] in cd
    service cluster(server)[K8s Cluster] in prod
    service monitor(server)[Monitoring] in prod

    repo:R --> L:build
    build:R --> L:scan
    scan:R --> L:image
    image:R --> L:argo
    argo:R --> L:cluster
    cluster:B --> T:monitor
```

### AWS three-tier architecture

```mermaid
architecture-beta
    group aws(cloud)[AWS Region]
    group public_subnet(internet)[Public Subnet] in aws
    group private_subnet(cloud)[Private Subnet] in aws
    group data_subnet(database)[Data Subnet] in aws

    service users(internet)[Users]
    service alb(server)[Application Load Balancer] in public_subnet
    service bastion(server)[Bastion Host] in public_subnet

    service ecs1(server)[ECS Task 1] in private_subnet
    service ecs2(server)[ECS Task 2] in private_subnet
    service lambda(server)[Lambda Function] in private_subnet

    service rds(database)[RDS PostgreSQL] in data_subnet
    service elasticache(disk)[ElastiCache Redis] in data_subnet
    service s3(disk)[S3 Bucket]

    users:R --> L:alb
    alb:R --> L:ecs1
    alb:R --> L:ecs2
    ecs1:B --> T:rds
    ecs2:B --> T:rds
    ecs1:B --> T:elasticache
    ecs2:B --> T:elasticache
    lambda:R --> L:s3
    ecs1:R --> L:lambda
```

---

## Group Edges

Connect groups rather than individual services using the `{group}` modifier. Useful when showing network-level connectivity:

```mermaid
architecture-beta
    group frontend(cloud)[Frontend]
    group backend(cloud)[Backend]

    service client(server)[Client] in frontend
    service api(server)[API] in backend

    client{group}:R --> L:api{group}
```

---

## Best Practices

1. **Use `architecture-beta` for infrastructure, C4 for software** — Don't conflate physical deployment with logical software structure
2. **Group by network boundary** — Groups should reflect real infrastructure boundaries (VPC, subnet, cluster, region)
3. **Keep service labels concise** — Two words maximum. Add technology context through icons
4. **Use icons consistently** — Same icon for the same technology everywhere in your documentation
5. **Show network direction** — Use `-->` for unidirectional traffic; `<-->` for bidirectional
6. **Label protocols on edges** — Add protocol labels to edges when it clarifies the diagram
7. **Combine with C4** — Link from your C4Container diagram to an architecture-beta diagram showing where those containers are deployed
8. **Install icon packs for production docs** — The default `server`/`database` icons are fine for drafts; use `logos:` packs for final documentation
9. **Max 12 services per diagram** — If your infrastructure is larger, split by environment (dev/staging/prod) or by domain area
10. **Document the diagram version** — Infrastructure diagrams go stale quickly; add a `%% Last updated:` comment at the top

---

## Reference

- [Official Mermaid architecture docs](https://mermaid.js.org/syntax/architecture.html)
- [Iconify icon browser](https://iconify.design)
- [logos icon pack on npm](https://www.npmjs.com/package/@iconify-json/logos)
