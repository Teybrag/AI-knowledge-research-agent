import { createBrowserClient } from "@supabase/ssr";
import type { SupabaseClient } from "@supabase/supabase-js";

const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? (process.env.NODE_ENV === "development" ? "http://localhost:8000" : "");
const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
const supabaseKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
let supabase: SupabaseClient | null = null;

function authClient() {
  if (!supabaseUrl || !supabaseKey) return null;
  supabase ??= createBrowserClient(supabaseUrl, supabaseKey) as SupabaseClient;
  return supabase;
}

export async function apiFetch(path: string, init: RequestInit = {}) {
  if (!baseUrl) {
    return Response.json({ detail: "The research API is not deployed yet." }, { status: 503 });
  }
  const headers = new Headers(init.headers);
  const client = authClient();
  if (client) {
    const { data } = await client.auth.getSession();
    if (data.session?.access_token) headers.set("Authorization", `Bearer ${data.session.access_token}`);
  }
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  return fetch(`${baseUrl}${path}`, { ...init, headers, cache: "no-store" });
}

export function supabaseAuth() {
  return authClient();
}

export const authConfigured = Boolean(supabaseUrl && supabaseKey);
