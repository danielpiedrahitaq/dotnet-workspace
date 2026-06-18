---
name: dotnet-azure-blob-storage
description: Azure Blob Storage for .NET with ASP.NET Core DI and connection string/access key auth. Use when uploading, downloading, or storing files in Azure, registering BlobServiceClient, generating SAS URLs, or connecting a .NET app to a storage account.
---

# Azure Blob Storage for .NET (DI + access key)

## When to use

Activate this skill when the user mentions:
- Uploading/downloading files to Azure, storing images or documents in the cloud
- BlobServiceClient, BlobContainerClient, blob containers, SAS tokens, storage accounts
- "necesito subir archivos a Azure", "guardar imágenes en blob", "generar URL temporal para descarga"
- "configurar almacenamiento en la nube", "cómo conecto mi app a un storage account"

## When NOT to use

- Managed Identity authentication → use `dotnet-azure-keyvault`
- Azure Table Storage, Azure Queue Storage, or Azure Files
- This skill is exclusively for Blob Storage with connection string or access key auth

## Quick workflow

1. Confirm the user wants ASP.NET Core DI and access key / connection string auth.
2. Add packages and configuration.
3. Register Blob clients in DI.
4. Implement upload/download operations.
5. Generate SAS URLs when requested.

## Packages and configuration

Use `Azure.Storage.Blobs` and (if you need shared key credentials) `Azure.Storage.Common` is included. Store connection strings or account keys in configuration, not in code.

Read the reference in [references/official-links.md](references/official-links.md) for official docs.

## DI registration

Use a single `BlobServiceClient` singleton in DI. Create `BlobContainerClient` or `BlobClient` from it per operation. For DI patterns and sample code, read [references/dotnet-di.md](references/dotnet-di.md).

## Upload and download

Use async methods (`UploadAsync`, `DownloadToAsync`) and handle `RequestFailedException`. For example code and guidance, read [references/blob-operations.md](references/blob-operations.md).

## SAS generation

Use account SAS with `StorageSharedKeyCredential` and `BlobSasBuilder`. Keep expiry short and permissions minimal. For code, read [references/sas.md](references/sas.md).

## Security notes

Never log keys, rotate keys regularly, and prefer Key Vault or user-secrets for local dev. For security guidance, read [references/security.md](references/security.md).

## Troubleshooting

If you hit 403:

- Verify the account key or connection string.
- Check container names are lowercase.
- Ensure SAS start time <= current UTC and expiry is in the future.
- Confirm the blob path matches exactly.

If you need help with a specific error, ask for the exception details and response status.
