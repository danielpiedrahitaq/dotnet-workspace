# Blob operations: upload and download

Use async APIs and handle `RequestFailedException`.

```csharp
using Azure;
using Azure.Storage.Blobs;
using Azure.Storage.Blobs.Models;

public sealed class BlobFileService(BlobContainerClient containerClient)
{
    public async Task UploadAsync(string blobName, Stream content, string contentType, CancellationToken cancellationToken)
    {
        var blobClient = containerClient.GetBlobClient(blobName);
        var options = new BlobUploadOptions
        {
            HttpHeaders = new BlobHttpHeaders { ContentType = contentType }
        };

        try
        {
            await blobClient.UploadAsync(content, options, cancellationToken);
        }
        catch (RequestFailedException ex)
        {
            throw new InvalidOperationException($"Blob upload failed: {ex.Status} {ex.ErrorCode}", ex);
        }
    }

    public async Task DownloadToAsync(string blobName, string filePath, CancellationToken cancellationToken)
    {
        var blobClient = containerClient.GetBlobClient(blobName);

        try
        {
            await blobClient.DownloadToAsync(filePath, cancellationToken);
        }
        catch (RequestFailedException ex)
        {
            throw new InvalidOperationException($"Blob download failed: {ex.Status} {ex.ErrorCode}", ex);
        }
    }
}
```

Notes:

- `blobName` should include any virtual folder prefix.
- `BlobContainerClient` should be created from a singleton `BlobServiceClient`.
- Ensure container names are lowercase.
