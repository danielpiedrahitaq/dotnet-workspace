# SVG/XML Best Practices for Module Icons

This reference adapts strong practices from `svg-logo-designer` to the module-icon system.

## 1) XML/SVG Structure Discipline

- Use valid XML structure and properly closed tags.
- Keep a deterministic root shape:
  - `<svg ... viewBox="0 0 195.5 195.5">`
  - `defs/style`
  - container rect
  - outer border path
  - pictogram paths/groups
  - text label
- Avoid random attribute order changes between alternatives.

## 2) Semantic Grouping

- Group icon parts logically with `<g>` only when it helps readability.
- Keep clear separation between shell and pictogram.
- Reuse class `.st1` for primary fill to keep consistency.

## 3) Geometry and Precision

- Use reasonable decimal precision (2-3 decimals max in most cases).
- Avoid unnecessary path complexity.
- Prefer clean path commands over noisy converted geometry.

## 4) Visual Balance

- Preserve negative space; avoid dense, blocked shapes.
- Keep moderate stroke/fill mass aligned with human-designed references.
- Ensure readability at small display sizes.

## 5) Typography Safety

- Respect fixed baseline transform from skill rules.
- Preserve diacritics/accents.
- For long labels, use two-line `<tspan>` strategy and side margins.

## 6) Performance and Clean Output

- Remove unused defs, hidden elements, and dead groups.
- Do not include metadata clutter when not required.
- Keep output compact but still editable.

## 7) Forbidden Patterns

- No gradients, shadows, blur, glow, masks, or filters.
- No extra colors beyond `#3A7BBF` and `#FFFFFF`.
- No decorative, non-semantic ornamentation.

## 8) Creative Quality Rules

- Each of the 3 alternatives must express a different concept family.
- Avoid clipart feel; build deliberate metaphors.
- Prioritize icon ideas that are memorable and domain-relevant.
