import type { LucideIcon } from "lucide-react";
import {
  BarChart3,
  Bot,
  ClipboardCheck,
  FileStack,
  KeyRound,
  LayoutDashboard,
  Palette,
  ScrollText,
  UserCog,
  Users,
} from "lucide-react";
import type { HumanRole } from "@/types/contracts";

export interface NavItem {
  id: string;
  label: string;
  to: string;
  icon: LucideIcon;
  section: "OPERACION" | "ADMINISTRACION" | "FUNDACION";
  allowedRoles: readonly HumanRole[];
  targetUnit: string;
  description: string;
}

/**
 * Navigation strictly aligned to docs/domain/authorization-matrix.md (v1.0.0)
 * and approved MVP modules MOD-01..MOD-12. No invented modules.
 */
export const APP_NAVIGATION: readonly NavItem[] = [
  {
    id: "overview",
    label: "Inicio operativo",
    to: "/",
    icon: LayoutDashboard,
    section: "OPERACION",
    allowedRoles: ["SOLICITANTE", "EVALUADOR", "ADMINISTRADOR"],
    targetUnit: "IMP-006",
    description: "Resumen de estado contractual, roles y acceso rápido",
  },
  {
    id: "expedients",
    label: "Expedientes",
    to: "/expedients",
    icon: FileStack,
    section: "OPERACION",
    allowedRoles: ["SOLICITANTE", "EVALUADOR", "ADMINISTRADOR"],
    targetUnit: "IMP-012",
    description: "Ingreso DF-01/DF-02, recuperación de borrador RF-005 (E02) y seguimiento",
  },
  {
    id: "review",
    label: "Centro de revisión",
    to: "/review",
    icon: ClipboardCheck,
    section: "OPERACION",
    allowedRoles: ["EVALUADOR", "ADMINISTRADOR"],
    targetUnit: "IMP-018 / IMP-020",
    description: "Extracciones IA (E04), validaciones RN, correcciones y decisión humana",
  },
  {
    id: "dashboard",
    label: "Dashboard",
    to: "/dashboard",
    icon: BarChart3,
    section: "OPERACION",
    allowedRoles: ["EVALUADOR", "ADMINISTRADOR"],
    targetUnit: "IMP-028",
    description: "Agregados por alcance ASSIGNED o GLOBAL",
  },
  {
    id: "automation",
    label: "RPA y Notificaciones",
    to: "/automation",
    icon: Bot,
    section: "ADMINISTRACION",
    allowedRoles: ["ADMINISTRADOR"],
    targetUnit: "IMP-026",
    description: "Cola UiPath Attended (E06), conciliación y notificaciones Resend/n8n (E05)",
  },
  {
    id: "assignments",
    label: "Sin asignar (E08)",
    to: "/admin/assignments",
    icon: UserCog,
    section: "ADMINISTRACION",
    allowedRoles: ["ADMINISTRADOR"],
    targetUnit: "IMP-027",
    description: "Vista mínima assignmentState=UNASSIGNED y reasignación auditada",
  },
  {
    id: "users",
    label: "Usuarios (E07)",
    to: "/admin/users",
    icon: Users,
    section: "ADMINISTRACION",
    allowedRoles: ["ADMINISTRADOR"],
    targetUnit: "IMP-027",
    description: "Alta, consulta y gestión de cuentas humanas sin exponer credenciales",
  },
  {
    id: "audit",
    label: "Auditoría (E09)",
    to: "/admin/audit",
    icon: ScrollText,
    section: "ADMINISTRACION",
    allowedRoles: ["ADMINISTRADOR"],
    targetUnit: "IMP-027",
    description: "Trazabilidad transaccional RN-020 y correlación de operaciones",
  },
  {
    id: "auth-preview",
    label: "Acceso y sesión",
    to: "/login",
    icon: KeyRound,
    section: "FUNDACION",
    allowedRoles: ["SOLICITANTE", "EVALUADOR", "ADMINISTRADOR"],
    targetUnit: "IMP-009",
    description: "Base UI de autenticación JWT en memoria (D03, 15 min, sin refresh)",
  },
  {
    id: "design-system",
    label: "Design System",
    to: "/design-system",
    icon: Palette,
    section: "FUNDACION",
    allowedRoles: ["SOLICITANTE", "EVALUADOR", "ADMINISTRADOR"],
    targetUnit: "IMP-006",
    description: "Tokens, 15 primitivos shadcn/ui, 11 estados y estados de interfaz",
  },
];

export function getNavigationForRole(role: HumanRole): NavItem[] {
  return APP_NAVIGATION.filter((item) => item.allowedRoles.includes(role));
}

export const NAV_SECTION_LABELS: Record<NavItem["section"], string> = {
  OPERACION: "Operación documental",
  ADMINISTRACION: "Administración y control",
  FUNDACION: "Fundación IMP-006",
};
