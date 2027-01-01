import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";
import { getListing, makeOffer, photoUrl, uploadPhoto, withdrawListing } from "../api";
import { shortDate } from "../components/ListingCard";
import { useSession } from "../session";
import type { Listing, Plant } from "../types";

export default function ListingPage() {
  const { id = "" } = useParams();
  const { config, me, setError } = useSession();
  const [data, setData] = useState<{ listing: Listing; plant: Plant | null } | null>(null);
  const [message, setMessage] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  const load = () => getListing(id).then(setData).catch((e: Error) => setError(e.message));
  useEffect(() => { load(); }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!data) return <p className="meta">Loading…</p>;
  const { listing: l, plant } = data;
  const mine = me?.uid === l.ownerUid;

  const run = async (work: () => Promise<unknown>, done: string) => {
    setError("");
    setBusy(true);
    try {
      await work();
      setNote(done);
      await load();
    } catch (e) {
      setError((e as Error).message);
    }
    setBusy(false);
  };

  const offer = (e: FormEvent) => {
    e.preventDefault();
    run(() => makeOffer(l.id, message), "Offer sent! You'll see the answer under My swaps.").then(() => setMessage(""));
  };

  return (
    <article className="detail">
      {l.photo && <img className="photo-full" src={photoUrl(l.id, "full")} alt={l.title} />}
      <div className="kind">{l.kind} <span className={"status " + l.status}>{l.status}</span></div>
      <h2>{l.title}</h2>
      <p className="meta">Posted by {l.ownerFirst}{l.neighborhood && " · " + l.neighborhood} · {shortDate(l.createdAt)}</p>
      {plant && (
        <p className="banner">
          🌱 Part of the <Link to={"/plant/" + plant.id}>{plant.name || "plant"} family</Link>: generation {l.generation},
          it has grown in {plant.homes} home{plant.homes === 1 ? "" : "s"}.
        </p>
      )}
      {l.description && <p>{l.description}</p>}
      {l.wants && <p><strong>Wants:</strong> {l.wants}</p>}
      {note && <p className="ok">{note}</p>}

      {!me && l.status === "open" && <p className="meta">Sign in to make an offer.</p>}
      {me && !mine && l.status === "open" && (
        <form className="panel" onSubmit={offer}>
          <label>Your offer
            <textarea required maxLength={config.limits.message} rows={3} value={message}
              onChange={(e) => setMessage(e.target.value)} placeholder="I can trade basil cuttings. Free on weekends." />
          </label>
          <button className="primary" disabled={busy}>Make an offer</button>
        </form>
      )}
      {mine && l.status === "open" && (
        <div className="panel">
          <p className="meta">This is your listing. Offers show up under <Link to="/mine">My swaps</Link>.</p>
          {config.photos && !l.photo && (
            <label>Add a photo
              <input type="file" accept="image/*" disabled={busy}
                onChange={(e) => { const f = e.target.files?.[0]; if (f) run(() => uploadPhoto(l.id, f), "Photo added."); }} />
            </label>
          )}
          <p><button disabled={busy} onClick={() => run(() => withdrawListing(l.id), "Listing withdrawn.")}>Withdraw listing</button></p>
        </div>
      )}
      <p><Link to="/">← Back to the board</Link></p>
    </article>
  );
}
