# Implementacion Completa - Menu Principal

## MenuController.cs

`Api/Controllers/MenuController.cs`

```csharp
using {Namespace}.Application.Menu.Dto;
using {Namespace}.Application.Menu.Query;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Identity.Web.Resource;
using Wolverine;

namespace {Namespace}.Api.Controllers
{
    [ApiController]
    [Route("menu")]
    [Authorize]
    [RequiredScope(RequiredScopesConfigurationKey = "AzureAdB2C:Scopes")]
    public class MenuController(IMessageBus bus) : ControllerBase
    {
        [HttpPost]
        public async Task<List<MenuDto>> ObtenerMenu(MenuQuery query)
            => await bus.InvokeAsync<List<MenuDto>>(query);
    }
}
```

---

## MenuDto.cs

`Application/Menu/Dto/MenuDto.cs`

```csharp
namespace {Namespace}.Application.Menu.Dto
{
    public class MenuDto
    {
        public string Nombre { get; set; } = default!;
        public string Enlace { get; set; } = default!;
        public string Icono { get; set; } = default!;
        public string? Descripcion { get; set; }
    }
}
```

---

## IMenuRepository.cs

`Application/Menu/Ports/IMenuRepository.cs`

```csharp
using {Namespace}.Application.Menu.Dto;

namespace {Namespace}.Application.Menu.Ports
{
    public interface IMenuRepository
    {
        Task<List<MenuDto>> ObtenerMenuAsync(IEnumerable<string> permisos);
    }
}
```

---

## MenuQuery.cs

`Application/Menu/Query/MenuQuery.cs`

```csharp
namespace {Namespace}.Application.Menu.Query
{
    public record MenuQuery(IEnumerable<string> Permisos);
}
```

---

## MenuQueryHandler.cs

`Application/Menu/Query/MenuQueryHandler.cs`

```csharp
using {Namespace}.Application.Menu.Dto;
using {Namespace}.Application.Menu.Ports;

namespace {Namespace}.Application.Menu.Query
{
    public class MenuQueryHandler(IMenuRepository menuRepository)
    {
        public async Task<List<MenuDto>> Handle(MenuQuery request, CancellationToken cancellationToken)
            => await menuRepository.ObtenerMenuAsync(request.Permisos);
    }
}
```

---

## ApiGestorSeguridadOptions.cs

`Infrastructure/Options/ApiGestorSeguridadOptions.cs`

```csharp
namespace {Namespace}.Infrastructure.Options
{
    public class ApiGestorSeguridadOptions
    {
        public const string SectionName = "ApiGestorSeguridad";

        public string? ApiUrl      { get; set; }
        public string? MenuEndPoint { get; set; }
        public string? HeaderName  { get; set; }
        public string? HeaderValue { get; set; }
        public string? AppName     { get; set; }
    }
}
```

---

## MenuRepository.cs

`Infrastructure/Menu/Adapters/MenuRepository.cs`

```csharp
using {Namespace}.Application.Menu.Dto;
using {Namespace}.Application.Menu.Ports;
using {Namespace}.Infrastructure.Options;
using {Namespace}.Infrastructure.Ports;
using Microsoft.Extensions.Options;
using System.Globalization;
using System.Text;
using System.Text.Json;

namespace {Namespace}.Infrastructure.Menu.Adapters
{
    public class MenuRepository(
        IHttpClientAdapter httpClient,
        IOptions<ApiGestorSeguridadOptions> options) : IMenuRepository
    {
        private readonly ApiGestorSeguridadOptions _opts = options.Value;

        public async Task<List<MenuDto>> ObtenerMenuAsync(IEnumerable<string> permisos)
        {
            var listaPermisos = new
            {
                Permisos = permisos.Where(permiso => permiso.Contains(_opts.AppName!))
            };

            var response = await ObtenerDatosDeSeguridadAsync<MenuDto>(_opts.MenuEndPoint!, listaPermisos);
            return response;
        }

        private async Task<List<T>> ObtenerDatosDeSeguridadAsync<T>(string endPoint, object items)
        {
            var urlConsulta = CrearUrlConsulta(endPoint);
            var mensajeSerializado = SerializarContent(items);
            return await RealizarPeticionPostAsync<List<T>>(urlConsulta, mensajeSerializado);
        }

        private Uri CrearUrlConsulta(string endPoint)
            => new Uri(string.Format(CultureInfo.InvariantCulture, $"{_opts.ApiUrl}{endPoint}"));

        private static StringContent SerializarContent<T>(T objeto)
            => new StringContent(JsonSerializer.Serialize(objeto), Encoding.UTF8, "application/json");

        private async Task<T> RealizarPeticionPostAsync<T>(Uri urlConsulta, StringContent mensajeSerializado)
        {
            var response = await httpClient.PostAsync(
                urlConsulta, mensajeSerializado, _opts.HeaderName, _opts.HeaderValue);

            return JsonSerializer.Deserialize<T>(response, new JsonSerializerOptions
            {
                PropertyNameCaseInsensitive = true
            })!;
        }
    }
}
```

---

## IHttpClientAdapter.cs

`Infrastructure/Ports/IHttpClientAdapter.cs`

```csharp
namespace {Namespace}.Infrastructure.Ports
{
    public interface IHttpClientAdapter
    {
        Task<string> GetAsync(Uri url);
        Task<string> GetAsync(Uri url, string? headerName, string? headerValue);
        Task<string> PostAsync(Uri url, StringContent content, string? headerName, string? headerValue);
    }
}
```

---

## HttpClientAdapter.cs

`Infrastructure/Adapters/HttpClientAdapter.cs`

```csharp
using {Namespace}.Infrastructure.Ports;

namespace {Namespace}.Infrastructure.Adapters
{
    public class HttpClientAdapter(IHttpClientFactory httpClientFactory) : IHttpClientAdapter
    {
        public async Task<string> PostAsync(Uri url, StringContent content, string? headerName, string? headerValue)
        {
            using var client = httpClientFactory.CreateClient();
            if (!string.IsNullOrEmpty(headerName) && !string.IsNullOrEmpty(headerValue))
                client.DefaultRequestHeaders.Add(headerName, headerValue);
            var request = await client.PostAsync(url, content);
            request.EnsureSuccessStatusCode();
            return await request.Content.ReadAsStringAsync();
        }

        public async Task<string> GetAsync(Uri url, string? headerName, string? headerValue)
        {
            using var client = httpClientFactory.CreateClient();
            if (!string.IsNullOrEmpty(headerName) && !string.IsNullOrEmpty(headerValue))
                client.DefaultRequestHeaders.Add(headerName, headerValue);
            var request = await client.GetAsync(url);
            request.EnsureSuccessStatusCode();
            return await request.Content.ReadAsStringAsync();
        }

        public async Task<string> GetAsync(Uri url)
        {
            using var client = httpClientFactory.CreateClient();
            var request = await client.GetAsync(url);
            request.EnsureSuccessStatusCode();
            return await request.Content.ReadAsStringAsync();
        }
    }
}
```

---

## ExtensionMenuPrincipal.cs

`Infrastructure/Extensions/ExtensionMenuPrincipal.cs`

```csharp
using {Namespace}.Application.Menu.Ports;
using {Namespace}.Infrastructure.Adapters;
using {Namespace}.Infrastructure.Menu.Adapters;
using {Namespace}.Infrastructure.Options;
using {Namespace}.Infrastructure.Ports;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;

namespace {Namespace}.Infrastructure.Extensions
{
    public static class ExtensionMenuPrincipal
    {
        public static IServiceCollection InyectarMenuPrincipal(
            this IServiceCollection services,
            IConfiguration configuration)
        {
            services.AddOptions<ApiGestorSeguridadOptions>()
                .Bind(configuration.GetSection(ApiGestorSeguridadOptions.SectionName))
                .Validate(s => !string.IsNullOrWhiteSpace(s.ApiUrl),       "ApiGestorSeguridad:ApiUrl es requerido")
                .Validate(s => !string.IsNullOrWhiteSpace(s.MenuEndPoint), "ApiGestorSeguridad:MenuEndPoint es requerido")
                .Validate(s => !string.IsNullOrWhiteSpace(s.HeaderName),   "ApiGestorSeguridad:HeaderName es requerido")
                .Validate(s => !string.IsNullOrWhiteSpace(s.AppName),      "ApiGestorSeguridad:AppName es requerido")
                .ValidateOnStart();

            services.AddTransient<IMenuRepository, MenuRepository>();
            services.AddTransient<IHttpClientAdapter, HttpClientAdapter>();
            return services;
        }
    }
}
```

**Program.cs:**

```csharp
builder.Services.InyectarMenuPrincipal(builder.Configuration);
builder.Services.AddHttpClient();

builder.Host.UseWolverine(opts =>
{
    opts.Discovery.IncludeAssembly(Assembly.Load("{Namespace}.Application"));
});
```

## appsettings.json

```json
{
  "ApiGestorSeguridad": {
    "ApiUrl": "https://apis.agaval.com/gestor-seguridad-dev/api/",
    "MenuEndPoint": "Autorizacion/Permisos/Menu",
    "HeaderName": "Ocp-Apim-Subscription-Key",
    "AppName": "NombreAplicacion"
  },
  "AzureAdB2C": {
    "Scopes": "user.read",
    "Authority": "https://agavalb2c.b2clogin.com/agavalb2c.onmicrosoft.com/B2C_1A_AGAVALAPPLICATIONS_SIGNUP_SIGNIN"
  }
}
```
