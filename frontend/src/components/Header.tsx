import { Link } from "react-router";
import { signIn, signOutNow } from "../auth";
import { useSession } from "../session";

export default function Header() {
  const { me, authReady, setError } = useSession();
  const login = async () => {
    setError("");
    try {
      await signIn();
    } catch (e) {
      setError("Sign-in failed: " + ((e as { code?: string }).code ?? (e as Error).message));
    }
  };
  return (
    <header className="top">
      <div>
        <h1><Link to="/">Plant &amp; seed swap</Link></h1>
        <p className="sub">Seeds, cuttings and plants your neighbors want to trade.</p>
      </div>
      <div className="account">
        {authReady && !me && <button className="primary" onClick={login}>Sign in with Google</button>}
        {me && (
          <>
            <span>Hi, <strong>{me.name || me.email}</strong></span>
            <Link className="button" to="/mine">My swaps</Link>
            <button onClick={() => signOutNow()}>Sign out</button>
          </>
        )}
      </div>
    </header>
  );
}
