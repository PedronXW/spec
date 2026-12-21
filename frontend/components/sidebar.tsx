"use client";

import { Boxes, Building2, FileCheck2, LayoutGrid, LogOut, Settings } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { signOut } from "next-auth/react";

import { cn } from "./cn";

const NAV = [
  { href: "/", label: "Dashboard", icon: LayoutGrid },
  { href: "/projetos", label: "Projetos", icon: Boxes },
  { href: "/empresa", label: "Empresa", icon: Building2 },
  { href: "/revisoes", label: "Revisões", icon: FileCheck2 },
  { href: "/configuracoes", label: "Configurações de usuário", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="flex w-60 flex-col border-r border-edge bg-surface">
      <div className="border-b border-edge-soft px-4 py-5">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary shadow-[0_0_14px_-4px_var(--color-primary-glow)]">
            <LayoutGrid className="h-4 w-4 text-white" />
          </div>
          <div>
            <h1 className="text-sm font-bold text-foreground">Demand Pipeline</h1>
            <p className="text-xs text-foreground-muted">Codegen</p>
          </div>
        </div>
      </div>
      <nav className="flex-1 space-y-1 p-3">
        {NAV.map((item) => {
          const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-2.5 rounded-lg px-3 py-2.5 text-sm transition-colors",
                active
                  ? "bg-primary-soft font-medium text-primary"
                  : "text-foreground-muted hover:bg-surface-2 hover:text-foreground",
              )}
            >
              <item.icon className="h-4 w-4" />
              {item.label}
            </Link>
          );
        })}
      </nav>
      <div className="border-t border-edge-soft p-3">
        <button
          onClick={() => signOut({ callbackUrl: "/login" })}
          className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2.5 text-left text-sm text-foreground-muted hover:bg-surface-2 hover:text-foreground"
        >
          <LogOut className="h-4 w-4" />
          Sair
        </button>
      </div>
    </aside>
  );
}
