import type { LucideIcon } from "lucide-react";
import {
  BarChart3,
  Bot,
  ClipboardCheck,
  FileStack,
  LayoutDashboard,
  ScrollText,
  UserCheck,
  UserCog,
  Users,
} from "lucide-react";
import type { HumanRole } from "@/types/contracts";

export interface NavItem {
  id: string;
  label: string;
  to: string;
  icon: LucideIcon;
  section: "OPERACION" | "ADMINISTRACION" | "CUENTA";
  allowedRoles: readonly HumanRole[];
  isSimulatedFeature: boolean;
  description: string;
}

/**
 * Navigation strictly aligned to docs/domain/authorization-matrix.md (v1.0.0)
 * and approved MVP modules. Uses clear business language without internal IDs.
 */
export const APP_NAVIGATION: readonly NavItem[] = [
  {
    id: "overview",
    label: "Inicio",
    to: "/",
    icon: LayoutDashboard,
    section: "OPERACION",
    allowedRoles: ["SOLICITANTE", "EVALUADOR", "ADMINISTRADOR"],
    isSimulatedFeature: false,
    description: "Resumen de tu espacio de trabajo y accesos autorizados",
  },
  {
    id: "expedients",
    label: "Expedientes",
    to: "/expedients",
    icon: FileStack,
    section: "OPERACION",
    allowedRoles: ["SOLICITANTE", "EVALUADOR", "ADMINISTRADOR"],
    isSimulatedFeature: false,
    description: "Catálogo de trámites, creación de borradores y gestión documental real",
  },
  {
    id: "review",
    label: "Centro de revisión",
    to: "/review",
    icon: ClipboardCheck,
    section: "OPERACION",
    allowedRoles: ["EVALUADOR", "ADMINISTRADOR"],
    isSimulatedFeature: false,
    description: "Revisión de extracciones, validaciones y decisión de expedientes asignados",
  },
  {
    id: "dashboard",
    label: "Dashboard",
    to: "/dashboard",
    icon: BarChart3,
    section: "OPERACION",
    allowedRoles: ["EVALUADOR", "ADMINISTRADOR"],
    isSimulatedFeature: false,
    description: "Indicadores agregados según el alcance autorizado para tu rol",
  },
  {
    id: "automation",
    label: "Automatización y notificaciones",
    to: "/automation",
    icon: Bot,
    section: "ADMINISTRACION",
    allowedRoles: ["ADMINISTRADOR"],
    isSimulatedFeature: false,
    description: "Supervisión de cola de registro automatizado y notificaciones",
  },
  {
    id: "assignments",
    label: "Asignaciones pendientes",
    to: "/admin/assignments",
    icon: UserCog,
    section: "ADMINISTRACION",
    allowedRoles: ["ADMINISTRADOR"],
    isSimulatedFeature: false,
    description: "Cola operativa de expedientes sin evaluador asignado y reasignaciones",
  },
  {
    id: "users",
    label: "Usuarios",
    to: "/admin/users",
    icon: Users,
    section: "ADMINISTRACION",
    allowedRoles: ["ADMINISTRADOR"],
    isSimulatedFeature: false,
    description: "Gestión administrativa de cuentas registradas en la plataforma",
  },
  {
    id: "audit",
    label: "Auditoría",
    to: "/admin/audit",
    icon: ScrollText,
    section: "ADMINISTRACION",
    allowedRoles: ["ADMINISTRADOR"],
    isSimulatedFeature: false,
    description: "Trazabilidad administrativa de operaciones y eventos del sistema",
  },
  {
    id: "profile",
    label: "Mi perfil",
    to: "/profile",
    icon: UserCheck,
    section: "CUENTA",
    allowedRoles: ["SOLICITANTE", "EVALUADOR", "ADMINISTRADOR"],
    isSimulatedFeature: false,
    description: "Información de tu cuenta autenticada y estado de sesión",
  },
];

export function getNavigationForRole(role: HumanRole): NavItem[] {
  return APP_NAVIGATION.filter((item) => item.allowedRoles.includes(role));
}

export const NAV_SECTION_LABELS: Record<NavItem["section"], string> = {
  OPERACION: "Operación documental",
  ADMINISTRACION: "Administración y control",
  CUENTA: "Cuenta y sesión",
};

const ROUTE_ROLE_RULES: readonly { prefix: string; allowedRoles: readonly HumanRole[] }[] = [
  { prefix: "/expedients/new", allowedRoles: ["SOLICITANTE"] },
  { prefix: "/review", allowedRoles: ["EVALUADOR", "ADMINISTRADOR"] },
  { prefix: "/dashboard", allowedRoles: ["EVALUADOR", "ADMINISTRADOR"] },
  { prefix: "/automation", allowedRoles: ["ADMINISTRADOR"] },
  { prefix: "/admin", allowedRoles: ["ADMINISTRADOR"] },
];

export function canRoleAccessPath(role: HumanRole, pathname: string): boolean {
  const normalized = pathname.trim() || "/";
  if (normalized === "/login") {
    return false;
  }
  for (const rule of ROUTE_ROLE_RULES) {
    if (normalized === rule.prefix || normalized.startsWith(`${rule.prefix}/`)) {
      return rule.allowedRoles.includes(role);
    }
  }
  return true;
}

export function isSimulatedFeaturePath(pathname: string): boolean {
  const normalized = pathname.trim() || "/";
  return normalized === "/design-system";
}
