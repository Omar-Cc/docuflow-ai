import { FlaskConical } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

export interface MockModeBannerProps {
  compact?: boolean;
  contextLabel?: string;
  className?: string;
}

/**
 * Unmistakable development banner guaranteeing synthetic contract fixtures
 * are never confused with live backend, Gemini, Resend, or UiPath execution.
 */
export function MockModeBanner({
  compact = false,
  contextLabel = "Fixtures sintéticos compatibles con OpenAPI v1.0.0 — Sin conexión activa a FastAPI ni proveedores externos.",
  className,
}: MockModeBannerProps) {
  return (
    <div
      role="note"
      aria-label="Indicador de modo mock y desarrollo"
      className={cn(
        "flex flex-wrap items-center gap-2.5 rounded-md border border-amber-300/90 bg-amber-50/90 px-3.5 py-2 text-xs text-amber-950",
        compact && "py-1.5 px-3",
        className,
      )}
    >
      <Badge variant="mock" className="shrink-0">
        <FlaskConical className="size-3" aria-hidden="true" />
        MOCK / DESARROLLO
      </Badge>
      <span className="leading-snug">{contextLabel}</span>
    </div>
  );
}
