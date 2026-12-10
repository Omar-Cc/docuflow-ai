import * as React from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { KeyRound, ShieldCheck } from "lucide-react";
import { PageHeader } from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { useSimulatedSession } from "@/providers/SimulatedSessionContext";
import { loginRequestSchema } from "@/schemas/contracts";
import { HUMAN_ROLE_LABELS, type LoginRequest } from "@/types/contracts";

export function LoginPreviewPage() {
  const { role, hasInMemoryToken, restoreDemoSession, simulateLogout } = useSimulatedSession();
  const [validationNotice, setValidationNotice] = React.useState<string | null>(null);

  const form = useForm<LoginRequest>({
    resolver: zodResolver(loginRequestSchema),
    defaultValues: {
      login: "",
      password: "",
    },
  });

  const handlePreviewSubmit = (values: LoginRequest) => {
    restoreDemoSession();
    setValidationNotice(
      `Esquema LoginRequest válido para "${values.login}". La autenticación real POST /api/v1/auth/login (Argon2id + JWT 900s en RAM) se conectará en IMP-009.`,
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="MOD-01 · D03 · Placeholder IMP-009"
        title="Acceso y contexto de sesión (Base D03)"
        description="Preparación de formulario tipado (React Hook Form + Zod) y almacén de JWT exclusivamente en memoria (sin localStorage ni refresh token). La integración definitiva con backend corresponde a IMP-009."
        badge={<Badge variant="mock">SIN AUTH REAL · IMP-009</Badge>}
      />

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <KeyRound className="size-4 text-brand-700" aria-hidden="true" />
              Formulario contractual LoginRequest
            </CardTitle>
            <CardDescription>
              Valida los campos requeridos por OpenAPI v1.0.0 sin enviar credenciales a red.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Form {...form}>
              <form
                onSubmit={form.handleSubmit(handlePreviewSubmit)}
                className="space-y-4"
                noValidate
              >
                <FormField
                  control={form.control}
                  name="login"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Usuario</FormLabel>
                      <FormControl>
                        <Input
                          autoComplete="username"
                          placeholder="solicitante.sintetico"
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="password"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Contraseña</FormLabel>
                      <FormControl>
                        <Input
                          type="password"
                          autoComplete="current-password"
                          placeholder="••••••••"
                          {...field}
                        />
                      </FormControl>
                      <FormDescription>
                        Solo validación de esquema local. No usar contraseñas reales en desarrollo.
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <div className="flex flex-wrap gap-2">
                  <Button type="submit">Validar formulario (simulado)</Button>
                  <Button type="button" variant="outline" onClick={simulateLogout}>
                    Limpiar token RAM y caché
                  </Button>
                </div>
              </form>
            </Form>

            {validationNotice ? (
              <Alert variant="info" className="mt-4">
                <ShieldCheck className="size-4" aria-hidden="true" />
                <AlertTitle>Validación local completada</AlertTitle>
                <AlertDescription>{validationNotice}</AlertDescription>
              </Alert>
            ) : null}
          </CardContent>
        </Card>

        <Card className="lg:col-span-6">
          <CardHeader>
            <CardTitle>Política de sesión D03 verificada en cliente</CardTitle>
            <CardDescription>Estado actual del almacén en memoria.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-ink-secondary">
            <div className="rounded-md border border-hairline bg-surface-subtle p-3.5 font-mono text-xs space-y-1">
              <p>Rol simulado: {HUMAN_ROLE_LABELS[role]}</p>
              <p>
                Token en memoria RAM: {hasInMemoryToken ? "PRESENTE (placeholder dev)" : "VACÍO"}
              </p>
              <p>Persistencia localStorage/sessionStorage: PROHIBIDA</p>
              <p>Vigencia nominal D03: 900 segundos (15 min), sin refresh token</p>
            </div>
            <p>
              Al cerrar sesión o cambiar de rol simulado, la aplicación ejecuta{" "}
              <code className="font-mono text-xs">sessionTokenStore.clear()</code> y{" "}
              <code className="font-mono text-xs">queryClient.clear()</code> para evitar fugas de
              caché entre actores.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
