# 🌍 Dhaara (धारा)

### See where the water goes.

**Understanding natural water flow across the mountains of Himachal Pradesh.**

## Why Dhaara?

Himachal Pradesh is known for its beautiful mountains, rivers, and valleys. But living in a mountainous region also means facing serious environmental challenges.

Heavy rainfall, landslides, flash floods, and changing weather conditions can affect roads, homes, schools, hospitals, and entire communities.

Being from Himachal Pradesh, I wanted to explore a simple but important question:

**When heavy rain falls on a mountain, where does the water go, and which places are connected to its natural flow?**

Understanding natural drainage patterns can be useful for local communities and disaster management teams. It can help identify drainage-connected places that may deserve closer attention during environmental assessment and preparedness planning.

Ordinary maps show where places are, but they do not explain how those places are connected through natural drainage systems.

That is why I built **Dhaara**.

## What is Dhaara?

Dhaara is a geospatial drainage exploration tool initially focused on the Kunah Khad region near Hamirpur, Himachal Pradesh.

It uses real elevation data to calculate downhill drainage paths across the terrain.

Users can select a location on the map and explore its calculated drainage path. Dhaara also identifies mapped schools, colleges, hospitals, and clinics whose own drainage paths connect to the selected route.

The important difference is that Dhaara looks beyond geographical distance.

Two places may appear close on an ordinary map but drain in completely different directions because of the surrounding hills and valleys. Dhaara helps make these natural drainage connections visible.

The goal is to support environmental awareness and provide useful geographical information for further investigation and disaster-preparedness planning.

## How does it work?

1. **Explore the map:** Open Dhaara and select a location within the study area.
2. **Terrain analysis:** The application uses precomputed elevation and drainage data.
3. **Flow direction:** The D8 algorithm determines the downhill direction of each terrain cell.
4. **Drainage tracing:** Dhaara follows the calculated directions to display the selected location's drainage path.
5. **Facility connectivity:** The application compares mapped facilities' drainage paths with the selected route.
6. **Visualisation:** Explore the drainage line, elevation profile, connected facilities, and mapped waterways.

A facility is considered connected only when its calculated drainage path meets the selected drainage path. Simple geographical proximity is not enough.

## The technology behind it

Dhaara uses the D8 flow-direction algorithm to calculate downhill movement across a terrain grid.

For each terrain cell, the algorithm examines its eight neighbouring cells and selects the neighbour with the steepest downhill slope.

The direction can be represented as:

$$
k^* = \arg\max_{j \in N(i)}
\left(\frac{z_i-z_j}{d_{ij}}\right)
$$

Where:

- \(i\) is the current terrain cell.
- \(N(i)\) represents its eight neighbours.
- \(z_i\) and \(z_j\) are their conditioned elevations.
- \(d_{ij}\) is the distance between the cells.
- \(k^*\) is the selected downhill direction.

Only lower neighbouring cells are considered.

The terrain is also processed using the Priority-Flood algorithm to handle enclosed depressions that could interrupt drainage calculations.

The resulting flow-direction and accumulation grids are precomputed, so users can explore drainage paths without processing the entire terrain again after every click.

## Main features

- Interactive map focused on the Kunah Khad region.
- Terrain-based downhill drainage tracing.
- Elevation profile showing the height change along a path.
- Drainage path length and start/end elevations.
- Mapped schools, colleges, hospitals, and clinics.
- Identification of facilities whose drainage paths connect to the selected route.
- Facility-specific drainage path visualisation.
- Mapped waterway matching where the available data meets the model's criteria.
- Raised-terrain visualisation to explain terrain conditioning.
- Interactive map with zooming and location selection.

## Technology stack

| Technology | Purpose |
|---|---|
| Python | Terrain processing and hydrological calculations |
| NumPy | Elevation and drainage grid processing |
| FastAPI | Backend API |
| React | Frontend application |
| TypeScript | Frontend development |
| Leaflet | Interactive mapping |
| Vite | Frontend development and build |
| Copernicus DEM | Elevation data |
| OpenStreetMap | Mapped facilities, waterways, and map data |
| Docker | Running the application and backend together |

## Data sources

### Elevation data

Dhaara uses Copernicus WorldDEM-30 elevation data for the study region. The grid has approximately 30-metre resolution.

The elevation model represents the terrain surface, including features such as vegetation and buildings.

**Data credit:**

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved.

Copernicus organisations are not liable for this use and do not endorse this project.

### OpenStreetMap

Mapped facilities, waterways, and background map information come from OpenStreetMap.

© OpenStreetMap contributors. Data is available under the Open Database License (ODbL).

The saved OpenStreetMap extract was collected on 14 December 2026. Mapped names and locations have not been independently verified.

## Important limitations

Dhaara is an exploratory drainage-screening tool. It is not a flood forecasting system, landslide prediction system, official warning service, evacuation plan, or safety assessment.

Please keep the following limitations in mind:

- A calculated drainage path does not predict where flooding will occur.
- The elevation grid has approximately 30-metre resolution and is not a detailed ground survey.
- Actual water movement depends on rainfall intensity, soil conditions, land cover, drainage infrastructure, and other factors.
- Some low-lying terrain cells are raised during model conditioning so drainage calculations can continue. These are model adjustments, not observed changes to the real landscape.
- The dashed study boundary marks the edge of the available model area. Reaching it does not mean the water has reached a real river outlet.
- A mapped waterway match is not a surveyed point where water enters a river.
- OpenStreetMap data is incomplete. The absence of a mapped stream does not mean that no stream exists.
- Facilities are based on available map data and have not been independently verified.
- A drainage connection does not mean that a facility will flood or is unsafe.

Further validation with local hydrological observations and domain experts is needed before using Dhaara for real-world safety decisions.

## How to run Dhaara locally

### Requirements

- Python 3.12 or newer.
- Node.js 20.19 or later, or Node.js 22.12 or later.

### Install dependencies

From the project root:

```bash
python -m pip install -r requirements.txt
cd web
npm install
```

### Start the backend

Open a terminal in the project root:

```bash
python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```

### Start the frontend

Open another terminal:

```bash
cd web
npm run dev
```

### Try a sample location

Select this location on the map:

**31.69819° N, 76.60486° E**

It is a sample hillside location within the study area.

## Try Dhaara

- **Live Demo:** https://dhaara-jxzr.onrender.com/
- **GitHub Repository:** https://github.com/NaitikVerma6776/Dhaara

## Credits and licences

The application code is released under the MIT License. Copyright 2026 Naitik Verma. See the `LICENSE` file.

OpenStreetMap data remains under the Open Database License (ODbL), including the saved facility and waterway data.

Copernicus elevation data retains its own applicable terms and attribution requirements. The MIT License for the application code does not change the licences or terms of external datasets.

## What's next?

Dhaara currently focuses on a limited study region near Hamirpur.

The long-term vision is to expand its coverage across more regions of Himachal Pradesh and eventually other mountainous areas.

Possible future improvements include:

- Expanding terrain coverage.
- Adding better-verified stream and facility datasets.
- Improving validation with local hydrological observations.
- Incorporating additional environmental information.
- Working with disaster management experts to evaluate its usefulness for preparedness planning.

**Dhaara started with one question: When it rains in the mountains, where does the water go?**

The aim is to make those natural drainage connections easier to explore and understand.
