import { RouterProvider } from "@tanstack/react-router";
import { AppProviders } from "@/providers/AppProviders";
import { appRouter } from "@/routes/router";

export function App() {
  return (
    <AppProviders>
      <RouterProvider router={appRouter} />
    </AppProviders>
  );
}
