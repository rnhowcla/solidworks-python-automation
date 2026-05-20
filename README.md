# SolidWorks Python Automation

Python-driven SolidWorks automation via COM API — part modeling, assembly, drawing, and export, all scripted.

## Overview

This library wraps the SolidWorks COM API into clean, Pythonic interfaces. Instead of VBA macros or clicking through menus, you write Python scripts that drive SolidWorks programmatically.

**Built for:** mechanical engineers, CAD automation engineers, and anyone who needs to generate, modify, or export SolidWorks models in bulk.

## Features

- **Part Modeling** — sketch (lines, circles, arcs, splines, polygons), extrude (blind/through/midplane/up-to-surface), revolve, sweep, loft, fillet, chamfer, shell, draft, hole wizard, pattern, mirror, reference geometry
- **Assembly** — component insertion, mate management (coincident, concentric, distance, angle, tangent, etc.), sub-assembly support
- **Drawing** — sheet setup, view creation, dimension insertion, annotation
- **Export** — STEP, IGES, STL, DXF, DWG, PDF, eDrawings, image (BMP/PNG)
- **Utilities** — COM connection management, early/late binding, selection helpers, plane alias handling (Chinese/English)
- **Configuration** — dimension-driven rebuild, configuration management, custom properties
- **Logging** — structured logging with SolidWorks process lifecycle tracking

## Quick Start

```python
import sw_utils
import sw_part

# Connect to running SolidWorks instance
app = sw_utils.connect()

# Create a new part
part = sw_part.new_part(app)

# Sketch and extrude
with sw_part.Sketch(part, "Front Plane") as sk:
    sk.rectangle(0, 0, 0, 100, 80, 0)

sw_part.extrude(part, depth=50)

# Save
part.SaveAs(r"C:\model.SLDPRT")
```

## Project Structure

```
solidworks-python-automation/
├── sw_part.py          # Part modeling (sketch, features, bodies)
├── sw_assembly.py      # Assembly management
├── sw_drawing.py       # Drawing automation
├── sw_export.py        # Export (STEP, STL, PDF, DXF, image, etc.)
├── sw_config.py        # Configuration management
├── sw_constants.py     # SolidWorks API constants
├── sw_utils.py         # Utilities (COM, selection, helpers)
├── sw_properties.py    # Custom properties
├── sw_logger.py        # Logging module
├── _案例库/            # Case library (Chinese documentation)
│   ├── 20260519_涡轮轴         # Turbo shaft case
│   ├── 20260519_手机建模       # Phone modeling case
│   ├── 20260519_拉伸切除       # Extrude cut case
│   ├── 20260519_模型圆角       # Fillet case
│   └── 20260519_国17-3         # National standard case
├── test_*.py           # Test/demo scripts
└── output/             # Generated files (gitignored)
```

## Requirements

- Windows 10/11
- SolidWorks 2018 or later (with API support)
- Python 3.9+
- `pywin32` (`pip install pywin32`)

## Installation

```bash
git clone https://github.com/rnhowcla/solidworks-python-automation.git
cd solidworks-python-automation
pip install pywin32
```

## License

MIT
