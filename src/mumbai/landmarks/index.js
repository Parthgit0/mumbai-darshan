// The famous places, each made by hand on its real footprint. ids.json says which map buildings each one stands in for (tools/build_map.py writes it).
import IDS from './ids.json';
import * as gateway from './gateway.js'; import * as taj from './taj.js'; import * as flora from './fountain.js'; import * as rajabai from './rajabai.js'; import * as museum from './museum.js'; import * as regal from './regal.js'; import * as court from './court.js';
import { PLACES } from '../bandra/places.js'; import { MALABAR } from '../malabar/places.js'; import { BAZAAR } from '../bazaar/places.js'; import { PART_ID } from '../../data.js';
export const LANDMARKS = PART_ID === 'bandra' ? PLACES : PART_ID === 'bazaar' ? BAZAAR : PART_ID === 'malabar' ? MALABAR : { gateway, taj, flora, rajabai, museum, regal, court };
for (const m of Object.values(LANDMARKS)) { m.meta.replaces = (m.meta.osm || []).flatMap(id => IDS[id] || []); if (m.meta.open) m.meta.open = m.meta.replaces; }
