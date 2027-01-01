// Google sign-in with Firebase Authentication (Identity Platform underneath).
// The settings come from the API (/api/config), so the same build works for any project.
import { initializeApp } from "firebase/app";
import { getAuth, GoogleAuthProvider, onAuthStateChanged, signInWithPopup, signOut, type Auth, type User } from "firebase/auth";
import type { Config } from "./types";

let auth: Auth | null = null;

export function startFirebase(config: Config["firebase"]): Auth | null {
  if (!config.apiKey) return null;
  auth ??= getAuth(initializeApp(config));
  return auth;
}

export const idToken = async () => (auth?.currentUser ? auth.currentUser.getIdToken() : null);
export const signIn = () => signInWithPopup(auth!, new GoogleAuthProvider());
export const signOutNow = () => signOut(auth!);
export const watchUser = (cb: (u: User | null) => void) => (auth ? onAuthStateChanged(auth, cb) : () => {});
