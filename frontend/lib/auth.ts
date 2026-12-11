// Configuração do NextAuth (Auth.js v5) com provider custom JWT (credentials)
// que autentica contra o backend do demand-pipeline.

import NextAuth from "next-auth";
import Credentials from "next-auth/providers/credentials";

import type { AuthUser } from "./types";

export interface SessionUser {
  id: string;
  email: string;
  company_id: string | null;
  company_role: string;
  accessToken: string;
  refreshToken: string;
}

const API_BASE =
  process.env.BACKEND_INTERNAL_URL ||
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";

async function loginBackend(email: string, password: string) {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error((data as { detail?: string }).detail || "credenciais inválidas");
  }
  return (await res.json()) as {
    access_token: string;
    refresh_token: string;
    user: AuthUser;
  };
}

export const { handlers, auth, signIn, signOut } = NextAuth({
  trustHost: true,
  session: { strategy: "jwt" },
  pages: {
    signIn: "/login",
  },
  logger: {
    error: (code, ...args) => {
      console.error("[auth] error:", code, ...args);
    },
  },
  providers: [
    Credentials({
      name: "credentials",
      credentials: {
        email: { label: "Email", type: "email" },
        password: { label: "Senha", type: "password" },
      },
      async authorize(credentials) {
        if (!credentials?.email || !credentials.password) return null;
        try {
          const data = await loginBackend(
            String(credentials.email),
            String(credentials.password),
          );
          return {
            id: data.user.id,
            email: data.user.email,
            company_id: data.user.company_id,
            company_role: data.user.company_role,
            accessToken: data.access_token,
            refreshToken: data.refresh_token,
          } as SessionUser;
        } catch {
          return null;
        }
      },
    }),
  ],
  callbacks: {
    async jwt({ token, user }) {
      if (user) {
        const su = user as SessionUser;
        token.accessToken = su.accessToken;
        token.refreshToken = su.refreshToken;
        token.id = su.id;
        token.companyId = su.company_id;
        token.companyRole = su.company_role;
      }
      return token;
    },
    async session({ session, token }) {
      if (session.user) {
        const su = session.user as unknown as SessionUser;
        su.id = (token.id as string) ?? "";
        su.company_id = (token.companyId as string) ?? null;
        su.company_role = (token.companyRole as string) ?? "member";
        su.accessToken = (token.accessToken as string) ?? "";
        su.refreshToken = (token.refreshToken as string) ?? "";
      }
      return session;
    },
  },
});
