// What the town-building code wants to know about places: where rides start, and what must stay in view.
import { PARTS } from './mumbai/places.js';
export const STARTS = PARTS.filter(p => p.ready).map(p => [p.name, ...p.start]);
export const SIGHTS = PARTS.flatMap(p => p.sights || []);
