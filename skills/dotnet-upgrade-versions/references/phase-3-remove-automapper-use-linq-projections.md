# Fase 3 - Eliminar AutoMapper y usar proyecciones LINQ

Aplica esta fase cuando la solucion ya este estable tras la migracion de runtime y mensajeria, o
cuando el usuario quiera remover AutoMapper para hacer el mapping explicito, predecible y eficiente.

## Contenido

- Objetivo
- Checklist operativo
- Secuencia recomendada de trabajo
- Riesgos a vigilar
- Criterios de salida de la fase
- Formato de reporte sugerido

## Objetivo

Eliminar AutoMapper y reemplazarlo por proyecciones LINQ y mapping manual explicito, manteniendo
los contratos actuales y mejorando la eficiencia de consultas con EF Core.

## Checklist operativo

### 1. Remocion de libreria

- Eliminar `AutoMapper`.
- Eliminar extensiones asociadas de DI y configuracion.
- Remover `Profile`, `CreateMap`, `IMapper` y registros equivalentes.
- Buscar uso de `ProjectTo`, `Map`, `MapperConfiguration`, resolvers y converters propios de AutoMapper.

### 2. Implementar proyecciones LINQ

- Para consultas sobre `IQueryable`, crear metodos `.AsDto()` usando `.Select(x => new MyDto { ... })`.
- Asegurar que la proyeccion pueda traducirse a SQL y no fuerce materializacion innecesaria en memoria.
- Mantener los DTOs como contratos explicitos.
- Mantener `AsNoTracking()` en queries de solo lectura cuando aplique para no degradar rendimiento.

```csharp
public static IQueryable<OrderDto> AsDto(this IQueryable<Order> query)
{
    return query.Select(x => new OrderDto
    {
        Id = x.Id,
        Number = x.Number,
        CustomerName = x.Customer.Name,
        Total = x.Total
    });
}
```

### 3. Crear MappingExtensions

- Crear una clase `MappingExtensions` por modulo o capa si el volumen lo requiere.
- Ubicar alli mappings a DTOs y, cuando aplique, conversiones hacia entidades o modelos internos.
- Separar mappings de lectura (`IQueryable -> DTO`) de mappings en memoria (`Entity -> DTO`, `DTO -> Entity`).

Patrones recomendados:

- `AsDto()` para `IQueryable`
- `ToDto()` para objetos ya materializados
- `ToEntity()` o `ApplyChanges()` para transformaciones inversas si realmente se necesitan

### 4. Revisar impacto funcional

- Validar que los contratos de salida no cambien por diferencias de nombres, nulos o colecciones.
- Revisar nested objects, flattening y valores calculados que antes resolvia AutoMapper.
- Si un mapping contiene logica compleja, mover esa logica a un servicio o al dominio, no a la extension.

### 5. Ejecutar suite de pruebas

- Ejecutar toda la suite.
- Ejecutar `dotnet build` antes de la suite si se removieron paquetes o se tocaron consultas base.
- Exigir `Pass Rate` del 100% antes de marcar la fase lista para deploy.
- Si fallan tests, revisar primero:
  - diferencias de shape en DTOs
  - propiedades no mapeadas
  - consultas EF Core que ya no traducen a SQL
  - mappings inversos que quedaron incompletos

## Secuencia recomendada de trabajo

1. Inventariar `AutoMapper`, `Profile`, `CreateMap`, `ProjectTo`, `Map` e `IMapper`.
2. Migrar primero queries a `.AsDto()` sobre `IQueryable`.
3. Migrar mappings en memoria a `ToDto()` o `ToEntity()`.
4. Eliminar configuracion y dependencias de AutoMapper.
5. Ejecutar restore, build y toda la suite de tests.
6. Reportar gaps funcionales y optimizaciones obtenidas.

## Riesgos a vigilar

- Perder traduccion a SQL por introducir logica no traducible dentro de `.Select(...)`.
- Materializar entidades antes de proyectar, aumentando ancho de banda y consumo de memoria.
- Omitir propiedades que AutoMapper resolvia implicitamente.
- Mezclar mapping con logica de negocio.

## Criterios de salida de la fase

- **Completada**: AutoMapper fue removido, las proyecciones criticas usan LINQ, `dotnet build` pasa y la suite pasa al 100%.
- **Parcial**: queda coexistencia temporal entre mappings manuales y AutoMapper o existen tests pendientes.
- **Bloqueada**: mappings complejos o dependencias externas impiden remover AutoMapper de forma segura.

## Formato de reporte sugerido

- Proyectos donde se elimino AutoMapper
- Profiles y registros DI removidos
- Proyecciones `.AsDto()` creadas
- `MappingExtensions` agregadas o actualizadas
- Cambios en queries optimizadas para SQL
- Resultado de restore/build/test
- Gaps, riesgos y siguientes pasos
