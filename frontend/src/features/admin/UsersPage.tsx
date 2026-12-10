import * as React from "react";
import {
  AlertCircle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Edit3,
  Loader2,
  RefreshCw,
  Search,
  UserPlus,
} from "lucide-react";
import type { ListUsersParams } from "@/api/endpoints";
import { isApiError } from "@/api/errors";
import { DataTable, PageHeader, RoleGuard, type DataTableColumn } from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { generateClientIdempotencyKey } from "@/features/intake";
import { buildStrongEtag, formatLimaDateTime } from "@/lib/formatters";
import { userCreateRequestSchema, userUpdateRequestSchema } from "@/schemas/contracts";
import {
  HUMAN_ROLE_LABELS,
  HUMAN_ROLES,
  type HumanRole,
  type UserAdminView,
} from "@/types/contracts";
import { useCreateUserMutation, useUpdateUserMutation, useUsersQuery } from "./hooks";

function formatAdminError(err: unknown): string {
  if (isApiError(err)) {
    return err.correlationId
      ? `${err.message} (HTTP ${err.status} · Ref: ${err.correlationId})`
      : `${err.message} (HTTP ${err.status})`;
  }
  return err instanceof Error ? err.message : "No se pudo completar la operación.";
}

export function UsersPage() {
  const [roleFilter, setRoleFilter] = React.useState<HumanRole | "ALL">("ALL");
  const [activeFilter, setActiveFilter] = React.useState<"ALL" | "ACTIVE" | "INACTIVE">("ALL");
  const [searchDraft, setSearchDraft] = React.useState("");
  const [appliedQuery, setAppliedQuery] = React.useState("");
  const [cursorStack, setCursorStack] = React.useState<(string | undefined)[]>([undefined]);
  const currentCursor = cursorStack[cursorStack.length - 1];

  const listParams = React.useMemo<ListUsersParams>(() => {
    const params: ListUsersParams = { limit: 15 };
    if (currentCursor) params.cursor = currentCursor;
    if (roleFilter !== "ALL") params.role = roleFilter;
    if (activeFilter === "ACTIVE") params.isActive = true;
    if (activeFilter === "INACTIVE") params.isActive = false;
    if (appliedQuery.trim() !== "") params.q = appliedQuery.trim();
    return params;
  }, [activeFilter, appliedQuery, currentCursor, roleFilter]);

  const usersQuery = useUsersQuery(listParams);
  const createMutation = useCreateUserMutation();
  const updateMutation = useUpdateUserMutation();

  const [notice, setNotice] = React.useState<string | null>(null);

  // Create user modal state
  const [createOpen, setCreateOpen] = React.useState(false);
  const [createLogin, setCreateLogin] = React.useState("");
  const [createDisplayName, setCreateDisplayName] = React.useState("");
  const [createEmail, setCreateEmail] = React.useState("");
  const [createRole, setCreateRole] = React.useState<HumanRole>("SOLICITANTE");
  const [createPassword, setCreatePassword] = React.useState("");
  const [createError, setCreateError] = React.useState<string | null>(null);

  // Edit user modal state
  const [editTarget, setEditTarget] = React.useState<UserAdminView | null>(null);
  const [editDisplayName, setEditDisplayName] = React.useState("");
  const [editEmail, setEditEmail] = React.useState("");
  const [editRole, setEditRole] = React.useState<HumanRole>("SOLICITANTE");
  const [editActive, setEditActive] = React.useState(true);
  const [editError, setEditError] = React.useState<string | null>(null);

  const openCreateModal = () => {
    setCreateError(null);
    setCreateLogin("");
    setCreateDisplayName("");
    setCreateEmail("");
    setCreateRole("SOLICITANTE");
    setCreatePassword("");
    setCreateOpen(true);
  };

  const openEditModal = (user: UserAdminView) => {
    setEditError(null);
    setEditTarget(user);
    setEditDisplayName(user.displayName);
    setEditEmail(user.email ?? "");
    setEditRole(user.role);
    setEditActive(user.isActive);
  };

  const handleCreateSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setCreateError(null);
    setNotice(null);

    const parsed = userCreateRequestSchema.safeParse({
      login: createLogin.trim(),
      displayName: createDisplayName.trim(),
      email: createEmail.trim() === "" ? null : createEmail.trim(),
      role: createRole,
      initialPassword: createPassword,
    });

    if (!parsed.success) {
      setCreateError(parsed.error.issues[0]?.message ?? "Revisa los campos del usuario.");
      return;
    }

    try {
      const created = await createMutation.mutateAsync({
        payload: parsed.data,
        idempotencyKey: generateClientIdempotencyKey(),
      });
      setCreateOpen(false);
      setNotice(
        `Usuario ${created.data.displayName} (${created.data.login}) creado con rol ${HUMAN_ROLE_LABELS[created.data.role]}.`,
      );
      void usersQuery.refetch();
    } catch (err) {
      setCreateError(formatAdminError(err));
    }
  };

  const handleEditSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!editTarget) return;
    setEditError(null);
    setNotice(null);

    const nextEmail = editEmail.trim() === "" ? null : editEmail.trim();
    const diff: {
      displayName?: string;
      email?: string | null;
      role?: HumanRole;
      isActive?: boolean;
    } = {};

    if (editDisplayName.trim() !== editTarget.displayName) {
      diff.displayName = editDisplayName.trim();
    }
    if (nextEmail !== editTarget.email) {
      diff.email = nextEmail;
    }
    if (editRole !== editTarget.role) {
      diff.role = editRole;
    }
    if (editActive !== editTarget.isActive) {
      diff.isActive = editActive;
    }

    const parsed = userUpdateRequestSchema.safeParse(diff);
    if (!parsed.success) {
      setEditError(parsed.error.issues[0]?.message ?? "No hay cambios válidos para guardar.");
      return;
    }

    try {
      const updated = await updateMutation.mutateAsync({
        userId: editTarget.id,
        payload: parsed.data,
        ifMatch: buildStrongEtag(editTarget.version),
        idempotencyKey: generateClientIdempotencyKey(),
      });
      setEditTarget(null);
      setNotice(
        `Usuario ${updated.data.displayName} actualizado (versión v${updated.data.version} · ${
          updated.data.isActive ? "Activo" : "Inactivo"
        }).`,
      );
      void usersQuery.refetch();
    } catch (err) {
      setEditError(formatAdminError(err));
      if (isApiError(err) && (err.isPreconditionFailed || err.isConflict)) {
        void usersQuery.refetch();
      }
    }
  };

  const items = usersQuery.data?.items ?? [];
  const nextCursor = usersQuery.data?.nextCursor ?? null;

  const columns: DataTableColumn<UserAdminView>[] = [
    {
      id: "login",
      header: "Cuenta",
      cell: (u) => (
        <div>
          <p className="font-medium text-ink">{u.displayName}</p>
          <p className="font-mono text-xs text-ink-muted">{u.login}</p>
          {u.email ? <p className="text-[11px] text-ink-secondary">{u.email}</p> : null}
        </div>
      ),
    },
    {
      id: "role",
      header: "Rol vigente",
      cell: (u) => <Badge variant="outline">{HUMAN_ROLE_LABELS[u.role]}</Badge>,
    },
    {
      id: "isActive",
      header: "Estado",
      cell: (u) =>
        u.isActive ? (
          <Badge variant="success">Activo</Badge>
        ) : (
          <Badge variant="destructive">Inactivo</Badge>
        ),
    },
    {
      id: "version",
      header: "ETag",
      cell: (u) => (
        <span className="font-mono text-xs text-ink-secondary">{buildStrongEtag(u.version)}</span>
      ),
    },
    {
      id: "createdAt",
      header: "Alta (Lima)",
      cell: (u) => (
        <span className="font-mono text-xs text-ink-secondary tabular-nums">
          {formatLimaDateTime(u.createdAt)}
        </span>
      ),
    },
    {
      id: "actions",
      header: "Acciones",
      align: "right",
      cell: (u) => (
        <Button
          type="button"
          size="sm"
          variant="outline"
          onClick={(e) => {
            e.stopPropagation();
            openEditModal(u);
          }}
        >
          <Edit3 className="size-3.5" aria-hidden="true" />
          Editar
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Administración de identidad"
        title="Administración de usuarios"
        description="Gestión administrativa de cuentas humanas (E07). Las contraseñas, hashes y tokens nunca se exponen; los cambios de rol o estado surten efecto inmediato (D03)."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={usersQuery.isFetching}
              onClick={() => void usersQuery.refetch()}
            >
              <RefreshCw
                className={`size-3.5 ${usersQuery.isFetching ? "animate-spin" : ""}`}
                aria-hidden="true"
              />
              Actualizar
            </Button>
            <Button type="button" size="sm" onClick={openCreateModal}>
              <UserPlus className="size-4" aria-hidden="true" />
              Nuevo usuario
            </Button>
          </div>
        }
      />

      <RoleGuard
        allowedRoles={["ADMINISTRADOR"]}
        resourceLabel="Gestión de usuarios (/admin/users)"
      >
        <div className="space-y-4">
          {notice ? (
            <Alert variant="success" role="status">
              <CheckCircle2 className="size-4" aria-hidden="true" />
              <AlertTitle>Operación registrada</AlertTitle>
              <AlertDescription className="text-xs">{notice}</AlertDescription>
            </Alert>
          ) : null}

          <Card>
            <CardContent className="pt-5">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  setCursorStack([undefined]);
                  setAppliedQuery(searchDraft.trim());
                }}
                className="grid gap-3 md:grid-cols-12"
              >
                <div className="md:col-span-5 flex gap-2">
                  <div className="relative flex-1">
                    <Search
                      className="pointer-events-none absolute top-2.5 left-3 size-4 text-ink-muted"
                      aria-hidden="true"
                    />
                    <Input
                      value={searchDraft}
                      onChange={(e) => setSearchDraft(e.target.value)}
                      placeholder="Buscar por login o nombre..."
                      className="pl-9"
                      aria-label="Buscar usuarios"
                    />
                  </div>
                  <Button type="submit" variant="secondary">
                    Buscar
                  </Button>
                </div>

                <div className="md:col-span-3">
                  <Select
                    value={roleFilter}
                    onValueChange={(v) => {
                      setCursorStack([undefined]);
                      setRoleFilter(v as HumanRole | "ALL");
                    }}
                  >
                    <SelectTrigger aria-label="Filtrar por rol">
                      <SelectValue placeholder="Rol" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="ALL">Todos los roles</SelectItem>
                      {HUMAN_ROLES.map((r) => (
                        <SelectItem key={r} value={r}>
                          {HUMAN_ROLE_LABELS[r]}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="md:col-span-3">
                  <Select
                    value={activeFilter}
                    onValueChange={(v) => {
                      setCursorStack([undefined]);
                      setActiveFilter(v as "ALL" | "ACTIVE" | "INACTIVE");
                    }}
                  >
                    <SelectTrigger aria-label="Filtrar por estado">
                      <SelectValue placeholder="Estado" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="ALL">Activos e inactivos</SelectItem>
                      <SelectItem value="ACTIVE">Solo activos</SelectItem>
                      <SelectItem value="INACTIVE">Solo inactivos</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="md:col-span-1 flex justify-end">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      setSearchDraft("");
                      setAppliedQuery("");
                      setRoleFilter("ALL");
                      setActiveFilter("ALL");
                      setCursorStack([undefined]);
                    }}
                  >
                    Limpiar
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <DataTable
            columns={columns}
            data={items}
            getRowKey={(u) => u.id}
            isLoading={usersQuery.isLoading}
            error={usersQuery.error}
            onRetry={() => void usersQuery.refetch()}
            emptyTitle="Sin usuarios encontrados"
            emptyDescription="Ajusta los filtros o crea una nueva cuenta humana autorizada."
            caption="El servidor impide escalada de privilegios y protege al último administrador activo."
          />

          {!usersQuery.isLoading &&
          !usersQuery.isError &&
          (cursorStack.length > 1 || nextCursor) ? (
            <div className="flex items-center justify-between rounded-lg border border-hairline bg-surface px-4 py-3 text-sm">
              <span className="text-xs text-ink-muted">
                Página <strong className="text-ink">{cursorStack.length}</strong>
              </span>
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={cursorStack.length <= 1 || usersQuery.isFetching}
                  onClick={() => setCursorStack((s) => s.slice(0, -1))}
                >
                  <ChevronLeft className="size-4" aria-hidden="true" />
                  Anterior
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={!nextCursor || usersQuery.isFetching}
                  onClick={() => {
                    if (nextCursor) setCursorStack((s) => [...s, nextCursor]);
                  }}
                >
                  Siguiente
                  <ChevronRight className="size-4" aria-hidden="true" />
                </Button>
              </div>
            </div>
          ) : null}
        </div>

        {/* Create User Dialog */}
        <Dialog open={createOpen} onOpenChange={setCreateOpen}>
          <DialogContent>
            <form onSubmit={(e) => void handleCreateSubmit(e)} className="space-y-4">
              <DialogHeader>
                <DialogTitle>Crear usuario</DialogTitle>
                <DialogDescription>
                  Registra una cuenta humana en DocuFlow AI. Sin registro público; toda alta queda
                  auditada (RN-020).
                </DialogDescription>
              </DialogHeader>

              <div className="space-y-3">
                <div className="space-y-1">
                  <Label htmlFor="create-user-login">Usuario (login)</Label>
                  <Input
                    id="create-user-login"
                    value={createLogin}
                    onChange={(e) => setCreateLogin(e.target.value)}
                    placeholder="Ej. evaluador.demo"
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="create-user-display">Nombre visible</Label>
                  <Input
                    id="create-user-display"
                    value={createDisplayName}
                    onChange={(e) => setCreateDisplayName(e.target.value)}
                    placeholder="Ej. Evaluador Demo"
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="create-user-email">Correo (opcional, para notificaciones)</Label>
                  <Input
                    id="create-user-email"
                    type="email"
                    value={createEmail}
                    onChange={(e) => setCreateEmail(e.target.value)}
                    placeholder="usuario@example.test"
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="create-user-role">Rol</Label>
                  <Select value={createRole} onValueChange={(v) => setCreateRole(v as HumanRole)}>
                    <SelectTrigger id="create-user-role">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {HUMAN_ROLES.map((r) => (
                        <SelectItem key={r} value={r}>
                          {HUMAN_ROLE_LABELS[r]}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="create-user-password">
                    Contraseña inicial (mín. 8 caracteres)
                  </Label>
                  <Input
                    id="create-user-password"
                    type="password"
                    value={createPassword}
                    onChange={(e) => setCreatePassword(e.target.value)}
                    placeholder="••••••••"
                  />
                </div>
              </div>

              {createError ? (
                <Alert variant="destructive" role="alert">
                  <AlertCircle className="size-4" aria-hidden="true" />
                  <AlertDescription className="text-xs">{createError}</AlertDescription>
                </Alert>
              ) : null}

              <DialogFooter>
                <Button type="button" variant="outline" onClick={() => setCreateOpen(false)}>
                  Cancelar
                </Button>
                <Button type="submit" disabled={createMutation.isPending}>
                  {createMutation.isPending ? (
                    <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                  ) : null}
                  Crear cuenta
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>

        {/* Edit User Dialog */}
        <Dialog
          open={Boolean(editTarget)}
          onOpenChange={(open) => {
            if (!open) setEditTarget(null);
          }}
        >
          <DialogContent>
            <form onSubmit={(e) => void handleEditSubmit(e)} className="space-y-4">
              <DialogHeader>
                <DialogTitle>Editar usuario ({editTarget?.login})</DialogTitle>
                <DialogDescription>
                  Actualización versionada con If-Match{" "}
                  {editTarget ? buildStrongEtag(editTarget.version) : ""}.
                </DialogDescription>
              </DialogHeader>

              <div className="space-y-3">
                <div className="space-y-1">
                  <Label htmlFor="edit-user-display">Nombre visible</Label>
                  <Input
                    id="edit-user-display"
                    value={editDisplayName}
                    onChange={(e) => setEditDisplayName(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="edit-user-email">Correo electrónico</Label>
                  <Input
                    id="edit-user-email"
                    type="email"
                    value={editEmail}
                    onChange={(e) => setEditEmail(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="edit-user-role">Rol</Label>
                  <Select value={editRole} onValueChange={(v) => setEditRole(v as HumanRole)}>
                    <SelectTrigger id="edit-user-role">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {HUMAN_ROLES.map((r) => (
                        <SelectItem key={r} value={r}>
                          {HUMAN_ROLE_LABELS[r]}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <label className="flex items-center gap-2 text-sm text-ink cursor-pointer pt-1">
                  <input
                    type="checkbox"
                    checked={editActive}
                    onChange={(e) => setEditActive(e.target.checked)}
                  />
                  Cuenta activa (desmarcar deshabilita el acceso desde la siguiente solicitud)
                </label>
              </div>

              {editError ? (
                <Alert variant="destructive" role="alert">
                  <AlertCircle className="size-4" aria-hidden="true" />
                  <AlertDescription className="text-xs">{editError}</AlertDescription>
                </Alert>
              ) : null}

              <DialogFooter>
                <Button type="button" variant="outline" onClick={() => setEditTarget(null)}>
                  Cancelar
                </Button>
                <Button type="submit" disabled={updateMutation.isPending}>
                  {updateMutation.isPending ? (
                    <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                  ) : null}
                  Guardar cambios
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </RoleGuard>
    </div>
  );
}
