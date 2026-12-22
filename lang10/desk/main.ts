declare const require: any;
declare const __dirname: string;

function readCard(key: string): string {
  const path = require("node:path").join(__dirname, key + ".json");
  return JSON.parse(require("node:fs").readFileSync(path, "utf8")).value;
}

export function currentGoal(): string {
  return "Goal: " + readCard("focus");
}

export function nextReviewer(): string {
  return "Review by " + readCard("rotation");
}

export function waitingTasks(): string {
  return readCard("queue") + " tasks waiting";
}

export function releaseGate(): string {
  return "Release requires " + readCard("checklist");
}
