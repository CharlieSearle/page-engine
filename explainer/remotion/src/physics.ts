import Matter from 'matter-js';

export type Body = {x: number; y: number; a: number};
/** Drops n blocks into the frame. Simulated once up front with a fixed random seed, so every frame and re-render agrees. */
export const simulate = (n: number, frames: number, spawn: number, size: number, seed: number, floor = 1330, w = 1080): (Body | null)[][] => {
  const {Engine, Bodies, Body: B, Composite} = Matter;
  const e = Engine.create(); e.gravity.y = 1.5;
  const fixed = {isStatic: true, friction: 0.6};
  Composite.add(e.world, [Bodies.rectangle(w / 2, floor + 100, w * 2, 200, fixed), Bodies.rectangle(-40, 0, 200, 6000, fixed), Bodies.rectangle(w + 40, 0, 200, 6000, fixed)]);
  let s = (seed % 2147483646) + 1; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const bodies: Matter.Body[] = [], out: (Body | null)[][] = [];
  for (let f = 0; f < frames; f++) {
    while (bodies.length < n && bodies.length <= (f / spawn) * n) {
      const b = Bodies.rectangle(130 + r() * (w - 260), -80 - r() * 200, size, size, {restitution: 0.35, friction: 0.4, angle: r() * 3, chamfer: {radius: size * 0.22}});
      B.setAngularVelocity(b, (r() - 0.5) * 0.2); bodies.push(b); Composite.add(e.world, b);
    }
    for (let k = 0; k < 4; k++) Engine.update(e, 1000 / 120);
    out.push(Array.from({length: n}, (_, i) => (bodies[i] ? {x: bodies[i].position.x, y: bodies[i].position.y, a: bodies[i].angle} : null)));
  }
  return out;
};
