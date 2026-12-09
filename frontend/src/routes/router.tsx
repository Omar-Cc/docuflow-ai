import {
  createRootRoute,
  createRoute,
  createRouter,
  Link,
  Outlet,
  type RouterHistory,
} from "@tanstack/react-router";
import { EmptyState, ErrorState } from "@/components/shared";
import { Button } from "@/components/ui/button";
import { AssignmentsPage } from "@/features/admin/AssignmentsPage";
import { AuditPage } from "@/features/admin/AuditPage";
import { UsersPage } from "@/features/admin/UsersPage";
import { LoginPreviewPage } from "@/features/auth/LoginPreviewPage";
import { AutomationCenterPage } from "@/features/automation/AutomationCenterPage";
import { DashboardPage } from "@/features/dashboard/DashboardPage";
import { DesignSystemPage } from "@/features/design-system/DesignSystemPage";
import { ExpedientDetailPage } from "@/features/expedients/ExpedientDetailPage";
import { ExpedientsPage } from "@/features/expedients/ExpedientsPage";
import { ReviewCenterPage } from "@/features/review/ReviewCenterPage";
import { OverviewPage } from "@/features/workspace/OverviewPage";
import { AppShell } from "@/layouts/AppShell";

function NotFoundView() {
  return (
    <EmptyState
      title="Ruta no encontrada (404)"
      description="La ruta solicitada no forma parte de los módulos aprobados de DocuFlow AI v1.0.0."
      action={
        <Button asChild>
          <Link to="/">Volver al inicio operativo</Link>
        </Button>
      }
    />
  );
}

function RouteErrorView({ error }: { error: unknown }) {
  return (
    <ErrorState
      title="Error inesperado al renderizar la ruta"
      error={error}
      message={
        error instanceof Error ? error.message : "Ocurrió un fallo de interfaz en esta vista."
      }
    />
  );
}

const rootRoute = createRootRoute({
  component: () => (
    <AppShell>
      <Outlet />
    </AppShell>
  ),
  notFoundComponent: NotFoundView,
  errorComponent: ({ error }) => <RouteErrorView error={error} />,
});

const indexRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/",
  component: OverviewPage,
});

const expedientsRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/expedients",
  component: ExpedientsPage,
});

const expedientDetailRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/expedients/$expedientId",
  component: function ExpedientDetailRouteComponent() {
    const { expedientId } = expedientDetailRoute.useParams();
    return <ExpedientDetailPage expedientId={expedientId} />;
  },
});

const reviewRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/review",
  component: ReviewCenterPage,
});

const dashboardRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/dashboard",
  component: DashboardPage,
});

const automationRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/automation",
  component: AutomationCenterPage,
});

const assignmentsRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/admin/assignments",
  component: AssignmentsPage,
});

const usersRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/admin/users",
  component: UsersPage,
});

const auditRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/admin/audit",
  component: AuditPage,
});

const loginRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/login",
  component: LoginPreviewPage,
});

const designSystemRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/design-system",
  component: DesignSystemPage,
});

export const routeTree = rootRoute.addChildren([
  indexRoute,
  expedientsRoute,
  expedientDetailRoute,
  reviewRoute,
  dashboardRoute,
  automationRoute,
  assignmentsRoute,
  usersRoute,
  auditRoute,
  loginRoute,
  designSystemRoute,
]);

export function createAppRouter(history?: RouterHistory) {
  return createRouter({
    routeTree,
    history,
    defaultPreload: "intent",
    defaultNotFoundComponent: NotFoundView,
  });
}

export const appRouter = createAppRouter();

declare module "@tanstack/react-router" {
  interface Register {
    router: typeof appRouter;
  }
}
