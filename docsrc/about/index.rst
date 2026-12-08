:navigation: header
:order: 20
:nav_title: About

=====
About
=====

.. rubric:: Extracting Historical Semantic Knowledge & Repurposing It for Exact Symbolic Reasoning

About This Edition
------------------

Jacopo Barozzi da Vignola • Canon of the Five Orders of Architecture (1562) • semantic digital archive

Digital Edition of *Canon of the Five Orders of Architecture* (Jacopo Barozzi da Vignola), structured under :doc:`/regola_1562/index` with 2D/3D parametric studies in :doc:`/studies/index` and scholarly apparatus in :doc:`/persons`, :doc:`/sources/index`, and :doc:`/bibliography`.


Sources, Provenance & Repository Architecture
---------------------------------------------

- **Python Package**: ``src/phiarchitect/vignola/`` (Python 3.13)
- **Digital Edition Track**: ``docsrc/regola_1562/`` (``:layout: book``)
- **Edition Structure Map**: ``resources/regola_1562/structure_map.json``
- **Archival PDFs & Folios**: ``resources/regola_1562/pdfs/`` (parsed via ``publish folio-ingest``)
- **Scholarly Apparatus**: ``resources/persons.json``, ``resources/citations.json``, ``resources/glossary.json``
- **Automated Verification**: ``tests/`` (``pytest`` + ``ruff``) and ``docsrc/`` (``publish build``)
