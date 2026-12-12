"use client";

import { useEffect, useState } from "react";

type Status = "checking" | "online" | "offline";

export default function ApiStatus() {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? (process.env.NODE_ENV === "development" ? "http://localhost:8000" : "");
  const [status, setStatus] = useState<Status>(baseUrl ? "checking" : "offline");

  useEffect(() => {
    if (!baseUrl) return;
    const controller = new AbortController();

    fetch(`${baseUrl}/api/v1/ready`, { cache: "no-store", signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error("API returned an error");
        setStatus("online");
      })
      .catch(() => {
        if (!controller.signal.aborted) setStatus("offline");
      });

    return () => controller.abort();
  }, [baseUrl]);

  const label = status === "online" ? "API connected" : status === "checking" ? "Checking API" : baseUrl ? "API offline" : "API not deployed";

  return (
    <div className={`api-status api-status--${status}`} role="status" aria-live="polite">
      <span className="status-dot" />
      <span>{label}</span>
    </div>
  );
}
