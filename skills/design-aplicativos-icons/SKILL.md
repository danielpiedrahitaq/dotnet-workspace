---
name: design-aplicativos-icons
description: Generate corporate SVG module icons using fixed style rules and high-quality pictogram design practices. Use this skill whenever the user asks for module icons, modulo SVGs, icon families for modules/apps/menus that must look consistent, references modules-style-guidelines, requests 3 SVG alternatives, or needs full module components (frame + pictogram + label). Prefer this skill even when the user only says "design icon" if organizational consistency is expected.
---

# Design Aplicativos Icons

Create consistent SVG icons for organizational modules using a fixed visual template and controlled pictogram variation.

Before generating output, read these files:

- `modules-style-guidelines.md`
- `references/svg-xml-best-practices.md`
- `references/good-design-practices.md`

## Scope

- This skill is focused on module components first.
- It generates the full module component, not only the inner icon.
- It always creates exactly 3 alternatives and writes them to `.svg` files.

## Required Inputs

- Module context (domain/function), for example: credit, analytics, security.
- Optional module label text. If missing, propose one and state it.
- Optional destination path. Default: `output/modules/<slug-modulo>/`.

## Non-Negotiable Style Constraints

Read and follow `modules-style-guidelines.md` before generating output.

Hard constraints:

- `viewBox` must be `0 0 195.5 195.5`.
- Main container must be `x=2`, `y=2`, `width=191.5`, `height=191.5`, `rx=17.64`, `ry=17.64`.
- Keep outer rounded border path framing the whole component.
- Use only these colors:
  - Primary: `#3A7BBF`
  - Surface: `#FFFFFF`
- Keep hierarchy fixed:
  - container frame
  - central pictogram
  - lower text label
- Match the visual density of the reference examples: internal icon shapes must avoid heavy blocks and preserve fine internal spacing.
- No gradients, shadows, blur, decorative effects, or extra colors.

## SVG Generation Rules

- Build 3 alternatives with the same frame and typography structure.
- Vary only the central pictogram concept and micro-composition.
- Keep pictograms in the upper visual area and avoid collision with label.
- Keep forms solid and legible in small/medium sizes, but do not over-thicken shapes.
- Prefer detail level similar to `examples/ejemplo-modulo-ic-credito.svg` (fine cut-ins, balanced negative space, moderate stroke mass).
- Use reusable class for primary color when possible (for example `.st1`).
- Prefer clean groups and concise paths.

### Semantic-First Pictogram Method (mandatory)

Before drawing any final path, define these 3 items for each alternative:

- One-line intent: what the icon must communicate in 5-8 words.
- Dominant metaphor: one central idea only.
- Distinctive silhouette logic: how this alternative differs structurally from the others.

Then build the pictogram with this fixed composition pattern:

- one dominant core form,
- one functional support form,
- one directional or relational cue.

Do not skip this structure. If semantic intent is weak or mixed, redesign before writing files.

### Anti-Generic Ideation Pass (mandatory)

Before drawing final paths, run this contrastive pass:

- Write a "generic version" in one line (what a stock icon would do).
- Explicitly invert it with one distinctive composition decision.
- Keep that decision visible in the final silhouette.

Examples of distinctive decisions (domain-agnostic):

- asymmetric weight distribution with controlled counterbalance,
- nested negative-space cut that carries meaning,
- directional progression encoded in shape rhythm,
- fused metaphor where support shape reinforces the core, not decorates it.

If the final result could be replaced by a common icon-pack glyph without losing meaning, reject and redesign.

## Creative Intelligence Layer (inside fixed system)

Apply logo-design ideation quality to the inner pictogram while preserving the module shell.

For every module, generate 3 distinct concept families before drawing paths:

- Concept A: literal functional metaphor (directly recognizable domain object).
- Concept B: structural/process metaphor (flow, control, relationship, lifecycle).
- Concept C: symbolic/strategic metaphor (trust, protection, optimization, growth).

Creativity rules:

- Each alternative must communicate a different idea, not only a tiny shape variation.
- Use negative space intentionally to avoid visual heaviness.
- Favor memorable geometry over generic clipart-like forms.
- Keep semantic clarity at small size: if concept becomes ambiguous, simplify.
- Avoid cliches unless they are reinterpreted with a distinctive composition.
- Keep the guidance domain-agnostic: do not rely on hardcoded module-specific icon recipes.

## Central Pictogram Composition Guardrails

These guardrails are required to avoid heavy, generic, and unclear icons:

- Visual mass target: the filled area should feel moderate, not blocky.
- Dominant-vs-support ratio: dominant form must clearly lead, support forms must not compete.
- Minimum open-space logic: preserve visible internal negative space; avoid merged heavy blobs.
- Recognition speed check: concept should be understandable in under 2 seconds.
- Color-independent meaning: shape alone must communicate intent.
- Micro-detail budget: keep no more than 5 meaningful shape primitives in the core pictogram.
- Read-at-24 test: concept must remain interpretable when mentally reduced to 24px.

Reject alternatives that look like stock icon packs even if technically valid.

Before finalizing, run this quick originality check:

- Can a reviewer explain each alt in one short sentence with different meaning?
- Do the 3 alts avoid sharing the same silhouette logic?
- Does each alt still look like part of the same corporate family?

### Pictogram Quality Gate (mandatory)

Reject and redesign an alternative if any condition is true:

- Icon looks generic, clipart-like, or obvious stock shape reuse.
- Meaning is unclear without reading the module title.
- Fill mass is too dense compared to reference examples.
- The three alternatives share almost the same silhouette.
- Alternative lacks a dominant focal form and becomes visually noisy.
- Alternative mixes multiple metaphors and loses semantic focus.
- Alternative depends on tiny decorative details to explain meaning.
- Alternative could be confused with another module after removing the label.

Accept only when each alternative is semantically distinct, readable at small size, and visually refined.

Score each alternative from 1 to 5 in these dimensions before writing files:

- Semantic clarity
- Originality (non-generic shape logic)
- Formal balance (mass vs negative space)
- Family consistency with module shell
- Recognition speed (quick semantic read)

Minimum acceptance rule:

- no dimension below 4/5
- average score per alternative at least 4.3/5

Additional design checks:

- Accessibility-aware shape clarity: icon meaning cannot depend on color alone.
- Small-size robustness: core meaning must remain clear at reduced size.
- Visual hierarchy: one dominant focal area and secondary support forms.
- Anti-cliche filter: reject generic stock-icon solutions.

### Pairwise differentiation check (mandatory)

Before export, compare alternatives in pairs (01 vs 02, 01 vs 03, 02 vs 03):

- If two alternatives share the same core silhouette logic, redesign one.
- If two alternatives tell similar semantic stories, change one dominant metaphor.
- Keep family consistency through shell and color, not by repeating inner geometry.

### Self-critique notes in README (mandatory)

For each alternative section in `README.md`, include a short 4-line block:

- `Intent:` one-line semantic goal
- `Metaphor:` dominant metaphor used
- `Why not generic:` what makes silhouette/composition distinctive
- `Balance note:` how negative space was preserved

## Typography Rules

- Label font family must be:
  - `NexaBold, "Nexa Bold"`
- Font size target: `30px`.
- Text color: `#3A7BBF`.
- Label transform must use the reference baseline: `transform="translate(45.25 145.07)"`.
- Preserve accents/diacritics in labels (example: `Crédito`, not `Credito`).
- Single-line label whenever possible.

### Long Label Handling (mandatory)

- Enforce lateral text margins: at least `16` units from each side.
- Text-safe width is `163.5` units (`195.5 - 16 - 16`).
- If label exceeds safe width, split into 2 lines using `<tspan>`.
- For 2-line labels, keep the baseline anchor and use:
  - first line at `y=0`
  - second line at `dy=26`
- Prefer semantic split (example: `Talento` / `Humano`) over arbitrary character breaks.
- Never allow label overflow outside the rounded container.

## Output Contract

For each execution, write files to:

- `output/modules/<slug-modulo>/`

Path handling rule:

- Always resolve output path relative to the current skill workspace root.
- Do not write to sibling or external workspace roots when a skill-local `output/` directory exists.

Write exactly these files:

- `mod-<slug>-alt-01-<concepto>.svg`
- `mod-<slug>-alt-02-<concepto>.svg`
- `mod-<slug>-alt-03-<concepto>.svg`
- `README.md`

`README.md` must include:

- `# Modulo: <Nombre>`
- `## Resumen`
- `## Alternativas generadas`
- `### Alt 01 - <concepto>`
- `### Alt 02 - <concepto>`
- `### Alt 03 - <concepto>`
- `## Checklist de cumplimiento`

Checklist items:

- Uses `viewBox 0 0 195.5 195.5`
- Preserves container geometry
- Uses only `#3A7BBF` and `#FFFFFF`
- Preserves icon-up/text-down hierarchy
- Uses no forbidden effects

## Workflow

1. Read module request and infer semantic focus.
2. Determine module label:
   - use provided label, or
   - propose one if missing.
3. For each alternative, define semantic intent and dominant metaphor before paths.
4. Create 3 pictogram concepts with consistent family style and distinct silhouette logic.
5. Assemble each concept into full module component.
6. Run quality gate and scoring; redesign any alternative that fails thresholds.
7. Validate constraints before writing files.
8. Write all 3 SVG files and `README.md`.

## Validation Before Completion

Before finishing, verify:

- Exactly 3 SVG files were produced.
- File names follow the required naming convention.
- Files were written to the correct skill-local output directory.
- All SVGs comply with geometry and palette rules.
- Text remains legible and separated from icon area.
- Label uses exact baseline transform and diacritics are preserved.
- Pictogram weight is visually consistent with the provided human-designed examples.
- Long labels are split to two lines when needed and keep lateral margins.
- SVG/XML structure follows `references/svg-xml-best-practices.md`.

## Prompt Examples

- "Diseña iconos de modulo para Credito, 3 alternativas."
- "Genera modulo SVG para Gestion Documental, estilo sobrio."
- "Crea modulo para riesgo operativo; si falta nombre, propon uno."
