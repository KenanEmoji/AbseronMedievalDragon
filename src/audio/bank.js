// What exists in public/audio and how loud / how far it plays.
// n: number of variations (file_1.ogg ...), gain: mix level, ref: distance in m at which it is at full level,
// roll: how fast it fades beyond ref, pr: priority when voices run out, vr: random rate +-, hrtf: precise direction, gap: min seconds between plays
export const SHOTS = {
  flap: { n: 5, gain: 0.62, ref: 45, roll: 1.1, pr: 6, vr: 0.07, gap: 0.12 },
  roar: { n: 2, gain: 0.95, ref: 120, roll: 0.8, pr: 10, vr: 0.04, gap: 0.6 },
  roar_short: { n: 2, gain: 0.85, ref: 100, roll: 0.8, pr: 9, vr: 0.05, gap: 0.4 },
  hurt: { n: 2, gain: 0.8, ref: 80, roll: 0.9, pr: 9, vr: 0.05, gap: 0.35 },
  takeoff: { n: 1, gain: 0.85, ref: 60, roll: 1, pr: 8, vr: 0.04, gap: 0.4 },
  land: { n: 2, gain: 0.9, ref: 60, roll: 1, pr: 8, vr: 0.05, gap: 0.3 },
  step: { n: 4, gain: 0.5, ref: 30, roll: 1.2, pr: 4, vr: 0.08, gap: 0.07 },
  fireball_launch: { n: 2, gain: 0.85, ref: 70, roll: 1, pr: 8, vr: 0.05, gap: 0.12 },
  fireball_hit: { n: 3, gain: 1.0, ref: 90, roll: 0.9, pr: 9, vr: 0.08, gap: 0.05 },
  ignite: { n: 3, gain: 0.6, ref: 40, roll: 1.1, pr: 4, vr: 0.1, gap: 0.09 },
  collapse_wood: { n: 3, gain: 0.8, ref: 55, roll: 1, pr: 6, vr: 0.1, gap: 0.12 },
  collapse_stone: { n: 3, gain: 0.95, ref: 75, roll: 0.95, pr: 7, vr: 0.1, gap: 0.12 },
  scream: { n: 4, gain: 0.44, ref: 32, roll: 1.2, pr: 5, vr: 0.06, gap: 0.25, hrtf: true },
  camel: { n: 2, gain: 0.4, ref: 16, roll: 1.3, pr: 2, vr: 0.08, gap: 0.3 },
  sheep: { n: 3, gain: 0.32, ref: 14, roll: 1.3, pr: 1, vr: 0.1, gap: 0.12 },
  bell: { n: 1, gain: 0.55, ref: 70, roll: 1, pr: 5, vr: 0.012, gap: 0.3 },
  arrow: { n: 3, gain: 0.5, ref: 12, roll: 1.2, pr: 3, vr: 0.1, gap: 0.05, hrtf: true },
  gull: { n: 3, gain: 0.3, ref: 25, roll: 1.2, pr: 1, vr: 0.08, gap: 0.3, hrtf: true },
  breath_start: { n: 1, gain: 0.8, pr: 11, vr: 0.03 },
  breath_tail: { n: 1, gain: 0.8, pr: 10, vr: 0.03 },
};
export const UI = {
  hover: { file: 'ui_hover', gain: 0.35, vr: 0.04 },
  click: { file: 'ui_click', gain: 0.6, vr: 0.03 },
  open: { file: 'ui_open', gain: 0.6, vr: 0.02 },
  back: { file: 'ui_back', gain: 0.6, vr: 0.02 },
  start: { file: 'ui_start', gain: 0.8, vr: 0 },
};
// Loop files hold PRE seconds of wrapped audio before the loop body, so codec padding never reaches the seam.
export const PRE = 0.12;
export const LOOPS = {
  breath_loop: 6.4, burn_a: 9, burn_b: 7.3, wind_low: 9.6, wind_mid: 11.3, wind_high: 8.7,
  sea: 19, town: 16, nature_day: 17, nature_night: 15,
};
export const MUSIC = { menu: 80, explore: 5120000 / 48000, battle: 5120000 / 48000 };
