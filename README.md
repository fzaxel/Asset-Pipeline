Asset Pipeline
====================

Overview
--------
Asset Pipeline is a Blender add-on that provides helpers for streamlining (PBR) asset workflows, including scene/collection setup, asset linking, material setup, and batch import/export utilities. Notably, this is a very personalized addon, created to make my static asset workflow more efficient. This addon builds on a previous addon asset pipeline addon with the aim to further streamline my creation process and fix fundamental issues with the previous approach.

Features
--------
- Collection and object linking: link donor objects/collections into target objects or collections while preserving modifier behavior.
- Mesh / curve / empty linking with modifier transfer rules (apply / carry / ignore).
- Bake layer workflow: create and manage high/low bake sub-collections, distribute and export bake assets (FBX).
- Asset stage tools: shared UV map management, UV creation, and bake-tag overrides.
- Material & PBR helpers: create Principled-based PBR node groups, auto-load matching texture sets, and batch assign PBR shaders.
- Batch import utilities: import FBX/OBJ and textures from folders with optional recursive search and prefix filtering.
- Utility operators: origin-to-bounding-box, unify dimensions, auto-smooth, modifier multi-edit, boolean visibility/solver toggles, and other scene helpers.
- Safe-state stack: snapshot object geometry + modifiers, spawn or restore saved states for non-destructive iteration.
- UI integration: panels and menus for Workflow, Utility, and Asset tools placed in the 3D View UI for quick access.
- Lightweight export helpers: duplicate-real, temporary instancing handling, and export presets for low/high asset exports.

Requirements
-----------
- Blender 3.0

Installation
------------
Manual (recommended for development):
1. Copy the `AssetPipeline` folder into Blender's addons directory or keep it in a development folder and install from the zip.
2. In Blender: Edit → Preferences → Add-ons → Install... → select the ZIP file (if zipped) or enable the add-on from the list.


License
-------
This project is licensed under the MIT License - see the `LICENSE` file for details.

