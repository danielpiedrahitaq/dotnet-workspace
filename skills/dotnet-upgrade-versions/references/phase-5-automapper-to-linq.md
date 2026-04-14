# Fase 5 - Eliminar AutoMapper y usar proyecciones LINQ

Aplica esta fase cuando la Fase 1 este completada (proyecto compila sobre .NET 10 con build y
tests verdes) y el usuario solicite remover AutoMapper para hacer el mapping explicito,
predecible y eficiente.

## Contenido

- Objetivo
- Criterio de entrada
- Coexistencia temporal
- Checklist operativo
  - 1. Inventario previo de AutoMapper
  - **1.1 Clasificación de ReverseMap por complejidad (5 Tiers)** ← leer antes de planificar migración
  - **1.2 Criterio de inviabilidad de ReverseMap** ← detectar mappings matemáticamente imposibles
  - **1.3 Patrón Domain Service para Tier 4** ← usar cuando ReverseMap es inviable
  - **1.4 Custom Resolvers — Patrón de refactorización**
  - 2–7. Remocion, proyecciones, mappings, MappingExtensions, impacto, tests
- Secuencia recomendada de trabajo
- **Plan secuencial Fase 5a / 5b / 5c** ← sub-fases por nivel de riesgo
- Riesgos a vigilar
- Criterios de salida de la fase
- Formato de reporte sugerido

## Objetivo

Eliminar AutoMapper y reemplazarlo por proyecciones LINQ y mapping manual explicito, manteniendo
los contratos actuales y mejorando la eficiencia de consultas con EF Core.

## Criterio de entrada

- Fase 1 completada: proyecto compila sobre .NET 10 con `dotnet build` y `dotnet test` verdes.
- No iniciar esta fase si la Fase 1 quedo en estado Bloqueado sin instruccion explicita
  del usuario.
- Esta fase es independiente de las Fases 2, 3 y 4 — puede ejecutarse despues de la Fase 1
  aunque las otras no se hayan ejecutado todavia.

## Coexistencia temporal

Si el volumen de profiles es grande o el riesgo es alto, es valido migrar por modulo y
mantener AutoMapper activo para los modulos no migrados:

1. No remover AutoMapper todavia.
2. Migrar un modulo completo: reemplazar `ProjectTo` y `Map` por extensiones LINQ.
3. Validar con `dotnet build` y `dotnet test`.
4. Continuar con el siguiente modulo.
5. Remover AutoMapper y su configuracion solo cuando todos los modulos esten migrados.

La coexistencia es temporal y debe documentarse con un criterio de cierre claro.

## Checklist operativo

### 1. Inventario previo de AutoMapper

Antes de modificar nada, inventariar:
- Todos los `Profile` y sus `CreateMap`.
- Usos de `ProjectTo` (proyeccion en `IQueryable` — critico para no perder traduccion a SQL).
- Usos de `Map`, `MapperConfiguration`, resolvers y converters personalizados.
- Mappings inversos (`ReverseMap`) y transformaciones en dos sentidos.
- Tests que dependen de `IMapper`.
- Si hay mappings que materializan entidades en memoria antes de mapear (riesgo de rendimiento).

### 1.1 Clasificación de ReverseMap por complejidad (5 Tiers)

Cada `.ReverseMap()` encontrado debe clasificarse antes de planificar su migración:

| Tier | Tipo | Señal en el código | Estrategia | Esfuerzo |
|---|---|---|---|---|
| 1 | Simple sin lógica | `CreateMap<A, B>().ReverseMap()` sin ForMember | `AsDto()` + `ToEntity()` | ~15 min |
| 2 | Unidireccional real | Solo se usa en lectura; la escritura va por command | `AsDto()` único + `UpdateCommand` separado | ~20 min |
| 3 | Con resolver inline | `ForMember(x => x.Price, opt => opt.MapFrom<PriceResolver>())` | Función privada o estática en extension | ~30 min |
| 4 | Lógica de negocio inviable | Campos computados irreversibles (ver criterio abajo) | **Domain Service** — no mapping | ~60 min |
| 5 | Composable/anidada | Mappings que referencian otros profiles por tipo | Proyecciones reutilizables con `.Select()` | ~15 min |

### 1.2 Criterio de inviabilidad de ReverseMap

Un `ReverseMap` es **matematicamente inviable** cuando la funcion inversa no existe o destruye datos.
Señales de alerta:

- Campos computados: `Total = Subtotal × (1 - DescuentoPercentage%)` — no se puede recalcular
  `Subtotal` desde `Total` sin conocer el descuento original.
- Lógica de estado derivada: `Status = PaidAmount >= Total ? "Paid" : "Pending"` — el DTO no
  contiene toda la informacion necesaria para reconstruir el estado de la entidad.
- Transformaciones de formato irreversibles: `"DEPT-{id}"` como string — no se puede extraer `id`
  de forma segura sin parsear y asumir el formato.

**Regla**: si mapear DTO → Entity requiere datos que no estan en el DTO, o si el resultado seria
una aproximacion, el mapping inverso es **inviable**. Usar el patron Domain Service (Tier 4).

### 1.3 Patrón Domain Service para Tier 4 (ReverseMap inviable)

Cuando ReverseMap es inviable, separar lectura de escritura explicitamente:

```
GetInvoiceDetailsQuery  →  proyeccion LINQ directa (SQL-translatable)
UpdateInvoiceCommand    →  handler con logica en el dominio, no en mapping
InvoiceCalculationService → calculos financieros desacoplados y testeables
```

```csharp
// Lectura: proyeccion LINQ directa
public static IQueryable<InvoiceDto> AsDto(this IQueryable<Invoice> query)
    => query.Select(x => new InvoiceDto
    {
        Id = x.Id,
        Subtotal = x.Subtotal,
        DiscountPercentage = x.DiscountPercentage,
        Total = x.Subtotal * (1 - x.DiscountPercentage / 100m),
        Status = x.PaidAmount >= x.Total ? "Paid" : "Pending"
    });

// Escritura: comando con logica en handler, no en mapping
public class UpdateInvoiceCommandHandler
{
    public async Task Handle(UpdateInvoiceCommand cmd, CancellationToken ct)
    {
        var invoice = await _repo.GetByIdAsync(cmd.Id, ct);
        invoice.ApplyDiscount(cmd.DiscountPercentage); // lógica en el dominio
        await _uow.SaveChangesAsync(ct);
    }
}
```

Regla: **nunca poner logica de negocio dentro de una extension de mapping**. Si la transformacion
requiere calculos, moverla al handler o a un Domain Service.

### 1.4 Custom Resolvers — Patrón de refactorización

Los resolvers personalizados (`IValueResolver<,>`) son logica acoplada al mapper. Al migrar:

- Extraer la logica a un metodo privado o estatico en la clase de extension.
- Aplicar inline dentro del `Select()` o `AsDto()`.
- Nunca resolver en memoria si la proyeccion puede hacerse en SQL.

```csharp
// Antes: PriceResolver (AutoMapper)
public class PriceResolver : IValueResolver<Product, ProductDto, decimal>
{
    public decimal Resolve(Product src, ProductDto dest, decimal dm, ResolutionContext ctx)
        => src.Category == "Premium" ? src.Price * 0.90m : src.Price * 0.95m;
}

// Después: función estática inline
public static IQueryable<ProductDto> AsDto(this IQueryable<Product> query)
    => query.Select(x => new ProductDto
    {
        Id = x.Id,
        Name = x.Name,
        FinalPrice = x.Category == "Premium" ? x.Price * 0.90m : x.Price * 0.95m
    });
```

Si la logica del resolver NO puede traducirse a SQL (por ejemplo, llama a servicios externos),
moverla al handler despues de materializar la entidad — nunca dentro de un `.Select()`.

### 2. Remocion de libreria

- Eliminar `AutoMapper` y extensiones de DI asociadas.
- Remover `Profile`, `CreateMap`, `IMapper` y registros equivalentes.
- Remover `AddAutoMapper()` del DI.

### 3. Implementar proyecciones LINQ para IQueryable

Para consultas sobre `IQueryable`, crear metodos de extension `.AsDto()`:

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

- Asegurar que la proyeccion pueda traducirse a SQL — no introducir metodos C# dentro del
  `.Select()` que EF Core no pueda traducir.
- Mantener los DTOs como contratos explicitos.
- Mantener `AsNoTracking()` en queries de solo lectura cuando aplique.

### 4. Implementar mappings en memoria

Para objetos ya materializados (fuera de `IQueryable`), crear metodos `.ToDto()` o `.ToEntity()`:

```csharp
public static OrderDto ToDto(this Order order)
{
    return new OrderDto
    {
        Id = order.Id,
        Number = order.Number,
        Total = order.Total
    };
}
```

### 5. Crear MappingExtensions

- Crear una clase `MappingExtensions` por modulo o capa si el volumen lo requiere.
- Separar mappings de lectura (`IQueryable -> DTO`) de mappings en memoria (`Entity -> DTO`).
- No introducir logica de negocio en las extensions — solo transformacion de datos.

Patrones recomendados:

- `AsDto()` para `IQueryable`
- `ToDto()` para objetos ya materializados
- `ToEntity()` o `ApplyChanges()` para transformaciones inversas si realmente se necesitan

### 6. Revisar impacto funcional

- Validar que los contratos de salida no cambien por diferencias de nombres, nulos o
  colecciones respecto a lo que AutoMapper resolvia.
- Revisar nested objects, flattening y valores calculados que antes resolvia AutoMapper
  implicitamente.
- Si un mapping contiene logica compleja, mover esa logica a un servicio o al dominio.

### 7. Ejecutar suite de pruebas

```bash
dotnet build
dotnet test --configuration Release --verbosity normal
```

- Exigir 100% pass rate antes de marcar la fase lista.
- Si fallan tests, revisar:
  - Diferencias de shape en DTOs
  - Propiedades no mapeadas
  - Consultas EF Core que ya no traducen a SQL
  - Mappings inversos incompletos

## Secuencia recomendada de trabajo

1. Ejecutar inventario previo: `Profile`, `CreateMap`, `ProjectTo`, `Map`, `IMapper`.
2. Decidir si se hace migracion completa o por coexistencia temporal por modulo.
3. Migrar primero las queries con `ProjectTo` a `.AsDto()` sobre `IQueryable` — son las de
   mayor impacto en rendimiento si se materializan incorrectamente.
4. Migrar mappings en memoria a `ToDto()` o `ToEntity()`.
5. Si es coexistencia: validar modulo por modulo antes de continuar.
6. Eliminar configuracion y dependencias de AutoMapper cuando todo este migrado.
7. Ejecutar restore, build y toda la suite de tests.
8. Reportar gaps funcionales y optimizaciones obtenidas.

## Plan secuencial Fase 5a / 5b / 5c

Cuando hay muchos mappings o varios con resolvers complejos, dividir en sub-fases reduce el riesgo
y permite validar entre pasos antes de continuar.

**Fase 5a — Tiers 1 y 2 (~35 min) — Bajo riesgo, alta velocidad**

Empezar por los mappings mas sencillos para ganar confianza y establecer el patron de la solucion:
- Migrar todos los `ReverseMap` simples (Tier 1): crear `AsDto()` + `ToEntity()`.
- Migrar los unidireccionales (Tier 2): crear `AsDto()` + separar la escritura en un command.
- Ejecutar `dotnet build` y `dotnet test` al cierre.
- No continuar a Fase 5b si hay tests en rojo.

**Fase 5b — Tiers 3 y 4 (~90 min) — Riesgo medio-alto, requiere tests de integración**

Abordar los mappings con logica:
- Migrar resolvers personalizados (Tier 3): extraer logica a metodos estaticos inline.
- Migrar los mappings con logica de negocio inviable (Tier 4): refactorizar a Domain Service.
  Ver sección 1.3 de este archivo para el patron recomendado.
- Ejecutar suite completa incluyendo tests de integracion (commits, rollbacks, calculos).
- Validar que la logica financiera o de estado produce resultados identicos a la version anterior.

**Fase 5c — Tier 5 + limpieza (~15 min) — Cierre**

- Migrar mappings composables (Tier 5): proyecciones reutilizables con `.Select()`.
- Remover toda la configuracion de AutoMapper: `AddAutoMapper()`, `Profile`, `IMapper`.
- Ejecutar `dotnet build` y `dotnet test` final.
- Confirmar que no queda ninguna referencia a `AutoMapper` en el codigo.

## Riesgos a vigilar

- Perder traduccion a SQL por introducir logica no traducible dentro de `.Select(...)`.
- Materializar entidades antes de proyectar, aumentando ancho de banda y consumo de memoria.
- Omitir propiedades que AutoMapper resolvia implicitamente por convencion de nombres.
- Mezclar mapping con logica de negocio en las extensions.
- Ejecutar Fase 5c antes de validar Fase 5b — remover AutoMapper con tests en rojo oculta fallos.

## Criterios de salida de la fase

- **Completada**: AutoMapper fue removido; las proyecciones criticas usan LINQ; `dotnet build`
  pasa y la suite pasa al 100%.
- **Parcial**: coexistencia temporal entre mappings manuales y AutoMapper documentada, o
  existen tests pendientes.
- **Bloqueada**: mappings complejos o dependencias externas impiden remover AutoMapper de
  forma segura.

## Formato de reporte sugerido

- Proyectos donde se elimino AutoMapper
- Profiles y registros DI removidos
- Proyecciones `.AsDto()` creadas (y si traducen a SQL)
- Mappings `.ToDto()` / `.ToEntity()` creados
- `MappingExtensions` agregadas o actualizadas
- Modulos en coexistencia temporal (si aplica)
- Resultado de restore/build/test
- Gaps, riesgos y siguientes pasos
