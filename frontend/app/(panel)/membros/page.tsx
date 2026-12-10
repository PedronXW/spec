"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { Badge, Button, Card, CardBody, CardHeader, EmptyState, Input, Label, Modal, Select, Spinner } from "@/components/ui";
import { useApi } from "@/lib/api/use-api";

export default function MembersPage() {
  const api = useApi();
  const qc = useQueryClient();
  const members = useQuery({ queryKey: ["company-members"], queryFn: () => api.listCompanyMembers() });

  const [open, setOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<"owner" | "admin" | "member">("member");
  const [error, setError] = useState("");

  const add = useMutation({
    mutationFn: () => api.addCompanyMember({ email, password, company_role: role }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["company-members"] });
      setOpen(false);
      setEmail("");
      setPassword("");
      setRole("member");
    },
    onError: (e: Error) => setError(e.message),
  });

  if (members.isLoading) return <Spinner />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold">Membros</h1>
          <p className="text-sm text-slate-500">Pessoas com acesso à sua empresa</p>
        </div>
        <Button onClick={() => setOpen(true)}>Adicionar membro</Button>
      </div>

      {members.data?.length === 0 ? (
        <EmptyState title="Nenhum membro" />
      ) : (
        <Card>
          <CardHeader title={`Membros (${members.data?.length ?? 0})`} />
          <CardBody>
            <ul className="divide-y divide-slate-100 dark:divide-slate-800">
              {members.data?.map((m) => (
                <li key={m.id} className="flex items-center justify-between py-2">
                  <span className="text-sm">{m.email}</span>
                  <Badge className={m.company_role === "owner" ? "bg-blue-100 text-blue-700" : m.company_role === "admin" ? "bg-purple-100 text-purple-700" : "bg-slate-100 text-slate-600"}>
                    {m.company_role}
                  </Badge>
                </li>
              ))}
            </ul>
          </CardBody>
        </Card>
      )}

      <Modal open={open} title="Adicionar membro" onClose={() => setOpen(false)}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            add.mutate();
          }}
          className="space-y-3"
        >
          <div>
            <Label>Email</Label>
            <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          <div>
            <Label>Senha inicial</Label>
            <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
          </div>
          <div>
            <Label>Papel</Label>
            <Select value={role} onChange={(e) => setRole(e.target.value as typeof role)}>
              <option value="member">member</option>
              <option value="admin">admin</option>
            </Select>
          </div>
          {error && <p className="text-xs text-red-600">{error}</p>}
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setOpen(false)}>Cancelar</Button>
            <Button type="submit" disabled={add.isPending}>{add.isPending ? "Adicionando..." : "Adicionar"}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
