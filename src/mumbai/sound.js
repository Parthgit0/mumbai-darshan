// The town's own ears, with what Mumbai adds: horns, and the sea at the end of the street.
import { Engine } from './ride/index.js'; import { Sound } from '../audio.js'; import { Ears } from '../sound/ears.js'; import { Mixer } from '../sound/mixer.js';
class Street extends Ears {
  events(dt, B, ...r) { super.events(dt, B, ...r); if (this.due('honk', 1.6, 6)) { const L = this.w.traffic.v.filter(v => Math.hypot(v.x - this.x, v.z - this.z) < 80); if (L.length) { const v = L[Math.floor(this.dice() * L.length)], id = this.w.traffic.types[v.t].id; for (const at of this.dice() < .45 ? [0, .2] : [0]) this.once('horn', v.x, v.z, { gain: .13, ref: 7, far: 90, rate: (id === 'modern_bus' ? .62 : id === 'scooter' ? 1.5 : 1) * (.88 + v.hue * .3), at, send: .3 }); } } }
}
export class CitySound extends Sound { open(c) { this.m = new Mixer(c, this.bank, this.vol, this.only); this.ears = new Street(this.m, this.world); this.age = 0; this.eng = new Engine(); this.eng.start(c, this.m.bike); }
  engine(rides, on) { this.eng?.tick(rides, on, this.m); }
  honk(k) { const r = { taxi: .82, coupe: 1.02, tourer: 1.2, racer: 1.4 }[k.id] || 1; for (const at of [0, .19]) this.one('horn', .13, { rate: r, at, send: .3 }); }
  event(e, v) { if (e === 'step') return this.one('knock', .035 * v, { rate: 1.5 + Math.random() * .3, send: .05 }); super.event(e, v); } }
