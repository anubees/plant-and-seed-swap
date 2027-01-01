import { Route, Routes } from "react-router";
import Header from "./components/Header";
import Board from "./pages/Board";
import ListingPage from "./pages/ListingPage";
import Mine from "./pages/Mine";
import PlantPage from "./pages/PlantPage";
import { useSession } from "./session";

export default function App() {
  const { error, setError } = useSession();
  return (
    <main className="page">
      <Header />
      {error && (
        <p className="flash" role="alert">
          {error} <button className="link" onClick={() => setError("")}>Dismiss</button>
        </p>
      )}
      <Routes>
        <Route path="/" element={<Board />} />
        <Route path="/listing/:id" element={<ListingPage />} />
        <Route path="/mine" element={<Mine />} />
        <Route path="/plant/:id" element={<PlantPage />} />
        <Route path="*" element={<p>That page doesn't exist. <a href="/">Back to the board</a></p>} />
      </Routes>
    </main>
  );
}
