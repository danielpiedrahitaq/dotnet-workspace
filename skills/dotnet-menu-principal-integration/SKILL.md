---
name: dotnet-menu-principal-integration
description: Integración con el Menú Principal del Gestor de Seguridad de Agaval en aplicaciones .NET. Use when implementing POST /menu endpoint, MenuRepository, filtering permissions by app, or connecting to the Gestor de Seguridad API.
---

# Integración con Menu Principal - Gestor de Seguridad

## When to use

Activate this skill when the user mentions:
- Menú principal, gestor de seguridad, permisos de Agaval
- MenuDto, MenuQuery, MenuRepository, ExtensionMenuPrincipal
- "integrar el menú", "consumir menú principal", "conectar con el gestor de seguridad"
- "endpoint de menú", "permisos del menú", "configurar APP_NAME para el menú"
- "el menú viene vacío" (síntoma común de misconfiguration)

## When NOT to use

- Autenticación/autorización general (no es auth middleware)
- Gestión de roles o claims
- Integración con otros servicios de Agaval que no sean el Menú Principal

## Flujo

```
POST /menu { "permisos": ["AppName.Permiso1", ...] }
    -> MenuController -> MenuQuery -> MenuQueryHandler
    -> MenuRepository -> API Gestor de Seguridad
    -> List<MenuDto>
```

## Archivos Requeridos

```
Application/Menu/
    Dto/MenuDto.cs
    Ports/IMenuRepository.cs
    Query/MenuQuery.cs
    Query/MenuQueryHandler.cs

Infrastructure/Menu/Adapters/MenuRepository.cs
Infrastructure/Adapters/HttpClientAdapter.cs
Infrastructure/Ports/IHttpClientAdapter.cs
Infrastructure/Extensions/ExtensionMenuPrincipal.cs

Api/Controllers/MenuController.cs
```

## Implementacion Rapida

Ver [implementacion-completa.md](references/implementacion-completa.md) para el codigo de cada archivo.

**Puntos clave del MenuRepository:**
- Cambiar `APP_NAME` por el nombre de tu aplicacion
- Los permisos se filtran por nombre de aplicacion antes de enviar al Gestor
- Prioridad configuracion: Variable de entorno > appsettings

## Configuracion

Ver [configuracion.md](references/configuracion.md) para appsettings y variables de entorno.

## Registro DI

```csharp
// Infrastructure/Extensions/ExtensionMenuPrincipal.cs
services.AddTransient(typeof(IMenuRepository), typeof(MenuRepository));
services.AddTransient(typeof(IHttpClientAdapter), typeof(HttpClientAdapter));
```

## Referencias

- [Arquitectura](references/arquitectura.md)
- [Implementacion Completa](references/implementacion-completa.md)
- [Configuracion](references/configuracion.md)

## Gotchas

- `APP_NAME` en el MenuRepository debe coincidir EXACTAMENTE con el nombre registrado en el Gestor de Seguridad. Un typo causa 200 OK con lista vacía (no error).
- Los permisos se filtran por prefijo `AppName.` antes de enviar al Gestor. Si el nombre del permiso no sigue ese patrón, el menú viene vacío.
- La URL del Gestor de Seguridad se resuelve con prioridad: variable de entorno > appsettings. En contenedores Docker, siempre usá la variable de entorno para evitar que appsettings apunte al ambiente incorrecto.
- `HttpClientAdapter` debe usar `IHttpClientFactory`, no instanciar `new HttpClient()`. Instanciar directamente causa socket exhaustion bajo carga.
- El endpoint `POST /menu` requiere autenticación. En integration tests, asegurate de que el `CustomAuthHandlerTest` esté configurado o el test recibe 401.
