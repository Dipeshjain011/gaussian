# DIP Studio — Digital Image Processing Laboratory

A PySide6 desktop application combining a focused Gaussian blur restoration research module with an extensible set of independent traditional DIP workspaces.

## Run on Windows

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

## Current application

The dark searchable navigation tree contains the dashboard; Gaussian Blur Restoration; Restoration Comparison; Frequency Analysis; Experiments & Results; Export Results; and separate feature pages grouped into DIP categories. Toolkit pages load an image, expose operation-specific controls where available, show input and output previews, and report processing time. Operations without a verified processing handler are identified as pending in [FEATURE_INVENTORY.md](FEATURE_INVENTORY.md).

The existing Gaussian research workflow, worker threads, metrics, experiment pages, and export pages remain available. Its controlled mode uses a consistent finite Gaussian PSF and periodic FFT convolution. Reference metrics are shown only when a known original is available.

## Architecture

- `app/feature_registry.py`: central category and feature catalog.
- `app/dip_page.py`: reusable independent feature workspace.
- `image_processing/dip_operations.py`: toolkit image processing functions, separate from the GUI.
- `app/`, `workers/`, `evaluation/`, `experiments/`, `visualization/`, and `utils/`: research app components.

## Feature inventory and limitations

See [FEATURE_INVENTORY.md](FEATURE_INVENTORY.md) for the source-to-feature mapping, what is implemented, and pending toolkit work. The additionally named `dip2-*`, `dip28.py`–`dip31.py`, `eight.py`, `elven.py`, `hist.py`, `i.py`–`iiiiiii.py` scripts were not present in the supplied project directory and therefore could not be inspected or mapped.

## Dependencies

Install dependencies with `python -m pip install -r requirements.txt`. The project uses PySide6, OpenCV, NumPy, Matplotlib, scikit-image, and pandas.
