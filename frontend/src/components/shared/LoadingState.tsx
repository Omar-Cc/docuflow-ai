import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

export interface LoadingStateProps {
  label?: string;
  variant?: "table" | "cards" | "detail";
  rows?: number;
  className?: string;
}

export function LoadingState({
  label = "Cargando información...",
  variant = "table",
  rows = 4,
  className,
}: LoadingStateProps) {
  return (
    <div role="status" aria-live="polite" aria-busy="true" className={cn("space-y-4", className)}>
      <span className="sr-only">{label}</span>

      {variant === "cards" ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: rows }).map((_, idx) => (
            <div key={idx} className="rounded-lg border border-hairline bg-surface p-5 space-y-3">
              <Skeleton className="h-3.5 w-24" />
              <Skeleton className="h-7 w-16" />
              <Skeleton className="h-3 w-36" />
            </div>
          ))}
        </div>
      ) : null}

      {variant === "table" ? (
        <div className="overflow-hidden rounded-lg border border-hairline bg-surface">
          <div className="border-b border-hairline bg-surface-subtle px-4 py-3 flex gap-4">
            <Skeleton className="h-3.5 w-28" />
            <Skeleton className="h-3.5 w-24" />
            <Skeleton className="h-3.5 w-32" />
            <Skeleton className="h-3.5 w-20 ml-auto" />
          </div>
          <div className="divide-y divide-hairline-subtle">
            {Array.from({ length: rows }).map((_, idx) => (
              <div key={idx} className="flex items-center gap-4 px-4 py-3.5">
                <Skeleton className="h-4 w-32" />
                <Skeleton className="h-5 w-16 rounded-full" />
                <Skeleton className="h-5 w-32 rounded-full" />
                <Skeleton className="h-4 w-28 ml-auto" />
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {variant === "detail" ? (
        <div className="grid gap-4 lg:grid-cols-3">
          <div className="lg:col-span-2 rounded-lg border border-hairline bg-surface p-5 space-y-4">
            <Skeleton className="h-5 w-48" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-5/6" />
            <Skeleton className="h-44 w-full" />
          </div>
          <div className="rounded-lg border border-hairline bg-surface p-5 space-y-3">
            <Skeleton className="h-5 w-36" />
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
          </div>
        </div>
      ) : null}
    </div>
  );
}
