"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { signOut } from "next-auth/react";
import { useState } from "react";

import {
  Badge,
  Button,
  Card,
  CardBody,
  CardHeader,
  Input,
  Label,
  Spinner,
} from "@/components/ui";
import { useApi } from "@/lib/api/use-api";

export default function SettingsPage() {
  const api = useApi();
  const me = useQuery({ queryKey: ["me"], queryFn: () => api.me() });

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);

  const change = useMutation({
    mutationFn: () => api.changePassword({ current_password: currentPassword, new_password: newPassword }),
    onSuccess: () => {
      setCurrentPassword("");
      setNewPassword("");
      setError("");
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    },
    onError: (e: Error) => setError(e.message),
  });

  if (me.isLoading) return <Spinner />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">Configurações de usuário</h1>
        <p className="text-sm text-foreground-muted">Perfil, senha e sessão</p>
      </div>

      <Card>
        <CardHeader title="Perfil" />
        <CardBody className="space-y-2">
          <p className="text-sm">
            <span className="text-foreground-muted">Email:</span>{" "}
            <span className="font-medium">{me.data?.email}</span>
          </p>
          <p className="text-sm">
            <span className="text-foreground-muted">Cargo na empresa:</span>{" "}
            <Badge className="bg-primary-soft text-primary">{me.data?.company_role ?? "—"}</Badge>
          </p>
        </CardBody>
      </Card>

      <Card>
        <CardHeader title="Alterar senha" />
        <CardBody>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              change.mutate();
            }}
            className="space-y-3"
          >
            <div>
              <Label>Senha atual</Label>
              <Input
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                required
              />
            </div>
            <div>
              <Label>Nova senha</Label>
              <Input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
                minLength={8}
              />
            </div>
            {error && <p className="text-xs text-danger">{error}</p>}
            <div className="flex items-center gap-2">
              <Button type="submit" disabled={change.isPending}>
                {change.isPending ? "Alterando..." : "Alterar senha"}
              </Button>
              {saved && <span className="text-xs text-success">Salvo ✓</span>}
            </div>
          </form>
        </CardBody>
      </Card>

      <Card>
        <CardHeader title="Sessão" />
        <CardBody>
          <Button variant="danger" onClick={() => signOut({ callbackUrl: "/login" })}>
            Sair
          </Button>
        </CardBody>
      </Card>
    </div>
  );
}
