---
inclusion: always
---

# .NET Security Rules (Non-Negotiable)

These rules apply to ALL code, in ALL contexts, with ZERO exceptions.

## Never Log Sensitive Data

- Never log PII (names, emails, phone numbers, addresses, IDs de documento)
- Never log credentials (passwords, API keys, tokens, connection strings)
- Never log financial data (card numbers, account numbers, CVVs)

```csharp
// ✅ Safe
_logger.LogInformation("Login attempt for user {UserId}", userId);
_logger.LogInformation("Payment processed for order {OrderId}", orderId);

// ❌ NEVER
_logger.LogInformation("Password: {Password}", password);
_logger.LogInformation("Token: {Token}", jwt);
_logger.LogInformation("Card: {CardNumber}", cardNumber);
```

## Never Concatenate SQL

EF Core parameterizes automatically. If using raw SQL, always parameterize.

```csharp
// ✅ Safe (EF Core LINQ)
var user = await _context.Users.FirstOrDefaultAsync(u => u.Email == email);

// ✅ Safe (interpolated SQL — EF Core parameterizes the interpolation)
var users = await _context.Database
    .SqlQuery<UserDto>($"SELECT * FROM Users WHERE Email = {email}")
    .ToListAsync();

// ❌ NEVER — string concatenation bypasses parameterization
var sql = "SELECT * FROM Users WHERE Email = '" + email + "'";
```

**Gotcha**: EF Core's `FormattableString` overload (`SqlQuery`, `ExecuteSql`) parameterizes interpolated values. But if you pass a pre-built `string` variable, it does NOT parameterize. Always pass the interpolation directly.

## Never Expose Internal Details in Error Responses

- Never return stack traces to clients
- Never return connection strings, server names, or internal paths
- Use generic error messages externally, log details internally

## Never Store Secrets in Code

- No hardcoded connection strings, API keys, or passwords in source files
- Use environment variables, Azure Key Vault, or user-secrets for local dev
- Check: if `git log` would reveal a secret, it's wrong

## Always Validate Input

- Validate all user input at the API boundary (FluentValidation)
- Enforce business rules in the domain layer
- Never trust client-side validation alone

## Always Use HTTPS

- All external communication over TLS
- Redirect HTTP to HTTPS in production
- Validate certificates (except controlled dev environments)
