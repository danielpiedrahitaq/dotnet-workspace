# Modules Style Guidelines

## 1. Resumen visual

- Tipo de pieza: icono de modulo con contenedor redondeado, pictograma central y etiqueta textual.
- Lenguaje visual: corporativo, limpio, monocromatico (azul sobre blanco).
- Estructura general: marco cuadrado redondeado + pictograma funcional + titulo inferior.

## 2. Lienzo y sistema de medidas

- Lienzo SVG: `195.5 x 195.5` unidades (`viewBox="0 0 195.5 195.5"`).
- Contenedor principal: `191.5 x 191.5`, desplazado `x=2`, `y=2`.
- Radio de borde del contenedor: `17.64` en ambos ejes (`rx` y `ry`).
- Borde externo adicional: path de contorno ocupando todo el lienzo, con forma cuadrada redondeada.

## 3. Paleta de color

- Color primario: `#3A7BBF`.
  - Uso: borde principal, pictograma central y texto.
- Color de fondo: `#FFFFFF`.
  - Uso: relleno del contenedor interior.

### Tokens recomendados

- `--color-primary: #3A7BBF;`
- `--color-surface: #FFFFFF;`

## 4. Tipografia

- Familia declarada: `NexaBold`, fallback `"Nexa Bold"`.
- Estilo tipografico: negrita/display para rotulado de modulo.
- Tamano de fuente: `30px`.
- Color de texto: `#3A7BBF`.
- Patron de texto: nombre del modulo en una sola linea cuando sea posible.
- Posicion del texto: zona inferior con desplazamiento horizontal variable segun longitud del nombre.

## 5. Iconografia central

- El pictograma central puede representarse como un grupo transformado o como paths directos.
- Area funcional recomendada: mitad superior del modulo, manteniendo balance visual con la etiqueta inferior.
- El tema semantico del pictograma cambia por modulo (ejemplo: analitica, credito, seguridad, etc.).
- Estilo: forma solida, sin trazos, sin gradientes, sin sombras.

## 6. Composicion y jerarquia

- Jerarquia 1: marco contenedor (delimita el modulo y su estilo de familia).
- Jerarquia 2: pictograma central (significado funcional principal).
- Jerarquia 3: etiqueta textual inferior (nombre del modulo).
- Balance visual: el icono se centra en la mitad superior; el texto ancla la lectura en la mitad inferior.
- Contraste: alto (azul medio sobre blanco), legible en tamanos pequenos y medianos.

## 7. Geometria y espaciados observados

- Margen exterior del contenedor blanco respecto del lienzo: `2` unidades por lado.
- Espacio vertical aproximado entre pictograma y texto: amplio, orientado a evitar colision visual.
- Esquinas redondeadas: consistentes entre fondo y contorno.

## 8. Reglas de estilo para replicas

- Mantener esquema monocromatico: solo `#3A7BBF` + `#FFFFFF`.
- Mantener bordes redondeados con radio proporcional aproximado de `~9%` del lado del contenedor.
- Mantener texto en peso bold y en una unica linea siempre que sea posible.
- Evitar efectos no presentes en el original (sombras, blur, gradientes, strokes decorativos).
- Preservar proporcion vertical: icono arriba, etiqueta abajo.
- Si no existe `NexaBold`, usar fallback de sans-serif geometrica en negrita.

## 9. Especificacion rapida (para implementacion)

```css
:root {
  --color-primary: #3A7BBF;
  --color-surface: #FFFFFF;
  --font-module: "NexaBold", "Nexa Bold", "Montserrat", "Poppins", sans-serif;
}
```

## 10. Notas de consistencia

- Los ejemplos usan clase reutilizable (`.st1`) para el color primario de formas.
- El texto puede estar inline o normalizado a una clase comun para todos los modulos.
- No se observan variantes de estado (hover/active/disabled), por lo que el estilo base es estatico.
