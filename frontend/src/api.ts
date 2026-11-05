import axios from "axios";

const api = axios.create({ baseURL: "/api" });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("fa_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export default api;

export type User = {
  id: string;
  _id?: string;
  name: string;
  email: string;
  role: "photographer" | "buyer" | "admin";
  slug?: string;
  city?: string;
  sport_focus?: string;
  bio?: string;
  instagram?: string;
  website?: string;
  avatar?: string;
  is_verified?: boolean;
  is_active?: boolean;
  rating?: number;
  review_count?: number;
  sales_count?: number;
  pix_key?: string;
};

export type Gallery = {
  id: string;
  slug: string;
  title: string;
  description?: string;
  sport: string;
  event_name: string;
  team?: string;
  location?: string;
  event_date: string;
  price: number;
  cover_url?: string;
  photo_count?: number;
  photographer?: {
    id: string;
    name: string;
    slug?: string;
    avatar?: string;
    bio?: string;
    city?: string;
    rating?: number;
    review_count?: number;
  };
  photos?: Photo[];
  status?: string;
};

export type Photo = {
  id: string;
  gallery_id: string;
  photographer_id: string;
  filename: string;
  preview_url: string;
  thumb_url: string;
  width: number;
  height: number;
  price: number;
  owned?: boolean;
  match_score?: number;
  gallery_title?: string;
  gallery_slug?: string;
  sales_count?: number;
  has_faces?: boolean;
};
