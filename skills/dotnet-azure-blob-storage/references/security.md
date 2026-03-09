# Security guidance

- Store connection strings and keys in secure configuration (Key Vault, user-secrets, or environment variables).
- Never commit secrets to source control.
- Rotate account keys regularly and update dependent apps.
- Prefer least-privilege SAS tokens with short expirations.
- Avoid logging sensitive data (keys, SAS tokens, connection strings).
