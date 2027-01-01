import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { getListings } from "../api";
import ListingCard from "../components/ListingCard";
import PostForm from "../components/PostForm";
import { useSession } from "../session";
import type { Listing } from "../types";

export default function Board() {
  const { config, setError } = useSession();
  const [params] = useSearchParams();
  const kind = params.get("kind") ?? "";
  const from = params.get("from") ?? "";
  const [listings, setListings] = useState<Listing[] | null>(null);
  const [next, setNext] = useState("");

  const load = async (before = "") => {
    try {
      const page = await getListings(kind, before);
      setListings((old) => (before && old ? [...old, ...page.listings] : page.listings));
      setNext(page.nextBefore);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  useEffect(() => {
    setListings(null);
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [kind]);

  return (
    <>
      <PostForm fromId={from} />
      <nav className="filters">
        <Link className={kind ? "" : "on"} to="/">All</Link>
        {config.kinds.map((k) => (
          <Link key={k} className={kind === k ? "on" : ""} to={"/?kind=" + k}>{k}s</Link>
        ))}
      </nav>
      {listings === null ? (
        <p className="meta">Loading…</p>
      ) : listings.length === 0 ? (
        <p>Nothing here yet. Be the first to post!</p>
      ) : (
        <div className="grid">{listings.map((l) => <ListingCard key={l.id} l={l} />)}</div>
      )}
      {next && <p><button onClick={() => load(next)}>Older listings</button></p>}
    </>
  );
}
