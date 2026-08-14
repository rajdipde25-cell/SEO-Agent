import type { InputHTMLAttributes, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";
import { cn } from "./cn";

const controlClass =
  "focus-ring min-h-11 w-full rounded-2xl border border-frost-300/70 bg-white/72 px-4 text-sm text-frost-900 placeholder:text-frost-400 shadow-sm outline-none backdrop-blur transition";

export function Field({ label, className, ...props }: InputHTMLAttributes<HTMLInputElement> & { label: string }) {
  return (
    <label className="block text-sm font-semibold text-frost-800">
      <span className="mb-2 block">{label}</span>
      <input className={cn(controlClass, className)} {...props} />
    </label>
  );
}

export function SelectField({ label, className, children, ...props }: SelectHTMLAttributes<HTMLSelectElement> & { label: string }) {
  return (
    <label className="block text-sm font-semibold text-frost-800">
      <span className="mb-2 block">{label}</span>
      <select className={cn(controlClass, className)} {...props}>
        {children}
      </select>
    </label>
  );
}

export function TextareaField({ label, className, ...props }: TextareaHTMLAttributes<HTMLTextAreaElement> & { label: string }) {
  return (
    <label className="block text-sm font-semibold text-frost-800">
      <span className="mb-2 block">{label}</span>
      <textarea className={cn(controlClass, "min-h-32 py-3", className)} {...props} />
    </label>
  );
}
