// The "post a listing" form, with optional photo, the Gemini helper, and "pass it on".
import { useEffect, useState, type FormEvent } from "react";
import { useNavigate } from "react-router";
import { createListing, getListing, identifyPlant, uploadPhoto } from "../api";
import { useSession } from "../session";
import type { Kind, Listing } from "../types";

const empty = { kind: "seed" as Kind, title: "", plantName: "", description: "", wants: "", neighborhood: "" };

export default function PostForm({ fromId }: { fromId: string }) {
  const { config, me, setError } = useSession();
  const navigate = useNavigate();
  const [form, setForm] = useState(empty);
  const [parent, setParent] = useState<Listing | null>(null);
  const [photo, setPhoto] = useState<File | null>(null);
  const [aiText, setAiText] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof empty) => (e: { target: { value: string } }) => setForm({ ...form, [k]: e.target.value });

  // "Pass it on": /?from=<listing you received> continues that plant's family.
  useEffect(() => {
    if (!fromId) return setParent(null);
    getListing(fromId)
      .then(({ listing }) => {
        setParent(listing);
        setForm((f) => ({ ...f, kind: listing.kind === "seed" ? "seed" : "cutting", title: listing.plantName || listing.title }));
      })
      .catch((e: Error) => setError(e.message));
  }, [fromId, setError]);

  if (!me) return <p className="meta">Sign in to post seeds, cuttings or plants.</p>;

  const askGemini = async () => {
    if (!photo) return;
    setError("");
    setBusy(true);
    setAiText("Looking…");
    try {
      const g = await identifyPlant(photo);
      if (!g.is_plant) {
        setAiText("I couldn't spot a plant in that photo.");
      } else {
        setAiText(`Looks like: ${g.common_name || "a plant"} (${g.confidence} confidence). Check the form and edit anything that's off.`);
        setForm((f) => ({
          ...f,
          kind: g.kind ?? f.kind,
          title: f.title || g.suggested_title || "",
          plantName: f.plantName || g.common_name || "",
          description: f.description || (g.care_tip ? "Care tip: " + g.care_tip : ""),
        }));
      }
    } catch (e) {
      setAiText("");
      setError((e as Error).message);
    }
    setBusy(false);
  };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const { id } = await createListing({ ...form, parentListingId: parent?.id });
      if (photo) {
        try {
          await uploadPhoto(id, photo);
        } catch (err) {
          setError("Your listing is posted, but the photo didn't upload: " + (err as Error).message);
        }
      }
      setForm(empty);
      setPhoto(null);
      navigate("/listing/" + id);
    } catch (err) {
      setError((err as Error).message);
    }
    setBusy(false);
  };

  const L = config.limits;
  return (
    <form className="panel" onSubmit={submit}>
      <h2>{parent ? "🌱 Pass it on" : "Post something to swap"}</h2>
      {parent && (
        <p className="banner">
          You're passing on <strong>{parent.plantName || parent.title}</strong>. It joins the same plant family as
          generation {parent.generation + 1}.
        </p>
      )}
      <label>What is it?
        <select value={form.kind} onChange={set("kind")}>
          {config.kinds.map((k) => <option key={k} value={k}>{k}</option>)}
        </select>
      </label>
      <label>Title
        <input required maxLength={L.title} value={form.title} onChange={set("title")} placeholder="Tomato seeds, heirloom" />
      </label>
      {!parent && (
        <label>Plant name (optional; starts a plant family)
          <input maxLength={L.plantName} value={form.plantName} onChange={set("plantName")} placeholder="Grandma's pothos" />
        </label>
      )}
      <label>Description
        <textarea maxLength={L.description} value={form.description} onChange={set("description")} rows={3} />
      </label>
      <label>What would you like in return?
        <input maxLength={L.wants} value={form.wants} onChange={set("wants")} placeholder="Herb cuttings, or nothing" />
      </label>
      <label>Neighborhood
        <input maxLength={L.neighborhood} value={form.neighborhood} onChange={set("neighborhood")} />
      </label>
      {config.photos && (
        <label>Photo (optional)
          <input type="file" accept="image/*" onChange={(e) => { setPhoto(e.target.files?.[0] ?? null); setAiText(""); }} />
        </label>
      )}
      {config.photos && config.ai && photo && (
        <div className="ai">
          <button type="button" onClick={askGemini} disabled={busy}>✨ What plant is this?</button>
          <span className="meta"> {aiText}</span>
          <div className="meta">The photo is sent to Google's Gemini AI to guess the plant. Skip this if you'd rather not.</div>
        </div>
      )}
      <button className="primary" disabled={busy}>{busy ? "Working…" : "Post"}</button>
    </form>
  );
}
