---
name: dotnet-azure-keyvault
description: "Azure Key Vault integration with Managed Identity for .NET applications. Use when: (1) Implementing Azure Key Vault as configuration source, (2) Setting up Managed Identity authentication with DefaultAzureCredential, (3) Creating AddAzureKeyVault extension method in Infrastructure, (4) Configuring Key Vault secrets and naming conventions, (5) Questions about local development authentication, (6) Implementing custom KeyVaultSecretManager, or (7) Troubleshooting Key Vault access and permissions."
---

# Azure Key Vault Integration

## Overview

Azure Key Vault provides secure storage and management of secrets, keys, and certificates. Integration with .NET applications should use Managed Identity for authentication and follow the extension method pattern for clean configuration.

## Extension Method Pattern

Create an options class and an extension method in `Infrastructure/Extensions/ExtensionKeyVault.cs`:

```csharp
using Azure.Extensions.AspNetCore.Configuration.Secrets;
using Azure.Identity;
using Azure.Security.KeyVault.Secrets;
using Microsoft.Extensions.Configuration;

namespace Infrastructure.Extensions
{
    public sealed class AzureKeyVaultOptions
    {
        public const string SectionName = "AzureKeyVault";

        public string? KeyVaultName          { get; set; }
        public string? Uri                   { get; set; }
        public string? AksAgentPoolClientId  { get; set; }
    }

    public static class ExtensionKeyVault
    {
        public static IConfigurationBuilder AddAzureKeyVault(
            this IConfigurationBuilder builder,
            IConfiguration configuration)
        {
            var opts = configuration
                .GetSection(AzureKeyVaultOptions.SectionName)
                .Get<AzureKeyVaultOptions>() ?? new AzureKeyVaultOptions();

            var vaultUri = string.Format(opts.Uri!, opts.KeyVaultName);

            if (string.IsNullOrEmpty(vaultUri))
                throw new InvalidOperationException("Azure Key Vault URI is not configured");

            var tokenOptions = new DefaultAzureCredentialOptions
            {
                ManagedIdentityClientId = opts.AksAgentPoolClientId
            };

            var client = new SecretClient(
                new Uri(vaultUri),
                new DefaultAzureCredential(tokenOptions));

            builder.AddAzureKeyVault(client, new KeyVaultSecretManager());

            return builder;
        }
    }
}
```

## Program.cs Configuration

Configure Azure Key Vault in `Program.cs` before building the configuration:

```csharp
var builder = WebApplication.CreateBuilder(args);

// Add Azure Key Vault to configuration
builder.Configuration.AddAzureKeyVault(builder.Configuration);

// Continue with service configuration...
```

## Required NuGet Packages

- **Azure.Extensions.AspNetCore.Configuration.Secrets**
- **Azure.Identity**
- **Azure.Security.KeyVault.Secrets**

## Configuration Settings (appsettings.json)

```json
{
  "AzureKeyVault": {
    "KeyVaultName": "your-keyvault-name",
    "Uri": "https://{0}.vault.azure.net/",
    "AksAgentPoolClientId": "your-managed-identity-client-id"
  }
}
```

## Authentication Methods

### Managed Identity (Recommended for Production)

Use Managed Identity when deployed to Azure services (AKS, App Service, Functions):

```csharp
DefaultAzureCredentialOptions tokenOptions = new()
{
    ManagedIdentityClientId = clientId
};

var credential = new DefaultAzureCredential(tokenOptions);
```

### Local Development

For local development, `DefaultAzureCredential` will automatically use:
1. Environment variables
2. Visual Studio authentication
3. Azure CLI authentication
4. Azure PowerShell authentication

Ensure you're logged in via Azure CLI or Visual Studio.

## Secret Naming Convention

Azure Key Vault secret names:
- Use hyphens instead of colons: `ConnectionStrings--DefaultConnection`
- .NET automatically converts hyphens to colons when reading configuration


## Best Practices

- Use Managed Identity for authentication in production environments.
- Never hardcode secrets or credentials in application code.
- Use environment-specific Key Vaults (dev, staging, production).
- Grant least-privilege access to Key Vault (only "Get" and "List" permissions for secrets).
- Monitor Key Vault access logs for security auditing.
- Cache secrets appropriately to minimize Key Vault calls.
- Use Key Vault references in Azure App Service configuration when possible.

## Gotchas

- El nombre del secreto en Key Vault usa `--` como separador de secciones, no `:`. Ejemplo: `ConnectionStrings--DefaultConnection`. .NET lo convierte automáticamente a `ConnectionStrings:DefaultConnection`.
- `DefaultAzureCredential` prueba múltiples fuentes de auth en orden. En local, si tenés Azure CLI y Visual Studio logueados con cuentas diferentes, puede tomar la incorrecta. Usá `ExcludeVisualStudioCredential = true` si causa conflictos.
- Key Vault tiene rate limits (~2000 ops/10s por vault). Si tu app hace muchas lecturas de config al inicio (ej: muchos microservicios arrancando a la vez), puede recibir 429. Los secretos se cachean al cargar — no hay re-lectura constante salvo que fuerces reload.
- `ValidateOnStart()` en las options es crítico. Sin eso, te enterás de que falta un secreto en Key Vault solo cuando el código lo usa por primera vez — potencialmente en producción bajo carga.
- Si usás `SKIP_KEYVAULT=true` para local dev, asegurate de tener los valores equivalentes en `appsettings.Development.json` o user-secrets. Si no, la app arranca pero falla al primer uso del secreto.
