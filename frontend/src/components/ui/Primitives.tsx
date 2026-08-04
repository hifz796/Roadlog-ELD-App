import { InputHTMLAttributes, LabelHTMLAttributes, ReactNode } from "react";

export function Field({
  label,
  error,
  children,
}: {
  label: string;
  error?: string;
  children: ReactNode;
}) {
  return (
    <label className="block mb-4">
      <span className="block text-sm font-semibold text-navy mb-1.5">{label}</span>
      {children}
      {error && <span className="block text-xs text-rose-600 mt-1">{error}</span>}
    </label>
  );
}

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      {...props}
      className={`w-full rounded-xl border border-blue/25 bg-white px-4 py-2.5 text-navy
        placeholder:text-navy/40 focus:border-blue-light focus:shadow-glow outline-none
        transition-all ${props.className || ""}`}
    />
  );
}

export function Card({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`surface-card bg-white rounded-2xl shadow-soft border border-blue/10 ${className}`}
    >
      {children}
    </div>
  );
}

export function Toggle({
  checked,
  onChange,
  label,
}: {
  checked: boolean;
  onChange: () => void;
  label?: string;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={onChange}
      className={`inline-flex items-center gap-3 rounded-pill px-1 py-1 transition-colors ${
        checked ? "bg-blue" : "bg-blue/20"
      }`}
    >
      <span
        className={`h-6 w-6 rounded-full bg-white shadow transform transition-transform ${
          checked ? "translate-x-6" : "translate-x-0"
        }`}
      />
      {label && <span className="sr-only">{label}</span>}
    </button>
  );
}

export function Spinner({ className = "" }: { className?: string }) {
  return (
    <span
      className={`inline-block h-5 w-5 rounded-full border-2 border-blue-light border-t-transparent animate-spin ${className}`}
    />
  );
}

export function Badge({ children, tone = "blue" }: { children: ReactNode; tone?: "blue" | "green" | "red" | "amber" }) {
  const tones: Record<string, string> = {
    blue: "bg-blue-pale text-blue",
    green: "bg-emerald-50 text-emerald-700",
    red: "bg-rose-50 text-rose-700",
    amber: "bg-amber-50 text-amber-700",
  };
  return (
    <span className={`inline-block rounded-pill px-3 py-1 text-xs font-bold uppercase tracking-wide ${tones[tone]}`}>
      {children}
    </span>
  );
}
