# Referencia: Pruebas Unitarias (/unit-testing)

## Estructura de carpetas

```
[App].[Capa].Tests/
├── [Feature]/
│   ├── [NombreClase]Tests.cs
│   └── [Entidad]Builder.cs    ← crear solo si la entidad tiene más de 3 campos
└── [App].[Capa].Tests.csproj
```

## Archivo .csproj

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <IsPackable>false</IsPackable>
    <IsTestProject>true</IsTestProject>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="coverlet.collector" Version="8.0.0">
      <IncludeAssets>runtime; build; native; contentfiles; analyzers; buildtransitive</IncludeAssets>
      <PrivateAssets>all</PrivateAssets>
    </PackageReference>
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="18.3.0" />
    <PackageReference Include="NSubstitute" Version="5.3.0" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.5">
      <IncludeAssets>runtime; build; native; contentfiles; analyzers; buildtransitive</IncludeAssets>
      <PrivateAssets>all</PrivateAssets>
    </PackageReference>
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\[App].[Capa]\[App].[Capa].csproj" />
  </ItemGroup>
</Project>
```

## Patrón: clase de test

La clase bajo prueba (SUT) se instancia en el constructor del test inyectando los mocks. Esto
refleja exactamente cómo funciona el DI en producción y es el patrón estándar con NSubstitute.
Si la clase es estática (como un helper o generador), llámala directamente sin instanciar — ver
ejemplo real al final de este archivo.

```csharp
namespace [App].[Capa].Tests.[Feature];

public class [NombreClase]Tests
{
    private readonly I[Dependencia1] _[dependencia1]Mock;
    private readonly I[Dependencia2] _[dependencia2]Mock;
    private readonly [NombreClase] _sut;

    public [NombreClase]Tests()
    {
        _[dependencia1]Mock = Substitute.For<I[Dependencia1]>();
        _[dependencia2]Mock = Substitute.For<I[Dependencia2]>();
        // Instanciar el SUT inyectando los mocks, igual que lo hace el DI container
        _sut = new [NombreClase](_[dependencia1]Mock, _[dependencia2]Mock);
    }

    [Fact]
    public async Task [Accion]_[Contexto]_[ResultadoEsperado]()
    {
        // Arrange
        _[dependencia1]Mock.[Metodo](Arg.Any<[Tipo]>())
            .Returns(Task.FromResult([valorRetorno]));

        // Act
        var result = await _sut.[MetodoAProbar]([param]);

        // Assert
        Assert.Equal([esperado], result);
        await _[dependencia1]Mock.Received(1).[Metodo](Arg.Any<[Tipo]>());
    }

    [Fact]
    public async Task [Accion]_ColisionDetectada_ReintentaHastaObtenerUnico()
    {
        // Arrange - simular múltiples retornos (colisión en primer intento, éxito en segundo)
        _[dependencia1]Mock.[Metodo](Arg.Any<[Tipo]>())
            .Returns(true, false); // primera llamada true (colisión), segunda false (libre)

        // Act
        var result = await _sut.[MetodoAProbar]([param]);

        // Assert
        await _[dependencia1]Mock.Received(2).[Metodo](Arg.Any<[Tipo]>());
    }

    [Fact]
    public async Task [Accion]_ParametroEspecifico_ResultadoEspecifico()
    {
        // Arrange - usar Arg.Is cuando el valor del parámetro importa
        _[dependencia1]Mock.[Metodo](Arg.Is<[Tipo]>(x => x.[Propiedad] == "[valor]"))
            .Returns(false);

        // Act
        var result = await _sut.[MetodoAProbar]([param]);

        // Assert
        Assert.Equal("[esperado]", result);
    }
}
```

## Patrón: Builder de entidad

Usar cuando la entidad tiene más de 3 campos o se usa en múltiples tests con variaciones.

```csharp
namespace [App].[Capa].Tests.[Feature];

public class [Entidad]Builder
{
    private readonly [Entidad] _entity = new();

    // Constructor establece valores válidos por defecto
    public [Entidad]Builder()
    {
        _entity.[Id] = "[valor-por-defecto]";
        _entity.[Estado] = "A";
        _entity.[FechaCreacion] = DateTime.Now;
    }

    public [Entidad]Builder With[Propiedad]([Tipo] value)
    {
        _entity.[Propiedad] = value;
        return this;
    }

    public [Entidad]Builder With[OtraPropiedad]([Tipo] value)
    {
        _entity.[OtraPropiedad] = value;
        return this;
    }

    public [Entidad] Build() => _entity;
}
```

## Uso del Builder en tests

```csharp
// En el test:
var entidad = new [Entidad]Builder()
    .With[Propiedad]("[valor-especifico]")
    .Build();

// Lista de entidades para mock:
var entidades = new List<[Entidad]>
{
    new [Entidad]Builder().With[Id]("001").Build(),
    new [Entidad]Builder().With[Id]("002").With[Estado]("I").Build(),
};
_repositoryMock.GetAsync(orderBy: Arg.Any<Func<IQueryable<[Entidad]>, IOrderedQueryable<[Entidad]>>>())
    .Returns(Task.FromResult((IEnumerable<[Entidad]>)entidades));
```

## Reglas de NSubstitute

| Patrón | Cuándo usarlo |
|---|---|
| `Arg.Any<T>()` | Cuando el valor exacto del parámetro no importa para el test |
| `Arg.Is<T>(pred)` | Cuando quieres verificar que se llamó con un valor específico |
| `.Returns(val)` | Retorno simple |
| `.Returns(val1, val2)` | Múltiples retornos consecutivos (útil para simular reintentos) |
| `.Returns(Task.FromResult(x))` | Para métodos async |
| `.Received(n)` | Verificar que se llamó exactamente n veces |
| `.DidNotReceive()` | Verificar que no se llamó |

## Ejemplo real (del repositorio)

Este ejemplo muestra cómo se prueba un generador de códigos únicos con detección de colisiones:

```csharp
public class GeneradorCodigoTests
{
    private readonly IGenericRepository<Activacion> _repositoryMock;

    public GeneradorCodigoTests()
    {
        _repositoryMock = Substitute.For<IGenericRepository<Activacion>>();
    }

    [Fact]
    public async Task GenerarCodigo_SinActivacionesPrevias_RetornaPrimerCodigo()
    {
        // Arrange
        _repositoryMock.GetAsync(orderBy: Arg.Any<Func<IQueryable<Activacion>, IOrderedQueryable<Activacion>>>())
            .Returns(Task.FromResult(Enumerable.Empty<Activacion>()));
        _repositoryMock.AnyCoincidenceAsync(Arg.Any<Expression<Func<Activacion, bool>>>())
            .Returns(false);

        // Act
        string codigo = await GeneradorCodigo.CrearAsync(_repositoryMock);

        // Assert
        Assert.Equal("C0001", codigo);
        await _repositoryMock.Received(1).GetAsync(
            orderBy: Arg.Any<Func<IQueryable<Activacion>, IOrderedQueryable<Activacion>>>());
    }

    [Fact]
    public async Task GenerarCodigo_ColisionEnPrimerIntento_ReintentoRetornaCodigo()
    {
        // Arrange - primera llamada hay colisión, segunda está libre
        var existentes = new List<Activacion> { new ActivacionBuilder().WithId("C0001").Build() };
        _repositoryMock.GetAsync(orderBy: Arg.Any<Func<IQueryable<Activacion>, IOrderedQueryable<Activacion>>>())
            .Returns(Task.FromResult((IEnumerable<Activacion>)existentes));
        _repositoryMock.AnyCoincidenceAsync(Arg.Any<Expression<Func<Activacion, bool>>>())
            .Returns(true, false);

        // Act
        string codigo = await GeneradorCodigo.CrearAsync(_repositoryMock);

        // Assert
        Assert.Equal("C0002", codigo);
        await _repositoryMock.Received(2).GetAsync(
            orderBy: Arg.Any<Func<IQueryable<Activacion>, IOrderedQueryable<Activacion>>>());
    }
}
```
