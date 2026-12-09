import * as React from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { ClipboardCheck } from "lucide-react";
import { PageHeader, RoleGuard } from "@/components/shared";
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { reviewRequestSchema } from "@/schemas/contracts";
import type { ReviewRequest } from "@/types/contracts";

export function ReviewCenterPage() {
  const [validatedPreview, setValidatedPreview] = React.useState<string | null>(null);

  const form = useForm<ReviewRequest>({
    resolver: zodResolver(reviewRequestSchema),
    defaultValues: {
      revisionId: "00000000-0000-4000-8000-000000000202",
      inputSeq: 1,
      decision: "OBSERVE",
      reason: "",
    },
  });

  const onSubmit = (values: ReviewRequest) => {
    setValidatedPreview(
      `Validación Zod OK (${values.decision}). En IMP-020 enviará POST /api/v1/expedients/{id}/review con If-Match e Idempotency-Key.`,
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="MOD-05 / MOD-06 · Placeholder IMP-018 e IMP-020"
        title="Centro de revisión documental"
        description="Área reservada a Evaluador asignado y Administrador con alcance asignado. En IMP-006 se expone únicamente la estructura visual y la validación Zod contractual de RN-013 sin lógica de aprobación real."
        badge={<Badge variant="mock">PLACEHOLDER IMP-018 / IMP-020</Badge>}
      />

      <RoleGuard
        allowedRoles={["EVALUADOR", "ADMINISTRADOR"]}
        resourceLabel="Centro de revisión documental (/review)"
      >
        <div className="grid gap-6 lg:grid-cols-12">
          <Card className="lg:col-span-7">
            <CardHeader>
              <CardTitle>Contrato de decisión humana (RN-011 / RN-012 / RN-013)</CardTitle>
              <CardDescription>
                Demostración de formulario React Hook Form + Zod (`reviewRequestSchema`) sin envío
                HTTP ni mutación real.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Form {...form}>
                <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4" noValidate>
                  <FormField
                    control={form.control}
                    name="decision"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Tipo de decisión contractual</FormLabel>
                        <Select value={field.value} onValueChange={field.onChange}>
                          <FormControl>
                            <SelectTrigger>
                              <SelectValue placeholder="Selecciona una decisión" />
                            </SelectTrigger>
                          </FormControl>
                          <SelectContent>
                            <SelectItem value="APPROVE">
                              APPROVE — Aprobar (crea tarea RPA)
                            </SelectItem>
                            <SelectItem value="OBSERVE">
                              OBSERVE — Observar (motivo obligatorio)
                            </SelectItem>
                            <SelectItem value="REJECT">
                              REJECT — Rechazar (terminal, motivo obligatorio)
                            </SelectItem>
                          </SelectContent>
                        </Select>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={form.control}
                    name="reason"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Razón humana (obligatoria para OBSERVE y REJECT)</FormLabel>
                        <FormControl>
                          <Input
                            placeholder="Ej. Sustituir DOC-R02 por comprobante legible..."
                            {...field}
                            value={field.value ?? ""}
                          />
                        </FormControl>
                        <FormDescription>
                          RN-013 rechaza decisiones OBSERVE o REJECT con razón vacía o solo
                          espacios.
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <Button type="submit">Validar esquema Zod (sin envío real)</Button>
                </form>
              </Form>

              {validatedPreview ? (
                <Alert variant="success" className="mt-4">
                  <ClipboardCheck className="size-4" aria-hidden="true" />
                  <AlertTitle>Validación local completada</AlertTitle>
                  <AlertDescription>{validatedPreview}</AlertDescription>
                </Alert>
              ) : null}
            </CardContent>
          </Card>

          <Card className="lg:col-span-5">
            <CardHeader>
              <CardTitle>Capacidades diferidas a IMP-018 / IMP-020</CardTitle>
              <CardDescription>Fuera de alcance de IMP-006.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2.5 text-sm text-ink-secondary">
              <p>• Visor sincronizado documento ↔ campos extraídos E04 con resaltado de página.</p>
              <p>
                • Corrección append-only (`PATCH /api/v1/extractions/{"{id}"}`) y revalidación RN.
              </p>
              <p>• Registro explícito de revisión de alerta de duplicidad `RN-R06`.</p>
              <p>
                • Transacción atómica `APROBADO → PENDIENTE_REGISTRO` con tarea RPA (D02 / IMP-019).
              </p>
            </CardContent>
          </Card>
        </div>
      </RoleGuard>
    </div>
  );
}
