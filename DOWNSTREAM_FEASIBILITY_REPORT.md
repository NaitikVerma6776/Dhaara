# Downstream feasibility report

**Date:** 14 December 2026  
**Decision:** **GO**, only with hydrological conditioning. Raw D8 on this elevation model is not reliable enough to use by itself.  
**What was not done:** no website, no deployment, no cloud resources, and no hand-drawn stream.

This check asks one question: if a hillside cell is selected in the Kunah Khad area near Hamirpur, does a drainage path computed from a public elevation model follow independently mapped streams and stay in the valleys? It does **not** estimate flood depth, arrival time, or safety.

---

## 1. Selected study area

**Kunah Khad, Hamirpur district, Himachal Pradesh.**

Kunah Khad is a left-bank tributary of the Beas. Published descriptions place the basin between 31°34′17″ N and 31°46′36″ N, and 76°21′59″ E and 76°40′31″ E. It is described as starting near Awah Devi and meeting the Beas near Vilikleshwar / Bilkeshwar, with a catchment of about 312 km² in a 2024 paper and about 346 km² in a 2013 morphometric study. The district site lists Kunah Khad among the streams that drain to the Beas.

The calculation uses that published rectangle plus a 0.01° margin:

| Edge | Latitude / longitude |
| --- | --- |
| South | 31.5614° N |
| North | 31.7867° N |
| West | 76.3564° E |
| East | 76.6853° E |

Hamirpur town, as mapped in OpenStreetMap, is at 31.68487° N, 76.52545° E, inside this window. The elevation model reads **766 m** at that point. The district’s own description puts the district between about 400 m and 1100 m, so 766 m is inside that range. It is not a surveyed benchmark.

Awah Devi village is mapped at 31.71201° N, 76.67421° E. The model reads **1230 m** there. A 2013 paper gives the stream origin near Awah Devi as 1132 m. The village point sits on higher ground than a channel head, so those two numbers are not the same location.

The largest computed basin in the window, after the conditioning described below, drains **302 km²**. That is the same order of magnitude as the published Kunah catchment. It is not a redraw of the published boundary.

---

## 2. Data sources and licences

### Elevation

| Item | Value |
| --- | --- |
| Dataset | Copernicus DEM GLO-30 Public, 2021 release, Cloud Optimized GeoTIFF |
| Tile | `Copernicus_DSM_COG_10_N31_00_E076_00_DEM.tif` |
| How it was obtained | HTTPS download of the public object. No bucket was created and nothing was deployed. |
| URL | https://copernicus-dem-30m.s3.eu-central-1.amazonaws.com/Copernicus_DSM_COG_10_N31_00_E076_00_DEM/Copernicus_DSM_COG_10_N31_00_E076_00_DEM.tif |
| Local file | `feasibility/data/copernicus_glo30_N31_E076.tif` (43,137,065 bytes) |
| What it is | A digital **surface** model: buildings, trees, and the ground are mixed together. It is not a bare-earth terrain model. |
| Grid | 1 arc-second. The tile is 3600 × 3600, EPSG:4326, heights in metres above the EGM2008 geoid. |
| Cell size in this window | 30.80 m north–south and 26.34 m east–west. Cells are not square. Area of one cell: 811 m². |
| Stated accuracy | Product handbook: absolute vertical accuracy better than 4 m (90% linear error); relative vertical accuracy better than 2 m on slopes of 20% or less, and better than 4 m on steeper slopes; absolute horizontal accuracy better than 6 m (90% circular error). Those are global averages. Local error can be larger, especially in forest and on steep slopes. |
| Licence | Free to use, adapt, and share under the Copernicus WorldDEM-30 terms. Modified data must carry: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The Copernicus organisations are not liable for the use, and the project is not endorsed by them. |

Handbook: https://dataspace.copernicus.eu/sites/default/files/media/files/2026-10/geo1988-copernicusdem-spe-002_producthandbook_i6.1.pdf  
Registry: https://registry.opendata.aws/copernicus-dem/

The upper-left corner of the tile is longitude 76° E, latitude 32° N. Pixel centres are half a pixel inside that corner. This reading was checked by the Hamirpur elevation above, and by the window minimum of **451.5 m**, which is close to the published confluence height of about 480 m.

### Reference streams

| Item | Value |
| --- | --- |
| Dataset | OpenStreetMap waterways, one download on 14 December 2026 |
| Query window | 31.57–31.78° N, 76.36–76.68° E |
| File | `feasibility/data/osm_kunah.json` |
| Contents | 15 ways tagged `waterway=river` and 6 tagged `waterway=stream` |
| Names | The only name tag in the extract is **Beas**. Kunah Khad is not named. The long unnamed river and stream ways are the reference lines drawn in the figures. |
| Accuracy | There is no survey accuracy. These lines are traced by volunteers, usually from imagery. A 2013 morphometric count for this basin reported 794 first-order streams. OpenStreetMap has 21 waterway ways here. It can check main rivers. It cannot check every small rill. |
| Licence | Open Database Licence (ODbL). © OpenStreetMap contributors. |

### Schools and hospitals

The same OpenStreetMap extract is the facility dataset that was actually downloaded. No official school-coordinate file was retrieved for this check.

| Tag | Count in the window |
| --- | --- |
| hospital | 27 |
| clinic | 9 |
| school | 3 |
| college | 3 |

Named examples that are real places in the extract include Dr. Radhakrishnan Government Medical College Hospital, Govt. Boys School, GSS School Tauni Devi, DAV School Tauni Devi, and NSCBM Govt. College Hamirpur. Three schools across this catchment means the education layer is incomplete. Several “hospitals” are small clinics. This layer can be plotted. It is not a census.

---

## 3. Actual elevation data used

Window after the clip: **813 rows × 1,186 columns** (964,218 cells).

| Measure | Result |
| --- | --- |
| Minimum | 451.5 m |
| Maximum | 1,300.0 m |
| Missing cells | 0 |
| Values below −1,000 (void sentinel) | 0 |
| Hamirpur town node | 765.9 m |
| Awah Devi village node | 1,229.6 m |

Strict depressions, where every neighbour is higher: **12,979 cells** (1.3%).  
Equal-height flats: **4,266 cells** (0.4%).  
Cells whose second-steepest downhill slope is within 5% of the steepest: **111,858 cells** (11.6%).

An example depression from the grid, centre 572.44 m at 76.4474° E, 31.6721° N, with neighbours:

| 573.17 | 572.51 | 573.37 |
| 575.52 | **572.44** | 573.33 |
| 587.05 | 574.92 | 572.56 |

The lowest spill out of that cell is about 0.07 m. That is elevation noise, not a lake. An example flat is a block of 504.0 m cells at 76.3638° E, 31.5835° N. Both are plotted in `feasibility/figures/06_depression_and_flat.png`.

---

## 4. How the path was calculated

### D8 in plain terms

Each cell looks at its eight neighbours. The slope to a neighbour is the drop in elevation divided by the true ground distance. Cardinal neighbours are 26.3 m or 30.8 m away. Diagonal neighbours are farther, about 40.5 m. The cell drains to the single neighbour with the steepest downward slope.

D8 is suitable here **as the direction rule**, for these reasons:

- The rule is deterministic and can be tested.
- Using real metre distances matters, because these cells are rectangles, not squares.
- After the conditioning below, the large channels follow the mapped rivers.

D8 is **not** suitable on this surface model if it is applied with no treatment of pits:

- A one-cell dip stops the path. All 16 hillslope tests did that.
- Flow cannot split. Where two downhill slopes are almost equal (11.6% of cells), the whole cell is sent one way.
- The surface includes tree crowns and roofs, so a path can be pushed off the ground channel.

### Two runs

**Unfilled D8.** Steepest descent on the Copernicus heights. A cell with no lower neighbour stops. Nothing was filled and nothing was drawn toward a stream.

**Conditioned D8.** A priority-flood pass raises cells that cannot drain to the edge of the window. If a cell is below the spill already reached, it is lifted to 1 mm above that spill. Cells that are already higher keep their measured height. D8 is then run on that surface. Of 964,218 cells, **45,553 (4.7%)** were raised. Among those, the median lift is **1.46 m**, the 95th percentile is **18.1 m**, and the maximum is **62.4 m**. The 1 mm step exists so a filled flat still has a downhill neighbour. It is not a surveyed channel.

Direction is stored as an index into the eight neighbours. A northward step has row offset −1, so it must not be confused with “no neighbour.”

Code and numeric outputs:

- `feasibility/analyze_drainage.py`
- `feasibility/analyze_conditioned.py`
- `feasibility/data/metrics.json`
- `feasibility/data/metrics_conditioned.json`
- `feasibility/data/conditioned_longest_trace.json`

---

## 5. Calculated drainage path

Sixteen starts were chosen without looking at the result. For each OpenStreetMap river or stream vertex in a spread sample, the highest real cell 250–700 m away, and at least 20 m higher, was used as the hillside start.

### Unfilled D8

| Result | Value |
| --- | --- |
| Traces | 16 |
| Traces that end in a pit or flat | 16 of 16 |
| Median length | the median case is **3 cells** |
| Median distance from the downstream half of the trace to an OSM waterway | 208 m |
| Best / worst of those medians | 15 m / 721 m |
| Cells with at least 5 km² upstream | 15 |
| Distance of those 15 cells to OSM | median **17 m**, all of them within 60 m |

The few cells that do manage to gather 5 km² sit on the mapped rivers. The hillside paths do not reach those rivers. The median trace drops from 806 m to 789 m and stops. Figure `02_accumulation_vs_osm.png` is this broken network. Figure `03_trace_facilities.png` shows that short trace.

### Conditioned D8

| Result | Value |
| --- | --- |
| Largest upstream area | **302 km²** |
| Median trace length | 297 cells (several kilometres) |
| Longest trace | 1,453 cells, from 966 m at 76.6049° E, 31.6982° N down to **451.5 m**, the lowest cell in the window |
| Median distance, downstream half of each trace, to OSM | **27 m** |
| Best / worst of those 16 medians | **15 m / 78 m** |
| Share of interior steps with both cross-slope neighbours higher (median trace set) | 82% |
| Longest trace, same valley test | 80% |
| Longest trace, downstream-half distance to OSM | 38 m |
| Median trace, largest uphill step on the original heights | 1.4 m, and no step steeper than 2 m uphill |
| Longest trace, largest single uphill step on the original heights | 15.0 m, in 99 steps that rise more than 2 m |

The uphill steps are the filled pits, measured on the original surface. They are real. A typical tested path barely climbs. The longest path does climb by up to one cell of about 15 m while crossing pits. That is not a path over a ridge: 80% of its interior steps still have higher ground on both sides, and the downstream half stays about 38 m from a mapped waterway.

The cell-by-cell coordinates of the longest path are in `feasibility/data/conditioned_longest_trace.json`. They are the centres of the cells the algorithm visited.

At the first cell of that long path, the eight slopes on the conditioned surface are led by the south neighbour (drop 11.0 m, slope 0.36). The southwest neighbour is next (drop 9.5 m, slope 0.24). That cell is not a tie. Elsewhere, 11.6% of cells are close enough that a small height error could flip the tributary.

---

## 6. Comparison with reference streams

Distance is from the cell centre to the nearest OpenStreetMap waterway segment, in metres.

### Conditioned network

| Upstream area | Cells | Median distance | Within 60 m | Within 150 m | 90th percentile |
| --- | ---: | ---: | ---: | ---: | ---: |
| ≥ 50 km² | 1,890 | **29 m** | 77% | **92%** | 123 m |
| ≥ 20 km² | 3,546 | **31 m** | 71% | 82% | 1.8 km |
| ≥ 5 km² | 6,935 | **52 m** | 53% | 60% | 3.1 km |
| ≥ 1 km² | 17,811 | 753 m | 27% | 32% | 3.3 km |

The main stems, the cells draining 50 km² or more, follow the mapped rivers to about one cell. A 30 m model cannot do better than that in a systematic way, and the horizontal specification of the elevation model is already 6 m at 90% confidence before any tracing error.

The long tail at 5 km² and 1 km² is expected. OpenStreetMap in this window does not contain the hundreds of small streams counted in the morphometric paper. A computed rill with no orange line beside it is unvalidated, not proof that the rill is wrong, and not proof that it is right.

Figure `07_conditioned_accumulation.png` shows the conditioned network (blue, upstream area at least 0.5 km²) against the OSM lines (orange). The blue lines fill the same valleys as the orange lines and add many smaller branches the map does not have.

Figure `08_conditioned_trace.png` is the 1,453-cell hillside path on the hillshade. It follows a valley west into the main channel and continues to the low northwest corner of the window, beside the mapped river.

### Facilities and that same path

None of the 42 mapped schools, colleges, hospitals, or clinics lies within 150 m of this particular path. The nearest is Gouri Eye Care Centre at about 200 m. GSS School, Tauni Devi is about 1.7 km away. Town facilities sit on roads and ridges, not in the channel. The drainage line can be drawn. “Which schools are on it” depends on a buffer and on a facility list that, in OpenStreetMap, is missing most schools.

---

## 7. Maps and other figures

All of these are plots of the downloaded elevation model and the downloaded OpenStreetMap lines. The orange, blue, and brown lines in the conditioned figures are the computed cells or the OSM geometries, not a stream traced with a mouse.

| File | What it shows |
| --- | --- |
| `feasibility/figures/01_hillshade_osm_streams.png` | Hillshade of the Copernicus window and the OSM waterways |
| `feasibility/figures/02_accumulation_vs_osm.png` | Unfilled D8. The network does not connect. |
| `feasibility/figures/03_trace_facilities.png` | Unfilled median trace, which dies in a few cells, plus OSM facilities |
| `feasibility/figures/04_trace_profile.png` | Elevation along that short unfilled trace |
| `feasibility/figures/06_depression_and_flat.png` | A real pit and a real flat from the grid |
| `feasibility/figures/07_conditioned_accumulation.png` | Conditioned upstream area against OSM |
| `feasibility/figures/08_conditioned_trace.png` | Long conditioned hillside path on the hillshade |
| `feasibility/figures/09_conditioned_ridge.png` | Two nearby starts that drain apart |

---

## 8. Difficult cases

| Case | What the data did |
| --- | --- |
| Flat land | 4,266 cells have a neighbour at the same height and none lower. Unfilled D8 stops there. The 504.0 m block is an example. Conditioning imposes a 1 mm slope so those cells can drain. |
| Depressions | 12,979 cells are lower than all eight neighbours. The sample pit is only 0.07 m below its lowest neighbour. Unfilled D8 stops in every hillslope test. Conditioning raises 4.7% of cells, usually by about 1.5 m, and in one cell by 62 m. |
| Missing elevation | The real window has no missing cells. On a **copy**, a 12 × 12 block of the conditioned surface was set to missing across the long path. The path stopped at step 721 instead of continuing to step 1,453. The algorithm does not invent heights across a hole. |
| Several downhill directions | 11.6% of cells have a second slope within 5% of the steepest. D8 sends all of the flow to one neighbour. At the start of the long path the choice is clear (south, slope 0.36, against 0.24). On a near-tie, a few metres of surface-model error can change which tributary is chosen. |
| Two points separated by a ridge | Two real cells 708 m apart, at 974 m and 969 m, have ground between them that reaches 1,004 m. Their conditioned paths end **37 km** apart, in different valleys. Figure 09. |

The ridge test is the check that the path is not crossing the divide. The valley test (both banks higher on about 80% of the long path) is the check that, once in a channel, the path stays in the bottom rather than climbing the side.

---

## 9. Problems and limitations

- This is a surface model at 30 m. It does not see a culvert, a wall, a road camber, or a channel narrower than a cell.
- Conditioning can lift a cell by tens of metres. The maximum in this window is 62 m. Those cells should be marked in the website. They are not ordinary downhill steps.
- OpenStreetMap confirms the large channels and does not confirm the small ones.
- Kunah Khad itself is unnamed in the extract. The comparison is to geometry, not to a name match.
- The facility layer is too thin for a claim about “schools in the drainage.” Three schools and three colleges are mapped in the whole window.
- Nothing here is a flood forecast, a warning, or a statement that a building is safe or unsafe.
- The 302 km² figure is the largest area that drains to one cell inside this rectangle. It is not an official catchment area.

---

## 10. Decision

**GO.**

The calculated paths are consistent enough with the real drainage to build the website, if the implementation follows the run that actually matched the rivers:

1. Use D8 with distances in metres, on a priority-flood conditioned surface, not on the raw heights. Raw D8 stopped every hillside test in a pit. The 15 cells that reached 5 km² without filling were on the mapped rivers, but the hillside paths never got there.
2. Treat agreement as established for channels with tens of square kilometres upstream: median distance about 30 m, and 92% of the ≥ 50 km² cells within 150 m of an OpenStreetMap waterway. Sixteen hillside paths had downstream-half medians between 15 m and 78 m.
3. Do not present a small tributary as confirmed. The map does not contain those streams.
4. Show schools and hospitals as OpenStreetMap points, with the counts above, not as a complete list.
5. Keep the wording to drainage geometry. No flood depth, no warning, no safety label.
6. Show the filled cells. A path that climbs 15 m on the original surface is crossing a pit, and the user should be able to see that.

**NO-GO** would have been the right call if the website were going to use unfilled steepest descent, or if the conditioned main stem had missed the mapped rivers by hundreds of metres. That is not what the corrected calculation did.

---

## Sources

- District Hamirpur, river system: https://hphamirpur.nic.in/about-district/
- Sharma and Banyal, 2024, Kunah stream extent and confluence sites: https://environmentandecology.com/wp-content/uploads/2024/05/MS3-Insight-into-aquatic-potential-of-Kunah-stream.pdf
- Kumar, 2013, morphometry of Kunah Khad, including the first-order stream count: http://iosrjournals.org/iosr-jhss/papers/Vol6-issue3/A0630109.pdf
- Copernicus DEM product handbook (accuracy table): https://dataspace.copernicus.eu/sites/default/files/media/files/2026-10/geo1988-copernicusdem-spe-002_producthandbook_i6.1.pdf
- Copernicus DEM on AWS Open Data: https://registry.opendata.aws/copernicus-dem/
- Copernicus WorldDEM-30 licence: https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM/resources/license/License-COPDEM-30.pdf
- OpenStreetMap copyright and ODbL: https://www.openstreetmap.org/copyright
