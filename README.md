# Dhaara (धारा)

See where the water goes.

## What is Dhaara?

Dhaara is a simple map of Kunah Khad, near Hamirpur in Himachal Pradesh.

Click a place on a hill. The map draws the path water would take downhill. It also shows schools, colleges, hospitals, and clinics that share that path.

Dhaara only helps you look at drainage. It does not predict floods. It does not send warnings. It does not say if a place is safe.

## Why did we build it?

Two places can look close on a map and still send water different ways. A building near a line on the screen may not be on that path. Dhaara shows the downhill path, and which mapped places meet it.

## How does it work?

1. Open the app. Press **Explore Dhaara**. The page does not reload.
2. Tap inside the dashed box on the map.
3. The app draws the saved downhill path.
4. You see the path, the drop in height, and a simple height chart. The map stays still.
5. Places on the same path are marked. A stream may be marked too, when the path stays close to a mapped line.

## Main features

- A welcome page with the name Dhaara (धारा)
- A full-screen map you can zoom
- A map key, and a button to show raised ground
- The length of the path, the start height, the end height, and a height chart
- Schools, colleges, hospitals, and clinics from the map data
- A place counts as connected only when its own downhill path meets yours
- An About button that goes back to the welcome page
- Back and Forward keep the path you already drew

## Technology used

- React, Leaflet, and Vite for the website
- Python, FastAPI, and NumPy for the path service
- Saved map grids, so a click does not rebuild the hills
- Docker, to run the website and the service together

## Data sources

The hills come from Copernicus WorldDEM-30. Each square is about 30 metres wide. Trees and roofs are included.

Places, streams, and the background map come from OpenStreetMap. © OpenStreetMap contributors. The data licence is the Open Database License (ODbL). This copy was saved on 14 December 2026. The names are what people typed on the map. They have not been checked one by one.

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.

Copernicus organisations are not liable for this use and do not endorse the project.

## Important limitations

- This is a drainage look-up. It is not a flood forecast, a flood warning, an evacuation plan, or a safety check.
- The squares are about 30 metres wide. This is not a surveyed stream.
- Some low spots were lifted in the model so a path could leave them. That change is in the model. It is not water we saw on the ground.
- The dashed box is the edge of this map. Reaching it does not mean the water reached a real river mouth.
- A stream mark means the path stayed within 60 metres of one mapped line for three squares, at a place where at least 50 square kilometres drain. It is not a surveyed point where water enters a river.
- OpenStreetMap is not complete. No stream mark does not mean there is no stream.
- A place is connected only when its own downhill path meets the path you picked.

## How to run it on your computer

You need Python 3.12 or newer. You also need Node.js 20.19 or later, or Node.js 22.12 or later.

In the project folder, run:

```text
python -m pip install -r requirements.txt
cd web
npm install
```

Start the path service:

```text
python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```

Open a second terminal and run:

```text
cd web
npm run dev
```

Then open http://localhost:5173/

Try this hill: **31.69819° N, 76.60486° E**.

To check the project, run `python -m pytest tests` in the project folder. In the `web` folder, run `npm test` and `npm run build`. One test needs a height file that is not in the public project. Without that file, the test is skipped.

## Try it and read the code

- Live site: https://dhaara-jxzr.onrender.com/
- Code: https://github.com/NaitikVerma6776/Dhaara

## Credits and licences

The app code uses the MIT License. Copyright 2026 Naitik Verma. Read `LICENSE`.

OpenStreetMap data stays under the ODbL. This includes the saved places and streams, and the map pictures.

The Copernicus height data keeps its own rules. The same credit line is saved with the grids and shown in the map key. The MIT License does not change the rules for these outside datasets.
