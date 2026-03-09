---
name: dotnet-menu-principal-integration
description: Integracion con el Menu Principal del Gestor de Seguridad de Agaval. Usar cuando se necesite implementar el consumo del menu principal en una aplicacion .NET.
---

# Integracion con Menu Principal - Gestor de Seguridad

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
