# Mumbai Darshan

**[Play it in your browser](https://parthgit0.github.io/mumbai-darshan/)**

See Mumbai by bicycle: ride its real streets, or press “Take me around” and be ridden from the Gateway to Flora Fountain. Pick Colaba and Fort, the Sea Link and Bandra, or the Marine Drive race.

    npm install
    npx vite                      # http://localhost:5230
    node tools/try.mjs ride       # plays it; also: speed, phone, modes
    node tools/guide.mjs tour     # auto ride round all places; also: map, garden
    node tools/look.mjs name "road,18.9222,72.8317,190,1.9,-14,2"    # a picture from the street, in work/look/

- `src/mumbai/`: this game. `main.js` runs it, `places.js` lists the parts, `landmarks/` holds the hand-made buildings, `street.js` the stalls, carts and launches.
- `guide.js` finds routes and rides them, `map.js` draws the map, `boards.js` puts up the direction boards.
- `public/marine/` is a built copy of Marine Drive (`npm run marine:build` in `../bike`), not in git.
- `src/facade/styles/`: Mumbai's building styles. The rest of `src/` is the engine of [Boris Bikes](https://github.com/terminum-labs/boris-bikes) (MIT).
- The map: download with Overpass, then `tools/extract.py` and `tools/build_map.py` (they need shapely, mapbox_earcut and numpy).

Streets and building outlines: (c) OpenStreetMap contributors, ODbL 1.0. Most heights and all fronts are guesses.

All other credits are in `src/mumbai/credits.js` and in the game. The engine and this game are under the MIT licence (`LICENSE`), the map data under ODbL. Independent, not connected with any place, company or tour shown. Marine Drive's own code: [marine-drive](https://github.com/Parthgit0/marine-drive).

## Parts of the city

Each part has its own map in `public/data/<part>/` and its own origin (`src/data.js`, `CFG` in `tools/build_map.py`); `?part=bandra` opens it. To rebuild Sea Link and Bandra:

    curl --data-urlencode data@tools/bandra.overpass https://overpass-api.de/api/interpreter -o work/bandra/raw.json
    python tools/extract.py work/bandra/raw.json work/bandra/osm.pkl 19.0125,72.8085,19.0615,72.8455
    PART=bandra python tools/build_map.py work/bandra/osm.pkl work/bandra/worli.json - public/data/bandra

`worli.json` holds the buildings south of the first box (18.985,72.808 to 19.0125,72.836), for the skyline. The tests take the part from `Q='?part=bandra'`.
The bridge, bay, skyline, murals, landmarks, auto-rickshaw and boats are in `src/mumbai/bandra/`.
