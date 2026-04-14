# Fase 3 - Migracion de serializacion (Newtonsoft.Json → System.Text.Json)

Aplica esta fase para reemplazar Newtonsoft.Json por System.Text.Json preservando exactamente
los contratos JSON publicos de la aplicacion.

## Contenido

- Objetivo
- Criterio de entrada
- Auditoria previa obligatoria
- Que NO hace esta fase
- Checklist operativo
- Coexistencia temporal
- Puntos de atencion criticos
- Secuencia recomendada de trabajo
- Criterios de salida de la fase
- Formato de reporte sugerido

## Objetivo

Remover la dependencia de Newtonsoft.Json y migrar toda la configuracion de serializacion a
System.Text.Json sin romper los contratos JSON observables por clientes externos, webhooks o
integraciones.

## Criterio de entrada

- Fase 1 completada: proyecto compila sobre .NET 10 con build y tests verdes.
- La auditoria previa (ver abajo) fue ejecutada y no hay dependencias externas que bloqueen
  la remocion de Newtonsoft (o si las hay, estan documentadas y se decidio continuar de todos
  modos).

## Auditoria previa obligatoria

Antes de modificar cualquier archivo, inventariar:

1. **Atributos de serializacion en uso**:
   - Usos de `[JsonProperty]`, `[JsonIgnore]`, `[JsonConverter]`, `[JsonConstructor]`.
   - Usos de `ReferenceLoopHandling`, `NullValueHandling`, `DefaultValueHandling`.
   - Usos de `ContractResolver` o `NamingStrategy` personalizados.

2. **Converters personalizados**: listar cada `JsonConverter<T>` de Newtonsoft y evaluar
   si tiene equivalente directo en STJ o requiere reescritura.

3. **Polimorfismo**: detectar si hay serializacion de tipos abstractos o jerarquias con
   `TypeNameHandling` — STJ maneja esto de forma diferente y requiere `[JsonDerivedType]`.

4. **Dependencias externas**: verificar si algun paquete NuGet de tercero referenciado tiene
   `Newtonsoft.Json` como dependencia directa en su `.csproj`. Si la tiene, remover Newtonsoft
   del proyecto puede romper la resolucion del paquete externo en runtime. En ese caso:
   - Reportar el paquete externo al usuario.
   - Evaluar si existe una version del paquete externo que ya no depende de Newtonsoft.
   - Si no la hay, mantener Newtonsoft como dependencia transitiva y migrar solo el codigo
     propio a STJ (coexistencia).

5. **Contrato JSON publico**: identificar endpoints o mensajes cuyo contrato JSON es consumido
   por clientes externos (APIs publicas, webhooks). Estos son los mas criticos — un cambio
   de nombre de campo o casing diferente puede romper integraciones silenciosamente.

Si la auditoria revela riesgos altos (polimorfismo complejo, ContractResolver personalizado,
dependencias externas con Newtonsoft), reportar los riesgos al usuario antes de proceder.

## Que NO hace esta fase

- No toca la logica de negocio ni los handlers.
- No cambia el TFM ni las versiones de otros paquetes.
- No elimina Newtonsoft si una dependencia externa lo requiere transitivamente — solo migra
  el codigo propio y deja Newtonsoft como dependencia transitiva.

## Checklist operativo

### 1. Reemplazar atributos de serializacion

```csharp
// Antes
[JsonProperty("nombre")]
public string Nombre { get; set; }

// Despues
[JsonPropertyName("nombre")]
public string Nombre { get; set; }
```

Tabla de equivalencias de atributos:

| Newtonsoft.Json              | System.Text.Json               | Notas                              |
|------------------------------|--------------------------------|------------------------------------|
| `[JsonProperty("x")]`        | `[JsonPropertyName("x")]`      | Equivalente directo                |
| `[JsonIgnore]`               | `[JsonIgnore]`                 | Mismo nombre, namespace distinto   |
| `[JsonConverter(typeof(X))]` | `[JsonConverter(typeof(X))]`   | Mismo nombre, implementacion diferente |
| `[JsonConstructor]`          | `[JsonConstructor]`            | Equivalente directo                |
| `ReferenceLoopHandling`      | `ReferenceHandler.Preserve`    | Configuracion de JsonSerializerOptions |
| `NullValueHandling.Ignore`   | `DefaultIgnoreCondition.WhenWritingNull` | En JsonSerializerOptions  |
| `NamingStrategy.CamelCase`   | `JsonNamingPolicy.CamelCase`   | En JsonSerializerOptions           |

### 2. Reescribir converters personalizados

Los converters de Newtonsoft heredan de `JsonConverter<T>` (Newtonsoft) y los de STJ de
`JsonConverter<T>` (System.Text.Json). La interfaz es diferente:

```csharp
// Newtonsoft
public class MiConverter : Newtonsoft.Json.JsonConverter<MiTipo>
{
    public override MiTipo ReadJson(JsonReader reader, ...) { ... }
    public override void WriteJson(JsonWriter writer, ...) { ... }
}

// System.Text.Json
public class MiConverter : System.Text.Json.Serialization.JsonConverter<MiTipo>
{
    public override MiTipo Read(ref Utf8JsonReader reader, ...) { ... }
    public override void Write(Utf8JsonWriter writer, ...) { ... }
}
```

Reescribir cada converter identificado en la auditoria.

### 3. Actualizar configuracion en ASP.NET Core

```csharp
// Antes
builder.Services.AddControllers()
    .AddNewtonsoftJson(options =>
    {
        options.SerializerSettings.NullValueHandling = NullValueHandling.Ignore;
        options.SerializerSettings.ReferenceLoopHandling = ReferenceLoopHandling.Ignore;
    });

// Despues
builder.Services.AddControllers()
    .AddJsonOptions(options =>
    {
        options.JsonSerializerOptions.DefaultIgnoreCondition =
            JsonIgnoreCondition.WhenWritingNull;
        options.JsonSerializerOptions.ReferenceHandler =
            ReferenceHandler.IgnoreCycles;
    });
```

### 4. Actualizar usos directos del serializador

```csharp
// Antes
var json = JsonConvert.SerializeObject(obj, settings);
var obj = JsonConvert.DeserializeObject<T>(json);

// Despues
var json = JsonSerializer.Serialize(obj, options);
var obj = JsonSerializer.Deserialize<T>(json, options);
```

### 5. Desinstalar Newtonsoft.Json

Solo despues de migrar todo el codigo y validar que los tests pasan, remover la referencia:

```bash
dotnet remove package Newtonsoft.Json
```

Si hay dependencias externas que lo requieren (detectadas en la auditoria), NO ejecutar este
paso — el paquete quedara como dependencia transitiva.

### 6. Validar contratos JSON

Comparar la shape JSON de los responses antes y despues de la migracion:
- Mismo casing de campos.
- Mismos campos incluidos (ninguno omitido silenciosamente).
- Fechas con el mismo formato.
- Enums con el mismo formato (string vs number).

## Coexistencia temporal

Si el volumen de codigo es grande o el riesgo es alto, es valido migrar por subsistema y
mantener ambas librerias durante la transicion:

1. Dejar `AddNewtonsoftJson()` activo para los controllers no migrados.
2. Migrar un subsistema completo (DTOs + converters + configuracion).
3. Validar con tests.
4. Continuar con el siguiente subsistema.
5. Remover `AddNewtonsoftJson()` y `Newtonsoft.Json` solo cuando todo el codigo este migrado.

La coexistencia es temporal y debe documentarse con una fecha o criterio de cierre claro.

## Puntos de atencion criticos

- `ReferenceLoopHandling`, `ContractResolver` y `TypeNameHandling` no tienen reemplazo 1:1.
  Revisar cada caso individualmente.
- STJ es mas estricto con los tipos — algunos patrones de deserializacion que Newtonsoft
  acepta silenciosamente fallaran en STJ con excepcion en runtime.
- El casing por defecto de STJ es camelCase en .AddJsonOptions() por convencion de ASP.NET Core,
  pero `JsonSerializer.Serialize()` sin opciones usa PascalCase. Asegurarse de usar
  `JsonSerializerOptions` consistentemente.
- Fechas: Newtonsoft serializa `DateTime` con el formato ISO 8601 por defecto; STJ tambien,
  pero los timezones pueden diferir. Verificar si hay clientes que consuman fechas con timezone.

## Secuencia recomendada de trabajo

1. Ejecutar la auditoria previa completa.
2. Reportar riesgos encontrados (polimorfismo, dependencias externas, contratos publicos criticos).
3. Reemplazar atributos de serializacion proyecto por proyecto.
4. Reescribir converters personalizados.
5. Actualizar configuracion en `Program.cs` / `Startup.cs`.
6. Actualizar usos directos del serializador.
7. Ejecutar restore/build/test — validar antes de remover el paquete.
8. Remover `Newtonsoft.Json` si no hay dependencias externas que lo requieran.
9. Validar contratos JSON (shape de responses).
10. Reportar estado final.

## Criterios de salida de la fase

Marca la fase como:

- **Completada**: no quedan referencias a `Newtonsoft.Json` en codigo propio (excepto
  dependencias externas documentadas); `AddNewtonsoftJson()` removido; `dotnet build` y
  `dotnet test` pasan; contratos JSON validados.
- **Parcial**: migracion hecha por subsistema con coexistencia temporal documentada.
- **Bloqueada**: un converter complejo, dependencia externa o contrato publico impide migrar
  de forma segura. Documentar el bloqueo y no iniciar la Fase 4 hasta resolver.

## Formato de reporte sugerido

- Atributos migrados (cantidad por tipo)
- Converters reescritos
- Configuracion ASP.NET Core actualizada
- Uso de Newtonsoft remanente (dependencias externas, subsistemas en coexistencia)
- Contratos JSON validados: si/no y metodo de validacion
- Resultado de `dotnet build`
- Resultado de `dotnet test`
- Bloqueos y siguientes pasos
