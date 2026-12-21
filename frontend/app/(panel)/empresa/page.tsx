"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useSession } from "next-auth/react";
import { useState } from "react";

import {
  Badge,
  Button,
  Card,
  CardBody,
  CardHeader,
  EmptyState,
  Input,
  Label,
  Modal,
  Select,
  Spinner,
} from "@/components/ui";
import { useApi } from "@/lib/api/use-api";
import type { UserOut } from "@/lib/types";

const ROLE_OPTIONS: { value: string; label: string }[] = [
  { value: "owner", label: "Owner" },
  { value: "admin", label: "Admin" },
  { value: "member", label: "Membro" },
];

export default function CompanyPage() {
  const api = useApi();
  const qc = useQueryClient();
  const { data: session } = useSession();
  const meId = session?.user?.id;
  const isManager = ["owner", "admin"].includes(session?.user?.company_role ?? "");

  const company = useQuery({ queryKey: ["company"], queryFn: () => api.getCompany() });
  const members = useQuery({ queryKey: ["company-members"], queryFn: () => api.listCompanyMembers() });

  const [editOpen, setEditOpen] = useState(false);
  const [companyName, setCompanyName] = useState("");

  const [addOpen, setAddOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("member");

  const [removeTarget, setRemoveTarget] = useState<UserOut | null>(null);
  const [error, setError] = useState("");

  const saveName = useMutation({
    mutationFn: () => api.updateCompany(companyName),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["company"] });
      setEditOpen(false);
    },
    onError: (e: Error) => setError(e.message),
  });

  const addMember = useMutation({
    mutationFn: () => api.addCompanyMember({ email, password, company_role: role }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["company-members"] });
      qc.invalidateQueries({ queryKey: ["company"] });
      setAddOpen(false);
      setEmail("");
      setPassword("");
      setRole("member");
      setError("");
    },
    onError: (e: Error) => setError(e.message),
  });

  const changeRole = useMutation({
    mutationFn: ({ id, companyRole }: { id: string; companyRole: string }) =>
      api.updateCompanyMemberRole(id, companyRole),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["company-members"] });
      setError("");
    },
    onError: (e: Error) => setError(e.message),
  });

  const removeMember = useMutation({
    mutationFn: (id: string) => api.removeCompanyMember(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["company-members"] });
      qc.invalidateQueries({ queryKey: ["company"] });
      setRemoveTarget(null);
      setError("");
    },
    onError: (e: Error) => setError(e.message),
  });

  if (company.isLoading) return <Spinner />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">Empresa</h1>
        <p className="text-sm text-foreground-muted">Gerenciamento da organização e dos membros</p>
      </div>

      <Card>
        <CardHeader
          title="Informações da empresa"
          action={
            isManager && (
              <Button
                variant="secondary"
                onClick={() => {
                  setCompanyName(company.data?.name ?? "");
                  setError("");
                  setEditOpen(true);
                }}
              >
                Editar
              </Button>
            )
          }
        />
        <CardBody className="space-y-2">
          <p className="text-sm">
            <span className="text-foreground-muted">Nome:</span>{" "}
            <span className="font-medium">{company.data?.name}</span>
          </p>
          <p className="text-sm">
            <span className="text-foreground-muted">Membros:</span>{" "}
            <span className="font-medium">{company.data?.members_count}</span>
          </p>
        </CardBody>
      </Card>

      <Card>
        <CardHeader
          title={`Membros (${members.data?.length ?? 0})`}
          action={isManager && <Button onClick={() => setAddOpen(true)}>Adicionar membro</Button>}
        />
        <CardBody>
          {members.isLoading ? (
            <Spinner />
          ) : members.isError ? (
            <p className="text-sm text-foreground-muted">
              Sem permissão para gerenciar membros (necessário owner/admin).
            </p>
          ) : members.data?.length === 0 ? (
            <EmptyState title="Nenhum membro" />
          ) : (
            <>
              {error && <p className="mb-3 text-xs text-danger">{error}</p>}
              <ul className="divide-y divide-edge-soft">
                {members.data?.map((m) => (
                  <li key={m.id} className="flex flex-wrap items-center justify-between gap-3 py-2">
                    <div className="flex items-center gap-2">
                      <span className="text-sm">{m.email}</span>
                      {m.id === meId && <Badge className="bg-primary-soft text-primary">você</Badge>}
                    </div>
                    {isManager && (
                      <div className="flex items-center gap-2">
                        <Select
                          className="w-32"
                          value={m.company_role}
                          disabled={m.id === meId || changeRole.isPending}
                          onChange={(e) => changeRole.mutate({ id: m.id, companyRole: e.target.value })}
                        >
                          {ROLE_OPTIONS.map((o) => (
                            <option key={o.value} value={o.value}>
                              {o.label}
                            </option>
                          ))}
                        </Select>
                        <Button
                          variant="ghost"
                          className="text-danger"
                          disabled={m.id === meId || removeMember.isPending}
                          onClick={() => setRemoveTarget(m)}
                        >
                          Remover
                        </Button>
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            </>
          )}
        </CardBody>
      </Card>

      <Modal open={editOpen} title="Editar empresa" onClose={() => setEditOpen(false)}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            saveName.mutate();
          }}
          className="space-y-3"
        >
          <div>
            <Label>Nome da empresa</Label>
            <Input value={companyName} onChange={(e) => setCompanyName(e.target.value)} required />
          </div>
          {error && <p className="text-xs text-danger">{error}</p>}
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setEditOpen(false)}>
              Cancelar
            </Button>
            <Button type="submit" disabled={saveName.isPending}>
              {saveName.isPending ? "Salvando..." : "Salvar"}
            </Button>
          </div>
        </form>
      </Modal>

      <Modal open={addOpen} title="Adicionar membro" onClose={() => setAddOpen(false)}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            addMember.mutate();
          }}
          className="space-y-3"
        >
          <div>
            <Label>Email</Label>
            <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          <div>
            <Label>Senha</Label>
            <Input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={8}
            />
          </div>
          <div>
            <Label>Cargo</Label>
            <Select value={role} onChange={(e) => setRole(e.target.value)}>
              <option value="member">Membro</option>
              <option value="admin">Admin</option>
            </Select>
          </div>
          {error && <p className="text-xs text-danger">{error}</p>}
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setAddOpen(false)}>
              Cancelar
            </Button>
            <Button type="submit" disabled={addMember.isPending}>
              {addMember.isPending ? "Adicionando..." : "Adicionar"}
            </Button>
          </div>
        </form>
      </Modal>

      <Modal open={!!removeTarget} title="Remover membro" onClose={() => setRemoveTarget(null)}>
        <p className="text-sm text-foreground-muted">
          Remover <span className="font-medium text-foreground">{removeTarget?.email}</span> da empresa?
        </p>
        {error && <p className="mt-2 text-xs text-danger">{error}</p>}
        <div className="mt-4 flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setRemoveTarget(null)}>
            Cancelar
          </Button>
          <Button variant="danger" disabled={removeMember.isPending} onClick={() => removeTarget && removeMember.mutate(removeTarget.id)}>
            {removeMember.isPending ? "Removendo..." : "Remover"}
          </Button>
        </div>
      </Modal>
    </div>
  );
}
