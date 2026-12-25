export const JOBS = [];
export const LIVERIES = [
  { id: 'blue', name: 'Blue and red', body: null, trim: null, why: '' },
  { id: 'red', name: 'Pillar box', body: 0xa8121b, trim: 0x17191c, why: 'Use 5 docks', got: s => s.docks.length >= 5 },
  { id: 'cab', name: 'Black cab', body: 0x111315, trim: 0xf0a51c, why: 'Photograph 10 things', got: s => Object.keys(s.album).length >= 10 },
  { id: 'green', name: 'Racing green', body: 0x0f3d2a, trim: 0xd9b45a, why: 'Finish 3 jobs', got: s => Object.keys(s.medals).length >= 3 },
  { id: 'plane', name: 'Plane tree', body: 0xb9ad86, trim: 0x5e7340, why: 'Find 20 sights', got: s => s.found.length >= 20 },
  { id: 'pink', name: 'Pedicab pink', body: 0xe0408c, trim: 0xf6e6ee, why: 'Win 6 gold medals', got: s => Object.values(s.medals).filter(m => m === 3).length >= 6 },
  { id: 'tube', name: 'Tube map', body: 0xf2efe6, trim: 0x10307a, why: 'Use 40 docks', got: s => s.docks.length >= 40 },
  { id: 'gold', name: 'Golden bell', body: 0xc79a2c, trim: 0x23262b, why: 'Find all 30 golden bells', got: s => s.bells.length >= 30 },
];

