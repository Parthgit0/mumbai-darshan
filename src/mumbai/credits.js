// The work of other people that this game shows. Keep these lines with the pictures and models they name.
import { shopCredits } from '../facade/shopcredits.js';
const a = (u, t) => `<a href="${u}" target="_blank" rel="noopener">${t}</a>`, BY = a('https://creativecommons.org/licenses/by/4.0/', 'CC BY 4.0');
export const credits = () => `<p>Mumbai Darshan is a free, independent game. It is not connected with any place, company or tour named or shown in it. Shop names are invented, and most building fronts and heights are guesses. In the bazaars the map shows only some of the houses; the ones between them are invented to fill the street.</p><ul>
<li>Streets, building outlines and names: © ${a('https://www.openstreetmap.org/copyright', 'OpenStreetMap contributors')}, ODbL 1.0.</li>
<li>Height of Malabar Hill: ${a('https://registry.opendata.aws/terrain-tiles/', 'Terrain Tiles')} by Mapzen, from SRTM and other open surveys; smoothed.</li>
<li>The engine, rider, plants and street things: ${a('https://github.com/terminum-labs/boris-bikes', 'Boris Bikes')} by its contributors, MIT licence.</li>
<li>Cars, van and the new taxi: from ${a('https://sketchfab.com/3d-models/20f9af9b8a404d5cb022ac6fe87f21f5', 'Generic passenger car pack')} by Comrade1280, ${BY}. Split, retextured, with number plates and drivers added; one repainted as a taxi.</li>
<li>The old taxi: from ${a('https://sketchfab.com/3d-models/1269720ec7b84c899eac77c1d325141e', 'British Compact ’67')} by Daniel Zhabotinsky, ${BY}. Lengthened, mirrored to right-hand drive, repainted, new grille, wheels and plates.</li>
<li>People: MakeHuman base mesh and targets (${a('https://github.com/makehumancommunity/mpfb2', 'MPFB2')}) by the MakeHuman community, CC0. Their clothes were made for this game.</li>
<li>Photographs of skies, road, paving, stone, bark and leather: ${a('https://polyhaven.com', 'Poly Haven')} and ${a('https://ambientcg.com', 'ambientCG')}, CC0.</li></ul>${shopCredits()}`;
