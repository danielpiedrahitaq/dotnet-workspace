# ASP.NET Core DI registration (.NET)

## Add packages

- `Azure.Storage.Blobs`

## Configuration shape

Use `appsettings.json`:

```json
{
  "AzureStorage": {
    "AccountName": "<account-name>",
    "AccountKey": "<account-key>",
    "ContainerName": "<container-name>"
  },
  "ConnectionStrings": {
    "AzureStorage": "<storage-connection-string>"
  }
}
```

## Options and DI setup

Prefer an extension method to keep Program.cs clean. Use access key when requested, otherwise use connection string.

```csharp
using Azure.Storage;
using Azure.Storage.Blobs;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;

public sealed class AzureStorageOptions
{
    public const string SectionName = "AzureStorage";

    public string? AccountName     { get; set; }
    public string? AccountKey      { get; set; }
    public string? ContainerName   { get; set; }
    public string? ConnectionString { get; set; }
}

public static class AzureStorageServiceCollectionExtensions
{
    public static IServiceCollection AddAzureBlobStorage(
        this IServiceCollection services,
        IConfiguration configuration)
    {
        // Registro con validación — falla al arrancar si la config es inválida
        services.AddOptions<AzureStorageOptions>()
            .Bind(configuration.GetSection(AzureStorageOptions.SectionName))
            .Validate(
                s => !string.IsNullOrWhiteSpace(s.ConnectionString)
                     || (!string.IsNullOrWhiteSpace(s.AccountName) && !string.IsNullOrWhiteSpace(s.AccountKey)),
                "AzureStorage: se requiere ConnectionString o AccountName+AccountKey")
            .Validate(s => !string.IsNullOrWhiteSpace(s.ContainerName),
                "AzureStorage:ContainerName es requerido")
            .ValidateOnStart();

        // Consumo para registrar el cliente singleton
        var opts = configuration
            .GetSection(AzureStorageOptions.SectionName)
            .Get<AzureStorageOptions>() ?? new AzureStorageOptions();

        if (!string.IsNullOrWhiteSpace(opts.ConnectionString))
        {
            services.AddSingleton(_ => new BlobServiceClient(opts.ConnectionString));
            return services;
        }

        var credential = new StorageSharedKeyCredential(opts.AccountName!, opts.AccountKey!);
        var serviceUri = new Uri($"https://{opts.AccountName}.blob.core.windows.net");
        services.AddSingleton(_ => new BlobServiceClient(serviceUri, credential));

        return services;
    }
}
```

## Client usage in services

Inject `BlobServiceClient` e `IOptions<AzureStorageOptions>` para obtener el container name:

```csharp
public sealed class BlobFileService(
    BlobServiceClient blobServiceClient,
    IOptions<AzureStorageOptions> options)
{
    private readonly string _containerName = options.Value.ContainerName
        ?? throw new InvalidOperationException("AzureStorage:ContainerName es requerido");

    public BlobContainerClient GetContainerClient()
        => blobServiceClient.GetBlobContainerClient(_containerName);
}
```
