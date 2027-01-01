# Plant swap API

The Flask app on Cloud Run is the one back end for every client: the React site on Cloudflare today, and a mobile app later. All responses are JSON. Errors look like `{"error": "A sentence you can show the person."}` with a 4xx or 5xx status.

TypeScript shapes for everything below are in [`frontend/src/types.ts`](../frontend/src/types.ts). A React Native (Expo) app can reuse that file and [`frontend/src/api.ts`](../frontend/src/api.ts) almost unchanged; only the base URL and sign-in differ.

## Signing in

Browse calls need no sign-in. Everything marked 🔒 needs a Firebase ID token:

```
Authorization: Bearer <Firebase ID token>
```

- Web: Firebase JS SDK, `signInWithPopup(auth, new GoogleAuthProvider())`, then `user.getIdToken()`.
- Mobile (later): sign in with Google natively, then `signInWithCredential(auth, GoogleAuthProvider.credential(idToken))` in the Firebase JS SDK. The token you send to this API is the same kind.
- The server checks it with `firebase_admin.auth.verify_id_token`. Tokens last an hour; the SDKs refresh them.

## Read (public)

| Call | Returns |
|---|---|
| `GET /api/config` | `{firebase: {apiKey, authDomain, projectId}, photos, ai, kinds, limits, pageSize}`. Call this first. |
| `GET /api/listings?kind=&before=` | `{listings: Listing[], nextBefore}`. Open listings, newest first, 20 at a time. Pass `nextBefore` back as `before` for the next page; empty means no more. `kind` is `seed`, `cutting` or `plant`. |
| `GET /api/listings/{id}` | `{listing: Listing, plant: Plant \| null}` |
| `GET /api/plants/{id}` | `{plant: Plant, tree: TreeNode[], coverPhoto}`. `tree` is nested: each node is a listing with `children`. |
| `GET /photo/{listingId}/thumb.jpg`, `/full.jpg` | JPEG, about 360 px or 1200 px. Cached for a year. |

Public answers show first names only (`ownerFirst`) and counts (`homes`, `neighborhoods`), never emails or user lists.

## Write 🔒

| Call | Body | Returns |
|---|---|---|
| `POST /api/me` | none | `{uid, name, email, neighborhood, new}`. Call once after each sign-in; creates the profile the first time. |
| `POST /api/listings` | `{kind, title, plantName?, description?, wants?, neighborhood?, parentListingId?}` | `201 {id}`. `parentListingId` = "pass it on" (only the person whose offer on that listing was accepted). |
| `POST /api/listings/{id}/withdraw` | none | `{ok}`. Owner only. |
| `POST /api/listings/{id}/offers` | `{message}` | `201 {id}`. One offer per person per listing. |
| `POST /api/offers/{id}/accept` | none | `{ok}`. Listing owner only; declines the other offers. |
| `POST /api/offers/{id}/decline` | none | `{ok}` |
| `POST /api/listings/{id}/photo` | multipart, field `photo` (max 10 MB) | `201 {ok, url}`. Owner only, one photo per listing. |
| `POST /api/identify` | multipart, field `photo` | `{is_plant, common_name, kind, confidence, suggested_title, care_tip}` from Gemini. Only when `config.ai` is true. |
| `GET /api/mine` | | `{listings, received: Offer[], made: Offer[]}`. `contactEmail` is filled in only on accepted offers. |

## Limits (keep it free)

Per person per day: 10 listings, 30 offers, 20 AI guesses. App-wide per day: 5,000 writes, 200 AI guesses. Past a limit the API answers `429` with a friendly `error`.
