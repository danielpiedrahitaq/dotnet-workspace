# Design Spec - design-aplicativos-icons (modules phase)

## Goal

Create a reusable skill that designs corporate SVG module icons with a fixed organizational style and outputs 3 ready-to-use alternatives per request.

## Scope

- In scope: module components.
- Out of scope (later phase): aplicativos and menus.

## Functional Behavior

- Accept module context and optional label.
- If label is missing, propose one.
- Generate exactly 3 alternatives as files.
- Each alternative is a full module component:
  - rounded frame,
  - central pictogram,
  - lower textual label.

## Visual Constraints

Based on `skills/design-aplicativos-icons/modules-style-guidelines.md`:

- `viewBox="0 0 195.5 195.5"`
- inner container: `x=2 y=2 width=191.5 height=191.5 rx=17.64 ry=17.64`
- palette only: `#3A7BBF` and `#FFFFFF`
- fixed hierarchy: frame > pictogram > label
- no gradients, shadows, blur, or extra decorative effects

## Variation Strategy

- Keep base layout and typography stable.
- Vary only central pictogram concept and micro-composition.
- Maintain family consistency across the 3 alternatives.

## Output Contract

- directory: `output/modules/<slug-modulo>/`
- files:
  - `mod-<slug>-alt-01-<concepto>.svg`
  - `mod-<slug>-alt-02-<concepto>.svg`
  - `mod-<slug>-alt-03-<concepto>.svg`
  - `README.md`

`README.md` includes rationale and style compliance checklist.

## Initial Eval Set

Add 3 prompt-based eval cases to validate:

1. explicit module label (Credito)
2. explicit module label (Informes BI)
3. missing module label (skill proposes one)
