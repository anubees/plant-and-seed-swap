import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { getPlant, photoUrl } from "../api";
import { useSession } from "../session";
import type { Plant, TreeNode } from "../types";

function Tree({ nodes }: { nodes: TreeNode[] }) {
  return (
    <ul className="tree">
      {nodes.map((n) => (
        <li key={n.id}>
          {n.photo && <img src={photoUrl(n.id, "thumb")} alt="" />}
          <Link to={"/listing/" + n.id}>{n.title}</Link>{" "}
          <span className="meta">
            gen {n.generation} · {n.ownerFirst}{n.neighborhood && " · " + n.neighborhood}
          </span>
          {n.children.length > 0 && <Tree nodes={n.children} />}
        </li>
      ))}
    </ul>
  );
}

export default function PlantPage() {
  const { id = "" } = useParams();
  const { setError } = useSession();
  const [data, setData] = useState<{ plant: Plant; tree: TreeNode[] } | null>(null);
  const [shared, setShared] = useState("");

  useEffect(() => {
    getPlant(id).then(setData).catch((e: Error) => setError(e.message));
  }, [id, setError]);

  useEffect(() => {
    if (data) document.title = `${data.plant.name || "A plant"} has grown in ${data.plant.homes} homes · Plant & seed swap`;
  }, [data]);

  if (!data) return <p className="meta">Loading…</p>;
  const { plant, tree } = data;

  const share = async () => {
    const text = `${plant.name || "This plant"} has grown in ${plant.homes} homes through our neighborhood swap board 🌱`;
    try {
      if (navigator.share) await navigator.share({ title: plant.name, text, url: location.href });
      else {
        await navigator.clipboard.writeText(location.href);
        setShared("Link copied!");
      }
    } catch {
      /* the person closed the share sheet */
    }
  };

  return (
    <>
      <h2>🌱 The {plant.name || "plant"} family</h2>
      <p className="meta">Started by {plant.startedBy || "a neighbor"}.</p>
      <div className="stats">
        <div><strong>{plant.homes}</strong><span>homes</span></div>
        <div><strong>{plant.neighborhoods}</strong><span>neighborhoods</span></div>
        <div><strong>{plant.maxGeneration}</strong><span>generations</span></div>
      </div>
      <p><button className="primary" onClick={share}>Share this family</button> <span className="meta">{shared}</span></p>
      <Tree nodes={tree} />
    </>
  );
}
