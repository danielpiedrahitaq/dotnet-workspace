# Entity Relationship Diagrams (ERD)

ERDs model database schemas, showing tables (entities), their columns (attributes), and relationships between tables. Essential for database design and documentation.

---

## Size Budget

| Limit | Value |
|---|---|
| Max entities per diagram | 10 |
| Max relationships | 15 |

If your schema has more than 10 tables, split by domain area:
- `erd-users-auth.md` — users, roles, sessions, permissions
- `erd-orders.md` — orders, line items, payments, shipments
- `erd-catalog.md` — products, categories, inventory, reviews

---

## Basic Syntax

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
```

---

## Entity Attributes

```mermaid
erDiagram
    CUSTOMER {
        uuid id PK
        varchar email UK
        varchar name
        varchar phone
        datetime created_at
    }
```

**Attribute format:** `type name constraint`

**Common constraints:**
- `PK` — Primary Key
- `FK` — Foreign Key
- `UK` — Unique Key
- `NN` — Not Null (use in quoted comment)

---

## Relationship Symbols

**Cardinality:**

| Symbol | Meaning |
|---|---|
| `\|\|` | Exactly one |
| `\|o` | Zero or one (optional) |
| `}{` | One or many |
| `}o` | Zero or many |

**Line style:**
- `--` — Non-identifying relationship (FK in child)
- `..` — Identifying relationship (FK is part of PK in child)

### Common Relationships

```mermaid
erDiagram
    %% One-to-one
    USER ||--|| PROFILE : has

    %% One-to-many
    CUSTOMER ||--o{ ORDER : places

    %% Many-to-many (always use an explicit junction table)
    STUDENT ||--o{ ENROLLMENT : has
    COURSE ||--o{ ENROLLMENT : includes
```

---

## Data Types

Use standard database types for clarity:

| Category | Types |
|---|---|
| Integer | `int`, `bigint`, `smallint` |
| String | `varchar`, `text`, `char` |
| Decimal | `decimal`, `float`, `double` |
| Boolean | `boolean`, `bool` |
| Date/Time | `date`, `datetime`, `timestamp` |
| Other | `json`, `jsonb`, `uuid`, `blob` |

---

## Common Schema Patterns

### Self-Referencing (Hierarchical / Tree)

```mermaid
erDiagram
    CATEGORY ||--o{ CATEGORY : "parent of"

    CATEGORY {
        uuid id PK
        varchar name "NOT NULL"
        uuid parent_id FK "NULLABLE"
    }
```

### Junction Table (Many-to-Many)

```mermaid
erDiagram
    STUDENT ||--o{ ENROLLMENT : has
    COURSE ||--o{ ENROLLMENT : includes

    STUDENT {
        uuid id PK
        varchar name "NOT NULL"
    }

    ENROLLMENT {
        uuid student_id FK PK
        uuid course_id FK PK
        date enrolled_date
        varchar grade
    }

    COURSE {
        uuid id PK
        varchar title "NOT NULL"
        int credits
    }
```

### Soft Deletes

```mermaid
erDiagram
    USER {
        uuid id PK
        varchar email UK
        varchar name
        timestamp deleted_at "NULLABLE — null means active"
    }
```

### Audit Trail / Versioning

```mermaid
erDiagram
    DOCUMENT ||--o{ DOCUMENT_VERSION : has

    DOCUMENT {
        uuid id PK
        varchar title "NOT NULL"
        int current_version "DEFAULT 1"
    }

    DOCUMENT_VERSION {
        uuid id PK
        uuid document_id FK "NOT NULL"
        int version_number "NOT NULL"
        text content "NOT NULL"
        uuid modified_by FK
        timestamp created_at "DEFAULT NOW()"
    }
```

### Polymorphic Relationship

```mermaid
erDiagram
    COMMENT {
        uuid id PK
        uuid user_id FK
        varchar commentable_type "NOT NULL — 'Post' or 'Video'"
        uuid commentable_id "NOT NULL"
        text content "NOT NULL"
    }

    POST {
        uuid id PK
        varchar title
    }

    VIDEO {
        uuid id PK
        varchar title
    }
```

---

## Comprehensive Example — E-Commerce (split into two diagrams)

### Part 1: Users and Orders

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
    CUSTOMER ||--o{ ADDRESS : has
    ORDER ||--|{ LINE_ITEM : contains
    ORDER ||--|| PAYMENT : "paid by"
    ORDER ||--o| SHIPMENT : "shipped via"

    CUSTOMER {
        uuid id PK
        varchar email UK "NOT NULL"
        varchar name "NOT NULL"
        varchar phone
        timestamp created_at "DEFAULT NOW()"
    }

    ADDRESS {
        uuid id PK
        uuid customer_id FK "NOT NULL"
        varchar street "NOT NULL"
        varchar city "NOT NULL"
        varchar postal_code
        varchar country "NOT NULL"
        boolean is_default
    }

    ORDER {
        uuid id PK
        uuid customer_id FK "NOT NULL"
        decimal total "NOT NULL"
        varchar status "NOT NULL"
        timestamp order_date "DEFAULT NOW()"
        timestamp shipped_date
    }

    LINE_ITEM {
        uuid id PK
        uuid order_id FK "NOT NULL"
        uuid product_id FK "NOT NULL"
        int quantity "NOT NULL"
        decimal price_per_unit "NOT NULL"
    }

    PAYMENT {
        uuid id PK
        uuid order_id FK "NOT NULL"
        varchar method "NOT NULL"
        decimal amount "NOT NULL"
        varchar status "NOT NULL"
        varchar transaction_id UK
        timestamp processed_at
    }

    SHIPMENT {
        uuid id PK
        uuid order_id FK "NOT NULL"
        varchar carrier
        varchar tracking_number
        timestamp shipped_date
        timestamp delivered_date
    }
```

### Part 2: Catalog and Inventory

```mermaid
erDiagram
    PRODUCT }o--|| CATEGORY : "belongs to"
    PRODUCT ||--o{ INVENTORY : tracks
    PRODUCT ||--o{ REVIEW : receives
    CUSTOMER ||--o{ REVIEW : writes

    PRODUCT {
        uuid id PK
        varchar sku UK "NOT NULL"
        varchar name "NOT NULL"
        text description
        decimal price "NOT NULL"
        uuid category_id FK
        boolean is_active "DEFAULT TRUE"
        timestamp created_at "DEFAULT NOW()"
    }

    CATEGORY {
        uuid id PK
        varchar name UK "NOT NULL"
        text description
        uuid parent_id FK "NULLABLE"
    }

    INVENTORY {
        uuid id PK
        uuid product_id FK "NOT NULL"
        int quantity "DEFAULT 0"
        varchar warehouse_location
        timestamp last_updated
    }

    REVIEW {
        uuid id PK
        uuid customer_id FK "NOT NULL"
        uuid product_id FK "NOT NULL"
        int rating "CHECK 1–5"
        text comment
        timestamp created_at "DEFAULT NOW()"
    }
```

> ✅ Two focused diagrams instead of one giant schema. Each is within the 10-entity budget.
> Link `LINE_ITEM.product_id → PRODUCT.id` is documented in prose between the diagrams.

---

## Blog Platform Schema

```mermaid
erDiagram
    USER ||--o{ POST : creates
    USER ||--o{ COMMENT : writes
    POST ||--o{ COMMENT : receives
    POST ||--o{ POST_TAG : has
    TAG ||--o{ POST_TAG : applied_to
    POST }o--|| CATEGORY : "belongs to"

    USER {
        bigint id PK
        varchar email UK "NOT NULL"
        varchar username UK "NOT NULL"
        varchar password_hash "NOT NULL"
        varchar display_name
        timestamp created_at "DEFAULT NOW()"
    }

    POST {
        bigint id PK
        bigint user_id FK "NOT NULL"
        bigint category_id FK
        varchar title "NOT NULL"
        varchar slug UK "NOT NULL"
        text content "NOT NULL"
        varchar status "DEFAULT 'draft'"
        timestamp published_at
        timestamp created_at "DEFAULT NOW()"
    }

    COMMENT {
        bigint id PK
        bigint user_id FK "NOT NULL"
        bigint post_id FK "NOT NULL"
        bigint parent_comment_id FK "NULLABLE"
        text content "NOT NULL"
        timestamp created_at "DEFAULT NOW()"
    }

    CATEGORY {
        bigint id PK
        varchar name UK "NOT NULL"
        varchar slug UK "NOT NULL"
        bigint parent_id FK "NULLABLE"
    }

    TAG {
        bigint id PK
        varchar name UK "NOT NULL"
        varchar slug UK "NOT NULL"
    }

    POST_TAG {
        bigint post_id FK PK
        bigint tag_id FK PK
    }
```

---

## Anti-patterns to Avoid

### ❌ Entire schema in one diagram

```mermaid
%% BAD — 15 tables + all FKs = spaghetti impossible to follow
erDiagram
    CUSTOMER ||--o{ ORDER : places
    ORDER ||--|{ LINE_ITEM : contains
    PRODUCT ||--o{ LINE_ITEM : includes
    PRODUCT }o--|| CATEGORY : belongs
    CUSTOMER ||--o{ REVIEW : writes
    PRODUCT ||--o{ REVIEW : receives
    CUSTOMER ||--o{ ADDRESS : has
    ORDER ||--|| PAYMENT : paid
    ORDER ||--o| SHIPMENT : shipped
    USER ||--o{ POST : creates
    POST ||--o{ COMMENT : has
    POST ||--o{ POST_TAG : tagged
    %% ... 5 more tables
```

✅ **Fix:** Split by domain. Each ERD diagram covers one bounded context.

---

### ❌ Missing constraints

```mermaid
%% BAD — no PK, no FK, no NOT NULL — reader can't understand the schema
erDiagram
    CUSTOMER {
        id int
        email varchar
        name varchar
    }
    ORDER {
        id int
        customer int
        total decimal
    }
    CUSTOMER ||--o{ ORDER : places
```

✅ **Fix:** Always mark `PK`, `FK`, `UK`, and add `"NOT NULL"` as a comment on required fields:

```mermaid
erDiagram
    CUSTOMER {
        uuid id PK
        varchar email UK "NOT NULL"
        varchar name "NOT NULL"
    }
    ORDER {
        uuid id PK
        uuid customer_id FK "NOT NULL"
        decimal total "NOT NULL"
    }
    CUSTOMER ||--o{ ORDER : places
```

---

## Best Practices

1. **Split by domain** — Maximum 10 entities per diagram; split larger schemas by bounded context
2. **Name entities in UPPERCASE** — Convention for ERD clarity
3. **Use singular names** — `USER` not `USERS`, `ORDER` not `ORDERS`
4. **Mark all constraints** — `PK`, `FK`, `UK`, and `"NOT NULL"` comments on every attribute that needs them
5. **Show cardinality accurately** — `||--o{` (one-to-many) vs `}o--o{` (many-to-many) carry different meaning
6. **Use explicit junction tables** — Never rely on implicit many-to-many; model the `ENROLLMENT` or `POST_TAG` table
7. **Include `created_at` and `updated_at`** — Standard audit fields belong on most entities
8. **Document computed columns** — Mark derived/calculated values with a comment
9. **Add `deleted_at` for soft deletes** — A nullable timestamp is cleaner than a boolean
10. **Cross-reference between diagrams in prose** — When splitting, explain in text which FKs span diagram boundaries
