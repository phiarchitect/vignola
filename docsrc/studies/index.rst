:navigation: header
:order: 10
:nav_title: Studies
:breadcrumb_title: Studies
:title: 2D & 3D Component Studies
:excerpt: All Five Classical Orders of Vignola (Tuscan, Doric, Ionic, Corinthian, Composite) modeled across 45 individually watertight 3D architectural components with interactive WebGL2 explorer and exact 2D entasis/volute constructions.
:featured_image: /_static/images/vignola_five_orders_3d.png
:card_image: /_static/images/vignola_five_orders_3d.png

===========================================
Five Classical Orders — 3D & 2D CAD Studies
===========================================

.. rubric:: All 5 Orders · 45 Individually Watertight 3D Components · Interactive WebGL2 Explorer

Following Digital Scriptorium content/code separation, executable Python geometry and 3D CAD models live outside the 1562 copperplate folios in ``src/phiarchitect/vignola/models/`` and are explored interactively here.

Every one of Vignola's **Five Orders** (*Tuscan, Doric, Ionic, Corinthian, Composite*) is modeled in **full component-level 3D** across **9 distinct watertight classical members** (**45 closed 2-manifold solids** total, 31,892 triangles): *Pedestal Base, Pedestal Dado, Pedestal Cornice, Column Base, Fluted Entasis Shaft, Sculpted Capital, Architrave, Frieze,* and *Cornice*.

Interactive 3D Five-Order Studio (WebGL2)
-----------------------------------------

Orbit, zoom, drag the **Explode Components** slider, filter by individual order, switch shading modes (*Travertine / Parts / Clay / Wire*), or click any classical member in the right panel to isolate and inspect it in 3D:

.. raw:: html

   <div class="vignola-3d-viewer" data-order="all" data-scene="../_static/models/vignola_five_orders_webgl.json"></div>

3D Architectural Lineup & Capital Comparison
--------------------------------------------

.. figure:: /_static/images/vignola_five_orders_3d.png
   :alt: All Five Vignola Classical Orders Modeled in Component 3D
   :align: center

   **All Five Orders at Equal Module (M = 300 mm)** rendered directly from the 45 watertight 3D component solids.

.. figure:: /_static/images/vignola_capitals_3d_compare.png
   :alt: 3D Close-Up Comparison of Vignola's Five Capitals and Entablatures
   :align: center

   **3D Capital & Entablature Comparison** — Tuscan ovolo, Doric annulets/triglyphs/mutules, Ionic Plate XX volutes/dentils, Corinthian 16 curved acanthus leaves/concave abacus/modillions, and Composite diagonal volutes/double consoles.

Dedicated Per-Order 3D Component Studies
----------------------------------------

Open any order below for its dedicated interactive 3D explorer, exploded 9-component architectural plate, exact dimensional schedule, and standalone per-component ``.obj`` downloads:

.. collection::
   :sort: order
   :layout: cards

Five-Order Exact Modular & 3D Manifold Summary
----------------------------------------------

.. list-table:: Vignola (1562) Exact Modular Ratios & 3D Manifold Certification (``M`` = Lower Shaft Radius)
   :header-rows: 1
   :widths: 20 8 10 10 10 10 22 10

   * - Order (3D Study)
     - Parts/M
     - Pedestal
     - Column
     - Entablature
     - Total
     - Watertight 3D
     - Full OBJ
   * - :doc:`Tuscan Order <tuscan/index>` (Plates IV–VIII)
     - 12
     - ``4 2/3 M``
     - ``14 M``
     - ``3 1/2 M``
     - ``22 1/6 M``
     - 9 parts · 2,588 tris (``0`` open)
     - `OBJ <../_static/models/vignola_tuscan.obj>`_
   * - :doc:`Doric Order <doric/index>` (Plates IX–XIV)
     - 12
     - ``5 1/3 M``
     - ``16 M``
     - ``4 M``
     - ``25 1/3 M``
     - 9 parts · 5,868 tris (``0`` open)
     - `OBJ <../_static/models/vignola_doric.obj>`_
   * - :doc:`Ionic Order <ionic/index>` (Plates XV–XX)
     - 18
     - ``6 M``
     - ``18 M``
     - ``4 1/2 M``
     - ``28 1/2 M``
     - 9 parts · 7,796 tris (``0`` open)
     - `OBJ <../_static/models/vignola_ionic.obj>`_
   * - :doc:`Corinthian Order <corinthian/index>` (Plates XXI–XXVI)
     - 18
     - ``7 M``
     - ``20 M``
     - ``5 M``
     - ``32 M``
     - 9 parts · 8,012 tris (``0`` open)
     - `OBJ <../_static/models/vignola_corinthian.obj>`_
   * - :doc:`Composite Order <composite/index>` (Plates XXVII–XXXII)
     - 18
     - ``7 M``
     - ``20 M``
     - ``5 M``
     - ``32 M``
     - 9 parts · 7,628 tris (``0`` open)
     - `OBJ <../_static/models/vignola_composite.obj>`_

2D Exact-Rational Construction Studies
--------------------------------------

.. figure:: /_static/images/vignola_entasis_corinthian.svg
   :alt: Vignola Plate XXXI Entasis Construction (Corinthian Order)
   :align: center

   **Plate XXXI — Entasis Construction**: lower one-third cylindrical shaft (``R = 1M``) and upper two-thirds smooth rational diminution to ``R = 5/6 M`` (also generated for all five orders on their individual study pages).

.. figure:: /_static/images/vignola_ionic_volute.svg
   :alt: Vignola Plate XX Twelve-Center Ionic Volute Spiral Construction
   :align: center

   **Plate XX — Twelve-Center Ionic Volute Spiral**: three-revolution compass spiral swept from Vignola's twelve quarter-circle eye centers (``IONIC_VOLUTE_CENTERS``).

IngeTrazo BIM & FreeCAD ``maker`` Integration
---------------------------------------------

Every order and individual component compiles deterministically via ``build_order_components_3d(order_slug, module_mm)`` and ``build_order_mesh_3d(order_slug, module_mm)`` into closed 2-manifold solids verified by ``verify_watertight(mesh) == (0, 0)``, exporting:

- **45 Individual Component ``.obj`` Files + 5 Full-Order ``.obj``/``.mtl`` Assemblies** under ``docsrc/_static/models/``
- **Native IngeTrazo 3D Project (All 5 Orders · 45 Components)**: `vignola_five_orders.igz <../_static/models/vignola_five_orders.igz>`_ (generated by ``ingetrazo_3d/build_vignola_ingetrazo.py``) & BIM/IFC descriptors (``IfcFooting``, ``IfcColumn``, ``IfcBeam``)
- **FreeCAD ``maker``** exact millimeter revolve & elevation specs for ``phi-WORKS/maker``.
