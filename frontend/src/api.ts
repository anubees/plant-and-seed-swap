// Every call to the Flask API goes through here. Writes send the Firebase ID token.
import type { Config, Listing, Me, MyOwnListing, NewListing, Offer, Plant, PlantGuess, TreeNode } from "./types";
import { idToken } from "./auth";

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

async function request<T>(path: string, init: RequestInit = {}, signedIn = false): Promise<T> {
  const headers = new Headers(init.headers);
  if (signedIn) {
    const token = await idToken();
    if (!token) throw new ApiError("Please sign in first.", 401);
    headers.set("Authorization", "Bearer " + token);
  }
  const res = await fetch(path, { ...init, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(data.error || `Something went wrong (${res.status}).`, res.status);
  return data as T;
}

const post = <T>(path: string, body: unknown = {}) =>
  request<T>(path, { method: "POST", body: JSON.stringify(body), headers: { "Content-Type": "application/json" } }, true);

const upload = <T>(path: string, file: File) => {
  const form = new FormData();
  form.append("photo", file);
  return request<T>(path, { method: "POST", body: form }, true);
};

export const getConfig = () => request<Config>("/api/config");

export const getListings = (kind = "", before = "") => {
  const q = new URLSearchParams();
  if (kind) q.set("kind", kind);
  if (before) q.set("before", before);
  return request<{ listings: Listing[]; nextBefore: string }>("/api/listings?" + q);
};

export const getListing = (id: string) =>
  request<{ listing: Listing; plant: Plant | null }>("/api/listings/" + encodeURIComponent(id));

export const getPlant = (id: string) =>
  request<{ plant: Plant; tree: TreeNode[]; coverPhoto: string }>("/api/plants/" + encodeURIComponent(id));

export const getMine = () =>
  request<{ listings: MyOwnListing[]; received: Offer[]; made: Offer[] }>("/api/mine", {}, true);

export const signedInMe = () => post<Me>("/api/me");
export const createListing = (l: NewListing) => post<{ id: string }>("/api/listings", l);
export const withdrawListing = (id: string) => post<{ ok: true }>(`/api/listings/${id}/withdraw`);
export const makeOffer = (id: string, message: string) => post<{ id: string }>(`/api/listings/${id}/offers`, { message });
export const acceptOffer = (id: string) => post<{ ok: true }>(`/api/offers/${id}/accept`);
export const declineOffer = (id: string) => post<{ ok: true }>(`/api/offers/${id}/decline`);
export const uploadPhoto = (id: string, file: File) => upload<{ ok: true; url: string }>(`/api/listings/${id}/photo`, file);
export const identifyPlant = (file: File) => upload<PlantGuess>("/api/identify", file);

export const photoUrl = (listingId: string, size: "thumb" | "full") => `/photo/${listingId}/${size}.jpg`;
