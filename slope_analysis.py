import processing
import os
from qgis.core import QgsProject, QgsVectorLayer, QgsRasterLayer

# =====================================================================
# 📁 STANDARD FOLDER & FILE SETUP NOTES
# =====================================================================
# 1. Create a folder exactly here: /Users/vijay/Downloads/Resort_Analysis/
# 2. Add your contour shapefile and name it exactly: Contours.shp
#    - Must have a column named 'elev' formatted as Integer (whole numbers).
#    - Must be in a projected metric CRS (e.g., UTM Zone 43N).
# 3. Add your boundary polygon shapefile and name it exactly: AOI.shp
#    - Must be a Polygon/MultiPolygon.
#    - Must be in the exact same CRS as the Contours file.
# =====================================================================

# =====================================================================
# ⚙️ PROJECT CONFIGURATION (Change these numbers for different analyses)
# =====================================================================
PROJECT_FOLDER = "/Users/vijay/Downloads/Resort_Analysis/"
CONTOUR_FILE = "Contours.shp"
AOI_FILE = "AOI.shp"

SLOPE_MIN = 5               # Lower limit of slope in degrees
SLOPE_MAX = 8               # Upper limit of slope in degrees

# Minimum continuous area required. 
# Note: 1 sq.km = 1,000,000 sq.m. 1 Hectare = 10,000 sq.m.
MINIMUM_AREA_SQM = 10000    
# =====================================================================

def get_layer(output, layer_name, layer_type="vector"):
    if isinstance(output, str):
        if layer_type == "vector":
            return QgsVectorLayer(output, layer_name, "ogr")
        else:
            return QgsRasterLayer(output, layer_name)
    else:
        output.setName(layer_name)
        return output

# 1. Load Original Shapefiles
shp_path = os.path.join(PROJECT_FOLDER, CONTOUR_FILE)
aoi_path = os.path.join(PROJECT_FOLDER, AOI_FILE)

contour_layer = QgsVectorLayer(shp_path, "Site Contours", "ogr")
aoi_layer = QgsVectorLayer(aoi_path, "Site Boundary (AOI)", "ogr")

if not contour_layer.isValid() or not aoi_layer.isValid():
    print("ERROR: Failed to load layers. Please check that 'Contours.shp' and 'AOI.shp' are in the correct folder.")
else:
    QgsProject.instance().addMapLayer(contour_layer)
    QgsProject.instance().addMapLayer(aoi_layer)
    print("1. Standardized layers loaded successfully!")

    # 2. Interpolating DEM
    elev_index = contour_layer.fields().indexOf('elev')
    if elev_index == -1:
        print("ERROR: Could not find a column named 'elev' in your Contours shapefile.")
    else:
        # Uses '0' to extract vertices as points to prevent memory crashes on massive datasets
        interp_data = f"{contour_layer.id()}::~::{elev_index}::~::0::~::0"
        
        extent = contour_layer.extent()
        xmin, xmax, ymin, ymax = extent.xMinimum(), extent.xMaximum(), extent.yMinimum(), extent.yMaximum()
        extent_str = f"{xmin},{xmax},{ymin},{ymax}"

        print("2. Interpolating DEM (Extracting vertices to save memory)...")
        dem_out = processing.run("qgis:tininterpolation", {
            'INTERPOLATION_DATA': interp_data,
            'METHOD': 0, # Linear
            'EXTENT': extent_str,
            'PIXEL_SIZE': 10, # 10m resolution
            'OUTPUT': 'TEMPORARY_OUTPUT'
        })['OUTPUT']
        dem_layer = get_layer(dem_out, "Generated DEM", "raster")

        print("3. Calculating Slope...")
        slope_out = processing.run("native:slope", {
            'INPUT': dem_layer,
            'Z_FACTOR': 1,
            'OUTPUT': 'TEMPORARY_OUTPUT'
        })['OUTPUT']
        slope_layer = get_layer(slope_out, "Slope", "raster")

        print(f"4. Isolating areas (Slope > {SLOPE_MIN} and <= {SLOPE_MAX} degrees)...")
        # Uses logical_and for bulletproof GDAL range calculations
        calc_out = processing.run("gdal:rastercalculator", {
            'INPUT_A': slope_layer,
            'BAND_A': 1,
            'FORMULA': f'logical_and(A>{SLOPE_MIN}, A<={SLOPE_MAX})', 
            'NO_DATA': None,
            'RTYPE': 5, # Float32
            'EXTRA': '',
            'OUTPUT': 'TEMPORARY_OUTPUT'
        })['OUTPUT']
        calc_layer = get_layer(calc_out, f"Raster: {SLOPE_MIN}-{SLOPE_MAX} Deg", "raster")

        print("5. Converting to Polygons...")
        poly_out = processing.run("gdal:polygonize", {
            'INPUT': calc_layer,
            'BAND': 1,
            'FIELD': 'is_valid_slope',
            'EIGHT_CONNECTEDNESS': False,
            'EXTRA': '',
            'OUTPUT': 'TEMPORARY_OUTPUT'
        })['OUTPUT']
        poly_layer = get_layer(poly_out, "All Polygons", "vector")

        print("6. Extracting the target slope locations...")
        valid_out = processing.run("native:extractbyexpression", {
            'INPUT': poly_layer,
            'EXPRESSION': '"is_valid_slope" = 1',
            'OUTPUT': 'TEMPORARY_OUTPUT'
        })['OUTPUT']
        valid_layer = get_layer(valid_out, "All Valid Zones", "vector")

        print(f"7. Filtering out areas smaller than {MINIMUM_AREA_SQM} sq.meters...")
        area_filter_out = processing.run("native:extractbyexpression", {
            'INPUT': valid_layer,
            'EXPRESSION': f'$area >= {MINIMUM_AREA_SQM}',
            'OUTPUT': 'TEMPORARY_OUTPUT'
        })['OUTPUT']
        area_layer = get_layer(area_filter_out, "Area Filtered", "vector")

        print("8. Removing polygons that cross outside the AOI boundary...")
        # Predicate [6] is "Are Within", meaning the polygon must sit entirely inside the AOI polygon.
        spatial_filter_out = processing.run("native:extractbylocation", {
            'INPUT': area_layer,
            'PREDICATE': [6], 
            'INTERSECT': aoi_layer,
            'OUTPUT': 'TEMPORARY_OUTPUT'
        })['OUTPUT']
        
        # Add final result to the map with a clear, dynamic name
        final_layer_name = f"Slope {SLOPE_MIN}-{SLOPE_MAX}° (>= {MINIMUM_AREA_SQM/10000} Ha)"
        final_layer = get_layer(spatial_filter_out, final_layer_name, "vector")
        QgsProject.instance().addMapLayer(final_layer)

        print(f"Process Complete! Your final {SLOPE_MIN} to {SLOPE_MAX} degree polygons are ready.")
