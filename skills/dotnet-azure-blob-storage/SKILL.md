---
name: dotnet-azure-blob-storage
description: Azure Blob Storage consumption for .NET with ASP.NET Core DI and connection string or access key authentication. Use when creating or updating Blob clients, registering Azure.Storage.Blobs in IServiceCollection, implementing upload/download, or generating SAS URLs.
---

# Azure Blob Storage for .NET (DI + access key)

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
