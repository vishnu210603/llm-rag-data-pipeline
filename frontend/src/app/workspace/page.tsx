import { Suspense } from "react";

import Workspace from "@/components/v2/Workspace";
import AppLoader from "@/components/v2/ui/AppLoader";

export default function WorkspacePage() {
  return (
    <Suspense
      fallback={
        <AppLoader
          message="Preparing your intelligence workspace"
        />
      }
    >
      <Workspace />
    </Suspense>
  );
}
