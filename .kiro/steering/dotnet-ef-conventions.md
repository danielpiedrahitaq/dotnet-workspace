---
inclusion: fileMatch
fileMatchPattern: ["**/Migrations/**", "**/EntityConfigurations/**", "**/*Context*.cs", "**/Persistence/**"]
---

# Entity Framework Core Conventions

Applies automatically when working with EF Core files.

## Read Queries: Always AsNoTracking

Every read-only query must use `AsNoTracking()`. Tracking overhead is wasted if you're not updating.

```csharp
// ✅ Read-only
var orders = await _context.Orders
    .AsNoTracking()
    .Where(o => o.CustomerId == customerId)
    .Select(o => new OrderDto(o.Id, o.Total, o.Status))
    .ToListAsync(ct);

// ❌ Tracking enabled for a read
var orders = await _context.Orders
    .Where(o => o.CustomerId == customerId)
    .ToListAsync();
```

**Gotcha**: If a no-tracking query loads the same entity from multiple paths (e.g., an Order referenced by 100 Posts), each gets a separate instance. Use `AsNoTrackingWithIdentityResolution()` when you need de-duplication without full change tracking.

## Always Use Projections for DTOs

Never return full entities to the API layer. Use `Select()` to fetch only needed columns.

```csharp
// ✅ Projection — SQL only fetches 3 columns
.Select(u => new UserDto(u.Id, u.Name, u.Email))

// ❌ Full entity fetch — all columns loaded into memory
.ToListAsync() // then map manually
```

## Pagination is Mandatory for Unbounded Queries

Any query that could return an unbounded result set must have `Take()`:

```csharp
.Skip((page - 1) * pageSize)
.Take(pageSize)
.ToListAsync(ct);
```

## Avoid N+1: Use Include or Projection

```csharp
// ✅ Eager loading when you need navigation properties
var order = await _context.Orders
    .Include(o => o.Lines)
    .FirstOrDefaultAsync(o => o.Id == orderId, ct);

// ✅ Even better: project directly
var order = await _context.Orders
    .Where(o => o.Id == orderId)
    .Select(o => new OrderDetailDto(
        o.Id,
        o.Lines.Select(l => new LineDto(l.ProductName, l.Quantity))
    ))
    .FirstOrDefaultAsync(ct);
```

## Migrations

- One migration per logical change (don't bundle unrelated changes)
- Review generated SQL before applying to shared environments
- Name migrations descriptively: `AddOrderStatusColumn`, not `Migration3`
- Never edit a migration that's already been applied to a shared database

## Entity Configuration

- Use `IEntityTypeConfiguration<T>` in separate files, not inline in `OnModelCreating`
- One configuration file per entity
- Place in `Infrastructure/Persistence/EntityConfigurations/`

```csharp
public class OrderConfiguration : IEntityTypeConfiguration<Order>
{
    public void Configure(EntityTypeBuilder<Order> builder)
    {
        builder.HasKey(o => o.Id);
        builder.Property(o => o.Total).HasPrecision(18, 2);
        builder.HasMany(o => o.Lines).WithOne().HasForeignKey(l => l.OrderId);
    }
}
```

## CancellationToken

Always pass `CancellationToken` to EF async methods:

```csharp
await _context.SaveChangesAsync(cancellationToken);
await _context.Users.FirstOrDefaultAsync(u => u.Id == id, cancellationToken);
```

## Gotchas

- Never use lazy loading — it silently triggers N+1 queries. Microsoft explicitly warns against it.
- `ToListAsync()` buffers ALL results into memory. For large datasets, consider `AsAsyncEnumerable()` for streaming.
- Split queries (`AsSplitQuery()`) avoid cartesian explosion with multiple `Include()` but add roundtrips — benchmark before using.
- Raw SQL (`FromSqlRaw`, `SqlQuery`) should be a last resort. If EF can generate it, let it.
- Never mix sync and async EF calls in the same application — causes thread pool starvation.
