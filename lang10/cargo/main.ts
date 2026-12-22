import { stamp as arrive } from "./dock";
import { stamp as bundle } from "./wrap";
import { stamp as sort } from "./chute";
import { stamp as release } from "./gate";

export function receiveParcel(): string {
  return arrive();
}

export function routeParcel(): string {
  return sort();
}

export function sealParcel(): string {
  return bundle();
}

export function dispatchParcel(): string {
  return release();
}
