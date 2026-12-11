import * as React from "react";
import { cn } from "@/lib/utils";

export interface PageHeaderProps {
  title: string;
  description?: string;
  eyebrow?: string;
  badge?: React.ReactNode;
  actions?: React.ReactNode;
  className?: string;
}

export function PageHeader({
  title,
  description,
  eyebrow,
  badge,
  actions,
  className,
}: PageHeaderProps) {
  return (
    <div
      className={cn(
        "df-enter flex flex-wrap items-end justify-between gap-x-8 gap-y-5 rounded-2xl border border-hairline bg-surface px-5 py-6 shadow-xs sm:px-7 sm:py-7",
        className,
      )}
    >
      <div className="min-w-0 flex-[1_1_20rem] space-y-2.5">
        {eyebrow ? <p className="text-xs font-semibold text-brand-700">{eyebrow}</p> : null}
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="font-display text-2xl leading-tight font-bold break-words text-ink sm:text-3xl">
            {title}
          </h1>
          {badge}
        </div>
        {description ? (
          <p className="max-w-3xl text-sm text-ink-secondary leading-relaxed">{description}</p>
        ) : null}
      </div>
      {actions ? (
        <div className="flex max-w-full flex-wrap items-center gap-2.5">{actions}</div>
      ) : null}
    </div>
  );
}
