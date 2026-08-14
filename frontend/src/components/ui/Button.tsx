import type { ButtonHTMLAttributes, ReactNode } from "react";
import { cn } from "./cn";

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  icon?: ReactNode;
}

const variants: Record<ButtonVariant, string> = {
  primary: "bg-blue-600 text-white hover:bg-blue-700 shadow-md shadow-blue-500/20 font-bold",
  secondary: "border border-white/80 bg-white/70 text-obsidian-800 hover:bg-white shadow-sm backdrop-blur-xl dark:border-white/10 dark:bg-white/10 dark:text-white font-bold",
  ghost: "text-obsidian-600 hover:bg-white/80 dark:text-obsidian-300 dark:hover:bg-white/10 font-bold",
  danger: "bg-rose-600 text-white hover:bg-rose-700 shadow-md shadow-rose-500/20 font-bold"
};

export function Button({ className, variant = "secondary", icon, children, ...props }: ButtonProps) {
  return (
    <button
      className={cn(
        "focus-ring inline-flex min-h-10 items-center justify-center gap-2 rounded-card px-4 text-sm font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-55",
        variants[variant],
        className
      )}
      {...props}
    >
      {icon}
      {children}
    </button>
  );
}
