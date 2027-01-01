import { Link } from "react-router";
import { photoUrl } from "../api";
import type { Listing } from "../types";

export const shortDate = (iso: string) => new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" });

export default function ListingCard({ l }: { l: Listing }) {
  return (
    <article className="card">
      {l.photo && <img className="photo" src={photoUrl(l.id, "thumb")} alt={l.title} loading="lazy" />}
      <div className="kind">
        {l.kind}
        {l.generation > 1 && <span className="gen"> · 🌱 generation {l.generation}</span>}
      </div>
      <h2><Link to={"/listing/" + l.id}>{l.title}</Link></h2>
      {l.description && <p>{l.description}</p>}
      {l.wants && <p className="wants"><strong>Wants:</strong> {l.wants}</p>}
      <p className="meta">{l.ownerFirst}{l.neighborhood && " · " + l.neighborhood} · {shortDate(l.createdAt)}</p>
    </article>
  );
}
