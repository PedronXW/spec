"use client";

import { signIn } from "next-auth/react";
import { LayoutGrid } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button, Input, Label } from "@/components/ui";

export default function RegisterPage() {
  const router = useRouter();
  const [company, setCompany] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    const api = "/api/backend/auth/register";
    const res = await fetch(api, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password, company_name: company }),
    });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      setError((data as { detail?: string }).detail || "Falha ao registrar");
      setLoading(false);
      return;
    }
    // registrado com sucesso — loga automaticamente
    await signIn("credentials", { email, password, redirect: false });
    router.push("/");
    router.refresh();
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-4">
      <div className="w-full max-w-4xl">
        <div className="grid gap-0 overflow-hidden rounded-2xl border border-edge shadow-[0_20px_60px_-20px_rgba(124,92,255,0.35)] lg:grid-cols-2">
          {/* Branding */}
          <div className="flex flex-col items-center justify-center gap-4 bg-linear-to-br from-primary/30 via-primary-soft to-background p-10">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-primary shadow-[0_0_18px_-2px_var(--color-primary-glow)]">
              <LayoutGrid className="h-6 w-6 text-white" />
            </div>
            <h1 className="text-2xl font-bold text-foreground">Demand Pipeline</h1>
            <p className="text-sm text-foreground-muted">
              Codegen multi-projeto: demanda → PR com revisão humana e preview.
            </p>
          </div>

          {/* Formulário */}
          <div className="flex flex-col items-center justify-center bg-surface p-8">
            <h2 className="mb-1 text-lg font-bold text-foreground">Criar empresa</h2>
            <p className="mb-4 text-xs text-foreground-muted">Registra a empresa e o usuário owner</p>
            <form onSubmit={handleSubmit} className="space-y-3">
              <div>
                <Label>Nome da empresa</Label>
                <Input value={company} onChange={(e) => setCompany(e.target.value)} required />
              </div>
              <div>
                <Label>Email</Label>
                <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
              </div>
              <div>
                <Label>Senha</Label>
                <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
              </div>
              {error && <p className="text-xs text-danger">{error}</p>}
              <Button type="submit" className="w-full" disabled={loading}>
                {loading ? "Criando..." : "Criar empresa"}
              </Button>
            </form>
            <p className="mt-4 text-center text-xs text-foreground-muted">
              Já tem conta?{" "}
              <Link href="/login" className="text-primary hover:underline">
                Entrar
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
