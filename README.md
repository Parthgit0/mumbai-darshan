# Mumbai Darshan

**[Play it in your browser](https://parthgit0.github.io/mumbai-darshan/)**

See Mumbai by bicycle, motorbike, car or on foot. Start anywhere on the map, or press “Take me around” and be shown the famous places. Pick Colaba and Fort, the Sea Link and Bandra, CSMT and the Bazaars, Malabar Hill, or the Marine Drive race.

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

CSMT and the Bazaars is made the same way (`tools/bazaar.overpass`, box 18.9335,72.8245,18.9605,72.8425, `PART=bazaar`, no `worli.json`: pass `-`). The map shows only some of the houses there, so `bazaar()` in `tools/build_map.py` fills the gaps along the lanes with invented shop-houses. It also takes the J.J. Flyover off the streets; `src/mumbai/bazaar/places.js` builds it overhead, with the station, the markets and the mosques.

Malabar Hill (`tools/malabar.overpass`, box 18.9375,72.7845,18.9655,72.8215, `PART=malabar`) also has heights. Put the terrarium tiles 14/11504-11506/7312-7314 of [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) in a folder as `t_<x>_<y>.png` and name it in `DEM`; `heights()` writes `lift.json`. The game itself stays flat: `src/lift.js` only lifts the picture, and every house has a level pad. A part with `hills: true` in `places.js` uses it.

## The crowd

`tools/people/` sews the people: `cast/<id>.mjs` is one person, `desi.mjs` makes saris, kurtas, dupattas, sandals and caps, the rest cuts and hangs the cloth on a MakeHuman body. It needs the `src/mpfb/data` folder of [mpfb2](https://github.com/makehumancommunity/mpfb2) (CC0): give its path in `MH`. Colours and who is seen where: `src/people/cast.js`.

    MH=/path/to/data node tools/people/build.mjs sari_woman    # 40 seconds
    node tools/people.mjs sari_woman --walk                    # also --face, --pals; in work/people/

## What you ride

`src/mumbai/ride/index.js` holds the list (`RIDES`), how each one drives, getting off (`off`, `on`) and walking. The sports car, taxi and touring motorbike are our own designs, worked out by `node tools/ride/bake.mjs` from formulas in `tools/ride/` into `public/data/ride/`; `tools/ride/thumbs.mjs` takes their pictures for the menu. The superbike and its rider come from [Monsoon GP](https://github.com/Parthgit0/monsoon-gp) (`ride/race/`). No real make is meant.

    node tools/rides.mjs drive    # also: walk, map, auto, phone
    node tools/smooth.mjs         # frame times and camera steadiness
