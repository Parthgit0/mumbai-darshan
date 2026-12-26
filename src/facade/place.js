// Which part of town a building stands in, what it is made of, and roughly when it was built.
import { hash, project, PART_ID } from '../data.js';
const LAT = 18.9265, LON = 72.8287, [EDGE, NORTH] = project(LAT, LON);
export const DISTRICTS = ['colaba', 'fort', 'oval'];
/** Art Deco west of the Oval, stone in Fort, painted plaster in Colaba. */
export function district(x, z) { return PART_ID === 'bandra' ? 'colaba' : PART_ID === 'malabar' ? 'oval' : PART_ID === 'bazaar' ? (z < 367 - (x + 547) * .853 ? 'colaba' : 'fort') : x < EDGE && z < NORTH + 260 ? 'oval' : z < NORTH + 90 ? 'fort' : 'colaba'; }
export const MATS = ['stock', 'red', 'stucco', 'stone', 'glass', 'concrete', 'old', 'metal']; // the map's material numbers, by name
export function material(m) { return m === 0 || m === 1 ? 2 : m; }
export const grand = s => /Causeway|Hill Road|Colaba|Bhagat Singh|Mahatma Gandhi|Dadabhai|Veer Nariman|Hutatma|Mohammed Ali|Tilak|Mahapalika/.test(s);
export function era(mat, d) { return mat === 4 || mat === 7 ? 'modern' : mat === 5 ? 'postwar' : mat === 3 ? 'victorian' : d === 'oval' ? 'interwar' : 'edwardian'; }
