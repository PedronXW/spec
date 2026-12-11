// Componentes de UI básicos (Tailwind puro, tema dark violeta/índigo).

import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";

import { cn } from "./cn";

// ---- Button ----
type ButtonVariant = "primary" | "secondary" | "danger" | "ghost";
export function Button({
  variant = "primary",
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant }) {
  const base =
    "inline-flex items-center justify-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition-all disabled:opacity-50 disabled:cursor-not-allowed";
  const variants: Record<ButtonVariant, string> = {
    primary:
      "bg-primary text-white shadow-[0_0_14px_-4px_var(--color-primary-glow)] hover:bg-primary-hover",
    secondary:
      "bg-surface text-foreground border border-edge hover:bg-surface-2",
    danger:
      "bg-danger text-white shadow-[0_0_14px_-4px_var(--color-danger)] hover:brightness-110",
    ghost:
      "text-foreground-muted hover:bg-surface-2 hover:text-foreground",
  };
  return <button className={cn(base, variants[variant], className)} {...props} />;
}

// ---- Card ----
export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <div className={cn("rounded-xl border border-edge bg-surface shadow-[0_8px_30px_-18px_rgba(0,0,0,0.7)]", className)}>
      {children}
    </div>
  );
}

export function CardHeader({ title, subtitle, action }: { title: string; subtitle?: string; action?: ReactNode }) {
  return (
    <div className="flex items-start justify-between border-b border-edge-soft px-5 py-4">
      <div>
        <h3 className="text-sm font-semibold text-foreground">{title}</h3>
        {subtitle && <p className="text-xs text-foreground-muted">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}

export function CardBody({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cn("p-5", className)}>{children}</div>;
}

// ---- Badge ----
export function Badge({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <span className={cn("inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium", className)}>
      {children}
    </span>
  );
}

// ---- Input ----
export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "w-full rounded-lg border border-edge bg-surface-2 px-3 py-2 text-sm placeholder:text-foreground-dim focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary",
        className,
      )}
      {...props}
    />
  );
}

// ---- Textarea ----
export function Textarea({ className, ...props }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className={cn(
        "w-full rounded-lg border border-edge bg-surface-2 px-3 py-2 text-sm placeholder:text-foreground-dim focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary",
        className,
      )}
      {...props}
    />
  );
}

// ---- Select ----
export function Select({ className, children, ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className={cn(
        "w-full rounded-lg border border-edge bg-surface-2 px-3 py-2 text-sm focus:border-primary focus:outline-none",
        className,
      )}
      {...props}
    >
      {children}
    </select>
  );
}

// ---- Label ----
export function Label({ children }: { children: ReactNode }) {
  return <label className="mb-1 block text-xs font-medium text-foreground-muted">{children}</label>;
}

// ---- Spinner ----
export function Spinner() {
  return (
    <div className="flex items-center justify-center p-8 text-foreground-muted" role="status">
      <svg className="h-6 w-6 animate-spin" viewBox="0 0 24 24" fill="none">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
      </svg>
    </div>
  );
}

// ---- EmptyState ----
export function EmptyState({ title, description, action }: { title: string; description?: string; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 p-10 text-center">
      <p className="text-sm font-medium text-foreground-muted">{title}</p>
      {description && <p className="text-xs text-foreground-dim">{description}</p>}
      {action}
    </div>
  );
}

// ---- Modal ----
export function Modal({ open, title, onClose, children }: { open: boolean; title: string; onClose: () => void; children: ReactNode }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4" onClick={onClose}>
      <div
        className="w-full max-w-lg rounded-xl border border-edge bg-surface p-5 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-4 flex items-center justify-between">
          <h3 className="text-base font-semibold">{title}</h3>
          <button className="text-foreground-dim hover:text-foreground" onClick={onClose} aria-label="Fechar">
            ✕
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}
