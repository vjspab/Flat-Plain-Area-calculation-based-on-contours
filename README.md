# Slope Analysis Script for QGIS

This repository contains a Python script designed to be run within the QGIS Python Console. It automates the process of analyzing terrain slopes, identifying areas within a specific slope range and minimum area size.

## Prerequisites

*   **QGIS:** This script is designed for QGIS (Quantum GIS). Ensure you have QGIS installed.
*   **Data:**
    *   **Contours:** A shapefile named `Contours.shp` containing contour lines.
        *   Must have an attribute column named `elev` (Integer).
        *   Must be in a projected metric CRS (e.g., UTM).
    *   **AOI (Area of Interest):** A shapefile named `AOI.shp` defining the boundary.
        *   Must be a Polygon/MultiPolygon.
        *   Must use the same CRS as the Contours file.

## Setup

1.  **Directory Structure:**
    The script is configured to look for files in a specific directory by default:
    `/Users/vijay/Downloads/Resort_Analysis/`

    *   Create this folder (or update the script with your own path).
    *   Place `Contours.shp` (and associated files like .shx, .dbf, etc.) in this folder.
    *   Place `AOI.shp` (and associated files) in this folder.

## Usage

1.  Open QGIS.
2.  Open the Python Console (**Plugins** > **Python Console** or `Ctrl+Alt+P`).
3.  Open the Editor (click the "Show Editor" icon in the Python Console).
4.  Open `slope_analysis.py` in the editor or copy-paste the content of `slope_analysis.py` into the editor.
5.  **Configuration:**
    At the top of the script, you can adjust the following parameters:
    ```python
    PROJECT_FOLDER = "/Users/vijay/Downloads/Resort_Analysis/"
    CONTOUR_FILE = "Contours.shp"
    AOI_FILE = "AOI.shp"

    SLOPE_MIN = 5               # Lower limit of slope in degrees
    SLOPE_MAX = 8               # Upper limit of slope in degrees
    MINIMUM_AREA_SQM = 10000    # Minimum continuous area in square meters
    ```
6.  **Run:** Click the "Run Script" button.

## Output

The script will generate several temporary layers during processing. The final output layer will be added to the QGIS map with a name indicating the parameters used, for example:
`Slope 5-8° (>= 1.0 Ha)`
