import { useEffect, useState } from "react";
import { api } from "@/lib/api/client";
import { type ApiStatus, statusLabel } from "@/lib/api/status";

// Page provisoire de l'étape 0, sans style : l'interface sera conçue à l'étape 1.
export default function App() {
  const [status, setStatus] = useState<ApiStatus>("chargement");

  useEffect(() => {
    api
      .GET("/health")
      .then(({ data }) => setStatus(data?.status === "ok" ? "ok" : "injoignable"))
      .catch(() => setStatus("injoignable"));
  }, []);

  return (
    <main>
      <h1>EduSmart ENSPD</h1>
      <p role="status" data-status={status}>
        {statusLabel(status)}
      </p>
    </main>
  );
}
