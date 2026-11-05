import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Admin from "./pages/Admin";
import { Login, Register, SetupPassword } from "./pages/Auth";
import BuyerDash from "./pages/BuyerDash";
import Explore from "./pages/Explore";
import FindMe, { CheckoutReturn, ForPhotographers } from "./pages/FindMe";
import GalleryPage from "./pages/Gallery";
import Home from "./pages/Home";
import PhotographerDash from "./pages/PhotographerDash";
import Photographers, { PhotographerProfile } from "./pages/Photographers";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />
        <Route path="/explorar" element={<Explore />} />
        <Route path="/galeria/:slug" element={<GalleryPage />} />
        <Route path="/fotografos" element={<Photographers />} />
        <Route path="/fotografo/:slug" element={<PhotographerProfile />} />
        <Route path="/encontrar-me" element={<FindMe />} />
        <Route path="/para-fotografos" element={<ForPhotographers />} />
        <Route path="/login" element={<Login />} />
        <Route path="/cadastro" element={<Register />} />
        <Route path="/definir-senha" element={<SetupPassword />} />
        <Route path="/dashboard" element={<PhotographerDash />} />
        <Route path="/conta" element={<BuyerDash />} />
        <Route path="/admin" element={<Admin />} />
        <Route path="/checkout/retorno" element={<CheckoutReturn />} />
      </Route>
    </Routes>
  );
}
