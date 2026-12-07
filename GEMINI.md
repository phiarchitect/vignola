# phiarchitect/vignola — Agent Context

Digital Scriptorium Book Codex and exact 2D/3D parametric modeling repository for **Jacopo Barozzi da Vignola's** *Regola delli cinque ordini d'architettura* (Rome, 1562).

## Scope & Architecture

- **Primary Witness**: Bayerische Staatsbibliothek München (`bsb10862998`, 76 digitized scans, 31 surviving recto copperplates `0005`–`0065`, Plate XXIV physically wanting).
- **Source-First Tree (`resources/regola_1562/`)**:
  - `structure_map.json` (100% classification of all 76 folios + 7 declarative `.. collection::` containers)
  - `folios/<NNNN>.{png,rst,notes.rst,json,g1.png}`
  - `en/`, `summaries/`, `notes/`
- **Deterministic Assembler**: `src/phiarchitect/vignola/assemble.py` compiled via `publish assemble`.
- **Paired 2D & 3D Models**: `src/phiarchitect/vignola/models/{geometry_2d,solid_3d}.py` generating exact-rational `.euclid-graphic` SVGs and watertight (`unpaired == 0`) 3D Wavefront OBJ, IngeTrazo BIM/IFC, and FreeCAD `maker` specs showcased in `docsrc/studies/`.

## Strict Invariants

1. Zero `.. py_file::` blocks inside `docsrc/regola_1562/` historical folios.
2. Never raster-trace copperplates into SVG polylines — keep historical engravings as inverted dark-plate PNGs and pure geometry (entasis, volute) as mathematical `.euclid-graphic` SVGs.
3. Verify offline with `publish assemble`, `publish audit-book --strict`, `publish build`, `pytest`, and `ruff check`.
