=======================================================
Jacopo Barozzi da Vignola — Five Orders of Architecture
=======================================================

A **Digital Scriptorium Book Codex** and paired **2D/3D parametric modeling archive** for Jacopo Barozzi da Vignola's *Regola delli cinque ordini d'architettura* (Rome, 1562 · BSB München ``bsb10862998``).

Highlights
----------

- **Complete 31-Plate Witness**: Every surviving copperplate (Plates I–XXIII, XXV–XXXII; Plate XXIV lacuna documented) captured as crisp inverted white-on-black ``archival-plate`` scans paired with synchronized Italian/Latin, English, Summary, and Critical Notes tracks.
- **Exact 2D Rational Models**: ``fractions.Fraction`` modular proportions for all five orders, Plate XX 12-center Ionic volute spiral, and Plate XXXI entasis construction exported as theme-safe ``.euclid-graphic`` SVGs.
- **Watertight 3D Parametric Solids**: Closed 2-manifold 3D column/pedestal/entablature meshes (verified ``unpaired == 0``) exporting Wavefront ``.obj``, **IngeTrazo** BIM/IFC descriptors, and **FreeCAD ``maker``** profiles.

Quick Commands
--------------

.. code-block:: bash

   publish assemble --repo . --json
   publish audit-book --repo . --strict --json
   publish build --repo . --jobs 4 --json
   pytest tests
   ruff check src tests
