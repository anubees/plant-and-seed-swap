// Shared browser code for every page: Google sign-in (Firebase Authentication,
// the Identity Platform engine) and a fetch() helper that sends the ID token.
// Text from other people is always put on the page with textContent, never as HTML.
import { initializeApp } from "https://www.gstatic.com/firebasejs/13.5.1/firebase-app.js";
import { getAuth, GoogleAuthProvider, signInWithPopup, onAuthStateChanged, signOut }
  from "https://www.gstatic.com/firebasejs/13.5.1/firebase-auth.js";

const $ = (id) => document.getElementById(id);
const config = JSON.parse($("firebase-config").textContent);
let firebaseAuth = null;
export let me = null;  // {uid, name, email} once signed in

export function showError(text) {
  const box = $("flash");
  box.textContent = text || "";
  box.hidden = !text;
}

// fetch() with the signed-in user's ID token. Returns parsed JSON or throws Error(message).
export async function api(url, body) {
  const user = firebaseAuth && firebaseAuth.currentUser;
  if (!user) throw new Error("Please sign in first.");
  const res = await fetch(url, {
    method: body === undefined ? "GET" : "POST",
    headers: { Authorization: "Bearer " + (await user.getIdToken()),
               "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Something went wrong (" + res.status + ").");
  return data;
}

// Upload a file (multipart form) with the ID token. Returns parsed JSON or throws Error(message).
export async function upload(url, field, file) {
  const user = firebaseAuth && firebaseAuth.currentUser;
  if (!user) throw new Error("Please sign in first.");
  const form = new FormData();
  form.append(field, file);
  const res = await fetch(url, { method: "POST", body: form,
    headers: { Authorization: "Bearer " + (await user.getIdToken()) } });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Upload failed (" + res.status + ").");
  return data;
}

// Calls onChange(me) now and whenever the user signs in or out (me is null when signed out).
export function startAuth(onChange = () => {}) {
  if (!config.apiKey) {
    showError("Sign-in isn't set up yet (FIREBASE_API_KEY is missing).");
    onChange(null);
    return;
  }
  firebaseAuth = getAuth(initializeApp(config));
  $("sign-in").addEventListener("click", async () => {
    showError("");
    try { await signInWithPopup(firebaseAuth, new GoogleAuthProvider()); }
    catch (e) { showError("Sign-in failed: " + e.code); }
  });
  $("sign-out").addEventListener("click", () => signOut(firebaseAuth));

  onAuthStateChanged(firebaseAuth, async (user) => {
    $("sign-in").hidden = !!user;
    $("signed-in").hidden = !user;
    me = null;
    if (user) {
      try {
        me = await api("/api/me", {});
        $("who").textContent = me.name || me.email;
      } catch (e) {
        showError("The server couldn't verify your sign-in: " + e.message);
      }
    }
    onChange(me);
  });
}

// Small helper to build elements safely: el("p", {class: "meta"}, "text", child, ...)
export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v);
  }
  for (const c of children) node.append(c instanceof Node ? c : document.createTextNode(c ?? ""));
  return node;
}
