declare const require: (name: string) => {
  readFileSync(path: string, encoding: "utf8"): string;
};
declare const __dirname: string;

const { readFileSync } = require("node:fs");
const registry = {
  planet: "q3.json",
  moon: "k7.json",
  comet: "t8.json",
  star: "b2.json",
} as const;

function caption(kind: keyof typeof registry): string {
  const path = __dirname + "/" + registry[kind];
  return JSON.parse(readFileSync(path, "utf8")).value;
}

export function showMoon(): string {
  return caption("moon");
}

export function showStar(): string {
  return caption("star");
}

export function showPlanet(): string {
  return caption("planet");
}

export function showComet(): string {
  return caption("comet");
}
