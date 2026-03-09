# SAS generation (account key)

Use `StorageSharedKeyCredential` and `BlobSasBuilder` to build a minimal, short-lived SAS.

```csharp
using Azure.Storage;
using Azure.Storage.Blobs;
using Azure.Storage.Sas;

public static class BlobSasGenerator
{
    public static Uri CreateReadSasUri(BlobClient blobClient, string accountName, string accountKey, TimeSpan ttl)
    {
        var credential = new StorageSharedKeyCredential(accountName, accountKey);

        var sasBuilder = new BlobSasBuilder
        {
            BlobContainerName = blobClient.BlobContainerName,
            BlobName = blobClient.Name,
            Resource = "b",
            StartsOn = DateTimeOffset.UtcNow.AddMinutes(-5),
            ExpiresOn = DateTimeOffset.UtcNow.Add(ttl)
        };

        sasBuilder.SetPermissions(BlobSasPermissions.Read);

        var sas = sasBuilder.ToSasQueryParameters(credential).ToString();
        return new Uri($"{blobClient.Uri}?{sas}");
    }
}
```

Tips:

- Keep `ttl` short and permissions minimal.
- Do not log the SAS or account key.
- Clock skew can cause 403. Use a small negative `StartsOn` offset.
