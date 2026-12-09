import type { LucideIcon } from "lucide-react";
import {
  AlertTriangle,
  BadgeCheck,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Cog,
  Cpu,
  FilePenLine,
  OctagonAlert,
  Send,
  XCircle,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { PUBLIC_STATE_LABELS, type PublicState } from "@/types/contracts";

interface StateVisualConfig {
  icon: LucideIcon;
  className: string;
  phase: "INGRESO" | "IA" | "REVISION" | "RPA" | "FINAL";
}

const STATE_CONFIG: Record<PublicState, StateVisualConfig> = {
  BORRADOR: {
    icon: FilePenLine,
    className: "border-dashed border-slate-400 bg-slate-100/90 text-slate-800",
    phase: "INGRESO",
  },
  PRESENTADO: {
    icon: Send,
    className: "border-sky-300 bg-sky-50 text-sky-900",
    phase: "INGRESO",
  },
  EN_PROCESAMIENTO_IA: {
    icon: Cpu,
    className: "border-indigo-300 bg-indigo-50 text-indigo-900",
    phase: "IA",
  },
  EN_EVALUACION: {
    icon: ClipboardCheck,
    className: "border-amber-300 bg-amber-50 text-amber-950",
    phase: "REVISION",
  },
  OBSERVADO: {
    icon: AlertTriangle,
    className: "border-orange-300 bg-orange-50 text-orange-950",
    phase: "REVISION",
  },
  APROBADO: {
    icon: CheckCircle2,
    className: "border-teal-300 bg-teal-50 text-teal-950",
    phase: "REVISION",
  },
  RECHAZADO: {
    icon: XCircle,
    className: "border-rose-300 bg-rose-50 text-rose-950",
    phase: "FINAL",
  },
  PENDIENTE_REGISTRO: {
    icon: Clock,
    className: "border-violet-300 bg-violet-50 text-violet-950",
    phase: "RPA",
  },
  REGISTRO_EN_PROCESO: {
    icon: Cog,
    className: "border-cyan-300 bg-cyan-50 text-cyan-950",
    phase: "RPA",
  },
  ERROR_RPA: {
    icon: OctagonAlert,
    className: "border-red-300 bg-red-50 text-red-950",
    phase: "RPA",
  },
  REGISTRADO: {
    icon: BadgeCheck,
    className: "border-emerald-300 bg-emerald-50 text-emerald-950",
    phase: "FINAL",
  },
};

export interface StatusBadgeProps {
  state: PublicState;
  showCode?: boolean;
  className?: string;
}

/**
 * Displays any of the 11 frozen public states (docs/domain/state-machine.md).
 * Always combines semantic icon + official Spanish label + contrast-safe tint/border
 * so state never depends solely on color.
 */
export function StatusBadge({ state, showCode = false, className }: StatusBadgeProps) {
  const config = STATE_CONFIG[state];
  const Icon = config.icon;
  const label = PUBLIC_STATE_LABELS[state];

  return (
    <span
      data-state-code={state}
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium whitespace-nowrap",
        config.className,
        className,
      )}
    >
      <Icon className="size-3.5 shrink-0" aria-hidden="true" />
      <span>{label}</span>
      {showCode ? <span className="font-mono text-[10px] opacity-75">({state})</span> : null}
    </span>
  );
}
