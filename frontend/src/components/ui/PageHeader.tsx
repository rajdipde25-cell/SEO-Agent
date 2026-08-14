import type { ReactNode } from "react";

interface PageHeaderProps {
  eyebrow?: string;
  title: string;
  description?: string;
  actions?: ReactNode;
}

export function PageHeader({ eyebrow, title, description, actions }: PageHeaderProps) {
  return (
    <header className="mb-7 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
      <div className="max-w-3xl">
        {eyebrow ? <p className="mb-1.5 text-xs font-extrabold uppercase tracking-[0.2em] text-blue-600 dark:text-blue-400">{eyebrow}</p> : null}
        <h1 className="text-2xl font-black tracking-tight text-obsidian-900 dark:text-white md:text-3xl">{title}</h1>
        {description ? <p className="mt-2 max-w-2xl text-sm font-medium text-obsidian-500 dark:text-obsidian-400">{description}</p> : null}
      </div>
      {actions ? <div className="flex flex-wrap items-center gap-3">{actions}</div> : null}
    </header>
  );
}
