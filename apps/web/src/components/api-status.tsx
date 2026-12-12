"use client";

import { useEffect, useState } from "react";

type Status = "checking" | "online" | "offline";

export default function ApiStatus() {
  const [status, setStatus] = useState<Status>("checking");

  useEffect(() => {
    const controller = new AbortController();
    const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

    fetch(`${baseUrl}/api/v1/health`, { cache: "no-store", signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error("API returned an error");
        setStatus("online");
      })
      .catch(() => {
        if (!controller.signal.aborted) setStatus("offline");
      });

    return () => controller.abort();
  }, []);

  const label = status === "online" ? "API connected" : status === "checking" ? "Checking API" : "API offline";

  return (
    <div className={`api-status api-status--${status}`} role="status" aria-live="polite">
      <span className="status-dot" />
      <span>{label}</span>
    </div>
  );
}
