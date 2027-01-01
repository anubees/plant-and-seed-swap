// The shapes the Flask API returns (docs/API.md). Kept in one file so a future
// React Native / Expo app can copy or share it unchanged.

export type Kind = "seed" | "cutting" | "plant";
export type ListingStatus = "open" | "traded" | "withdrawn";
export type OfferStatus = "pending" | "accepted" | "declined";

export interface Config {
  firebase: { apiKey: string; authDomain: string; projectId: string };
  photos: boolean;
  ai: boolean;
  kinds: Kind[];
  limits: Record<"plantName" | "title" | "description" | "wants" | "neighborhood" | "message", number>;
  pageSize: number;
}

export interface Me {
  uid: string;
  name: string;
  email: string;
  neighborhood: string;
  new: boolean;
}

export interface Listing {
  id: string;
  title: string;
  kind: Kind;
  description?: string;
  wants?: string;
  neighborhood?: string;
  status: ListingStatus;
  photo?: boolean;
  ownerUid: string;
  ownerFirst: string;
  plantId?: string;
  plantName?: string;
  parentListingId?: string;
  generation: number;
  createdAt: string;
}

export interface Plant {
  id: string;
  name: string;
  kind: Kind | "";
  rootListingId: string;
  startedBy: string;
  homes: number;
  neighborhoods: number;
  maxGeneration: number;
  createdAt: string;
}

export interface TreeNode extends Listing {
  children: TreeNode[];
}

export interface Offer {
  id: string;
  listingId: string;
  listingTitle: string;
  ownerUid: string;
  fromUid: string;
  fromName: string;
  message: string;
  status: OfferStatus;
  createdAt: string;
  contactEmail: string;
}

export interface MyOwnListing extends Omit<Listing, "ownerFirst"> {
  ownerName?: string;
}

export interface PlantGuess {
  is_plant: boolean;
  common_name?: string;
  kind?: Kind;
  confidence?: "high" | "medium" | "low";
  suggested_title?: string;
  care_tip?: string;
}

export interface NewListing {
  kind: Kind;
  title: string;
  plantName?: string;
  description?: string;
  wants?: string;
  neighborhood?: string;
  parentListingId?: string;
}
