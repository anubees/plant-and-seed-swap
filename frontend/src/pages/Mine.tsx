import { useEffect, useState } from "react";
import { Link } from "react-router";
import { acceptOffer, declineOffer, getMine } from "../api";
import { useSession } from "../session";
import type { MyOwnListing, Offer } from "../types";

type Mine = { listings: MyOwnListing[]; received: Offer[]; made: Offer[] };

const Status = ({ s }: { s: string }) => <span className={"status " + s}>{s}</span>;

function Contact({ o }: { o: Offer }) {
  return o.contactEmail ? (
    <p>Swap agreed! Contact: <a href={"mailto:" + o.contactEmail}>{o.contactEmail}</a></p>
  ) : null;
}

export default function Mine() {
  const { me, authReady, setError } = useSession();
  const [data, setData] = useState<Mine | null>(null);
  const [busy, setBusy] = useState("");

  const load = () => getMine().then(setData).catch((e: Error) => setError(e.message));
  useEffect(() => { if (me) load(); }, [me]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!authReady) return <p className="meta">Loading…</p>;
  if (!me) return <p>Sign in to see your swaps.</p>;
  if (!data) return <p className="meta">Loading…</p>;

  const act = async (id: string, fn: (id: string) => Promise<unknown>) => {
    setError("");
    setBusy(id);
    try {
      await fn(id);
      await load();
    } catch (e) {
      setError((e as Error).message);
    }
    setBusy("");
  };

  return (
    <>
      <h2>Offers on my listings</h2>
      {data.received.length === 0 ? <p className="meta">No offers yet.</p> : (
        <div className="grid">
          {data.received.map((o) => (
            <div className="card" key={o.id}>
              <div className="kind">For: <Link to={"/listing/" + o.listingId}>{o.listingTitle || "listing"}</Link> <Status s={o.status} /></div>
              <p><strong>{o.fromName || "A neighbor"}</strong>: {o.message}</p>
              {o.status === "pending" && (
                <p>
                  <button className="primary" disabled={!!busy} onClick={() => act(o.id, acceptOffer)}>Accept</button>{" "}
                  <button disabled={!!busy} onClick={() => act(o.id, declineOffer)}>Decline</button>
                </p>
              )}
              <Contact o={o} />
            </div>
          ))}
        </div>
      )}

      <h2>My listings</h2>
      {data.listings.length === 0 ? <p className="meta">You haven't posted anything yet. <Link to="/">Post something</Link></p> : (
        <ul>
          {data.listings.map((l) => (
            <li key={l.id}><Link to={"/listing/" + l.id}>{l.title}</Link> <Status s={l.status} /></li>
          ))}
        </ul>
      )}

      <h2>Offers I made</h2>
      {data.made.length === 0 ? <p className="meta">None yet.</p> : (
        <div className="grid">
          {data.made.map((o) => (
            <div className="card" key={o.id}>
              <div className="kind">For: <Link to={"/listing/" + o.listingId}>{o.listingTitle || "listing"}</Link> <Status s={o.status} /></div>
              <p className="meta">{o.message}</p>
              <Contact o={o} />
              {o.status === "accepted" && (
                <p><Link className="button primary" to={"/?from=" + encodeURIComponent(o.listingId)}>🌱 Pass it on</Link></p>
              )}
            </div>
          ))}
        </div>
      )}
    </>
  );
}
