"use client";

import dynamic from "next/dynamic";
import { Suspense } from "react";
import PageShell from "@/components/shell/PageShell";

// People (the sidebar still says Customers): 3D funnel and globe with a right-side panel. Browser-only (WebGL).
// Mockup: docs/mockups/people-v2.html. The old per-city table moved into the globe (country zoom, Likely buyers by city).
const People = dynamic(() => import("@/components/people/People"), {
  ssr: false,
  loading: () => <div className="flex flex-1 items-center justify-center text-muted">Loading customers...</div>,
});

export default function CustomersPage() {
  return (
    <PageShell crumbs={[{ label: "Customers" }]} fill>
      <Suspense fallback={null}>
        <People />
      </Suspense>
    </PageShell>
  );
}
