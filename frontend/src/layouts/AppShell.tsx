import * as React from "react";
import { Link, useRouterState } from "@tanstack/react-router";
import { ChevronDown, FlaskConical, LogOut, Menu, RefreshCw, ShieldCheck, X } from "lucide-react";
import { Breadcrumbs, type BreadcrumbItem } from "@/components/shared/Breadcrumbs";
import { MockModeBanner } from "@/components/shared/MockModeBanner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { getFrontendConfig } from "@/config/env";
import { getNavigationForRole, NAV_SECTION_LABELS, type NavItem } from "@/config/navigation";
import { MOCK_EXPEDIENTS } from "@/fixtures/mock-contracts";
import { cn } from "@/lib/utils";
import { useSimulatedSession } from "@/providers/SimulatedSessionContext";
import { HUMAN_ROLES, HUMAN_ROLE_LABELS, type HumanRole } from "@/types/contracts";

function DocuFlowMark() {
  return (
    <div className="flex items-center gap-2.5">
      <div className="flex size-8 items-center justify-center rounded-md border border-sky-400/30 bg-brand-700 shadow-xs">
        <svg viewBox="0 0 24 24" className="size-4.5" fill="none" aria-hidden="true">
          <path
            d="M6 4.5H14.5L18.5 8.5V19.5H6V4.5Z"
            stroke="#F8FAFC"
            strokeWidth="1.75"
            strokeLinejoin="round"
          />
          <path d="M14.5 4.5V8.5H18.5" stroke="#38BDF8" strokeWidth="1.75" strokeLinejoin="round" />
          <path
            d="M9 12.5H15.5M9 15.75H13.5"
            stroke="#CBD5E1"
            strokeWidth="1.75"
            strokeLinecap="round"
          />
        </svg>
      </div>
      <div className="leading-tight">
        <span className="block font-display text-sm font-bold tracking-tight text-ink-inverse">
          DocuFlow AI
        </span>
        <span className="block font-mono text-[10px] tracking-wide text-ink-sidebar-muted">
          v1.0.0 · Marca provisional
        </span>
      </div>
    </div>
  );
}

function buildBreadcrumbs(pathname: string): BreadcrumbItem[] {
  const segments = pathname.split("/").filter(Boolean);
  const items: BreadcrumbItem[] = [{ label: "Inicio", to: "/" }];
  if (segments.length === 0) {
    return items;
  }

  const labels: Record<string, string> = {
    expedients: "Expedientes",
    review: "Centro de revisión",
    dashboard: "Dashboard",
    automation: "RPA y Notificaciones",
    admin: "Administración",
    assignments: "Sin asignar (E08)",
    users: "Usuarios (E07)",
    audit: "Auditoría (E09)",
    login: "Acceso y sesión",
    "design-system": "Design System",
  };

  let acc = "";
  segments.forEach((seg, idx) => {
    acc += `/${seg}`;
    const isLast = idx === segments.length - 1;
    const matchedExpedient =
      segments[idx - 1] === "expedients" ? MOCK_EXPEDIENTS.find((e) => e.id === seg) : undefined;
    items.push({
      label: matchedExpedient?.code ?? labels[seg] ?? seg,
      to: isLast || seg === "admin" ? undefined : acc,
    });
  });

  return items;
}

export interface AppShellProps {
  children: React.ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const [mobileNavOpen, setMobileNavOpen] = React.useState(false);
  const { actor, role, hasInMemoryToken, switchRole, simulateLogout, restoreDemoSession } =
    useSimulatedSession();
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  const navItems = React.useMemo(() => getNavigationForRole(role), [role]);
  const config = React.useMemo(() => getFrontendConfig(), []);
  const breadcrumbs = React.useMemo(() => buildBreadcrumbs(pathname), [pathname]);

  const sections: NavItem["section"][] = ["OPERACION", "ADMINISTRACION", "FUNDACION"];

  const renderNavLinks = (onNavigate?: () => void) => (
    <nav aria-label="Navegación principal" className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
      {sections.map((section) => {
        const items = navItems.filter((item) => item.section === section);
        if (items.length === 0) {
          return null;
        }
        return (
          <div key={section} className="space-y-1">
            <p className="px-2.5 pb-1 font-mono text-[10px] font-semibold uppercase tracking-widest text-ink-sidebar-muted">
              {NAV_SECTION_LABELS[section]}
            </p>
            <ul className="space-y-0.5">
              {items.map((item) => {
                const Icon = item.icon;
                const isActive =
                  item.to === "/"
                    ? pathname === "/"
                    : pathname === item.to || pathname.startsWith(`${item.to}/`);

                return (
                  <li key={item.id}>
                    <Link
                      to={item.to}
                      onClick={onNavigate}
                      aria-current={isActive ? "page" : undefined}
                      className={cn(
                        "group flex items-center justify-between gap-2 rounded-md px-2.5 py-2 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400",
                        isActive
                          ? "bg-sidebar-elevated text-ink-inverse border-l-2 border-sky-400 rounded-l-none pl-2"
                          : "text-ink-sidebar hover:bg-sidebar-elevated/60 hover:text-ink-inverse",
                      )}
                    >
                      <span className="flex items-center gap-2.5 min-w-0">
                        <Icon
                          className={cn(
                            "size-4 shrink-0",
                            isActive
                              ? "text-sky-300"
                              : "text-ink-sidebar-muted group-hover:text-sky-200",
                          )}
                          aria-hidden="true"
                        />
                        <span className="truncate">{item.label}</span>
                      </span>
                      {item.targetUnit !== "IMP-006" ? (
                        <span className="rounded bg-white/8 px-1.5 py-0.5 font-mono text-[10px] text-ink-sidebar-muted shrink-0">
                          {item.targetUnit.split(" ")[0]}
                        </span>
                      ) : null}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        );
      })}
    </nav>
  );

  return (
    <div className="min-h-screen bg-canvas text-ink flex">
      <a href="#main-content" className="skip-link">
        Saltar al contenido principal
      </a>

      {/* Desktop Persistent Sidebar */}
      <aside
        aria-label="Barra lateral de navegación"
        className="hidden lg:flex lg:w-[276px] lg:shrink-0 lg:flex-col bg-sidebar text-ink-sidebar border-r border-sidebar-border"
      >
        <div className="flex h-[60px] items-center justify-between border-b border-sidebar-border px-4">
          <Link
            to="/"
            className="focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400 rounded-sm"
          >
            <DocuFlowMark />
          </Link>
        </div>

        {renderNavLinks()}

        <div className="border-t border-sidebar-border p-3.5 space-y-2 text-xs">
          <div className="flex items-center justify-between text-ink-sidebar-muted">
            <span className="font-mono text-[10px] uppercase tracking-wider">Contrato HTTP</span>
            <span className="font-mono text-[11px] text-sky-300">
              OpenAPI v{config.contractVersion}
            </span>
          </div>
          <div className="flex items-center justify-between text-ink-sidebar-muted">
            <span className="font-mono text-[10px] uppercase tracking-wider">Zona D06</span>
            <span className="font-mono text-[11px] text-ink-sidebar">{config.timezone}</span>
          </div>
        </div>
      </aside>

      {/* Mobile / Narrow Viewport Drawer */}
      {mobileNavOpen ? (
        <div
          className="fixed inset-0 z-50 flex lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Menú de navegación"
        >
          <div
            className="fixed inset-0 bg-slate-950/50"
            onClick={() => setMobileNavOpen(false)}
            aria-hidden="true"
          />
          <div className="relative flex w-72 max-w-[85vw] flex-col bg-sidebar text-ink-sidebar shadow-lg">
            <div className="flex h-[60px] items-center justify-between border-b border-sidebar-border px-4">
              <DocuFlowMark />
              <button
                type="button"
                aria-label="Cerrar menú de navegación"
                onClick={() => setMobileNavOpen(false)}
                className="rounded-md p-1.5 text-ink-sidebar-muted hover:bg-sidebar-elevated hover:text-ink-inverse cursor-pointer"
              >
                <X className="size-5" aria-hidden="true" />
              </button>
            </div>
            {renderNavLinks(() => setMobileNavOpen(false))}
          </div>
        </div>
      ) : null}

      {/* Main Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-[60px] items-center justify-between gap-3 border-b border-hairline bg-surface/95 px-4 backdrop-blur-xs lg:px-6">
          <div className="flex items-center gap-3 min-w-0">
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden"
              aria-label="Abrir menú de navegación"
              aria-expanded={mobileNavOpen}
              onClick={() => setMobileNavOpen(true)}
            >
              <Menu className="size-5" aria-hidden="true" />
            </Button>
            <div className="hidden sm:block min-w-0">
              <Breadcrumbs items={breadcrumbs} />
            </div>
            <span className="sm:hidden font-display text-sm font-bold text-ink">DocuFlow AI</span>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            <Tooltip>
              <TooltipTrigger asChild>
                <Badge variant="mock" className="hidden md:inline-flex cursor-help">
                  <FlaskConical className="size-3" aria-hidden="true" />
                  Sesión simulada
                </Badge>
              </TooltipTrigger>
              <TooltipContent>
                Autenticación definitiva diferida a IMP-009. La autorización real la aplica siempre
                FastAPI en cada solicitud (D03).
              </TooltipContent>
            </Tooltip>

            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  variant="outline"
                  size="sm"
                  aria-label="Cambiar rol simulado o contexto de sesión"
                  className="gap-2"
                >
                  <ShieldCheck className="size-4 text-brand-700" aria-hidden="true" />
                  <span className="max-w-[140px] truncate font-medium">
                    {HUMAN_ROLE_LABELS[role]}
                  </span>
                  <ChevronDown className="size-3.5 text-ink-muted" aria-hidden="true" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-64">
                <DropdownMenuLabel>Contexto de sesión (MOCK)</DropdownMenuLabel>
                <div className="px-2.5 py-1.5 text-xs text-ink-secondary space-y-0.5">
                  <p className="font-medium text-ink">{actor.displayName}</p>
                  <p className="font-mono text-[11px] text-ink-muted">
                    Token RAM (D03): {hasInMemoryToken ? "Activo (15 min)" : "Limpio"}
                  </p>
                </div>
                <DropdownMenuSeparator />
                <DropdownMenuLabel>Simular rol contractual</DropdownMenuLabel>
                <DropdownMenuRadioGroup
                  value={role}
                  onValueChange={(next) => switchRole(next as HumanRole)}
                >
                  {HUMAN_ROLES.map((r) => (
                    <DropdownMenuRadioItem key={r} value={r}>
                      {HUMAN_ROLE_LABELS[r]}
                    </DropdownMenuRadioItem>
                  ))}
                </DropdownMenuRadioGroup>
                <DropdownMenuSeparator />
                {hasInMemoryToken ? (
                  <DropdownMenuItem onSelect={simulateLogout}>
                    <LogOut className="size-4 text-ink-muted" aria-hidden="true" />
                    Simular cierre de sesión (limpia RAM/caché)
                  </DropdownMenuItem>
                ) : (
                  <DropdownMenuItem onSelect={() => restoreDemoSession()}>
                    <RefreshCw className="size-4 text-ink-muted" aria-hidden="true" />
                    Restaurar sesión simulada
                  </DropdownMenuItem>
                )}
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </header>

        <div className="border-b border-amber-200/80 bg-amber-50/50 px-4 py-2 lg:px-6">
          <MockModeBanner
            compact
            className="border-0 bg-transparent p-0"
            contextLabel={`Entorno de fundación IMP-006 · Rol simulado: ${HUMAN_ROLE_LABELS[role]} · API configurada: ${config.apiPublicBaseUrl || "(mismo origen)"} · Sin integración backend activa.`}
          />
        </div>

        <main
          id="main-content"
          tabIndex={-1}
          className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-6 lg:px-8 lg:py-7 focus:outline-none"
        >
          {children}
        </main>
      </div>
    </div>
  );
}
