import { Suspense } from "react";
import { MiPanelView } from "@/modules/prevalidacion/components/MiPanelView";

export default function MiPanelPage() {
  return (
    <Suspense fallback={null}>
      <MiPanelView />
    </Suspense>
  );
}
