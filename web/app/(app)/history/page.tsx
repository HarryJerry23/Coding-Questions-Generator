"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Activity } from "lucide-react";
import { listAllRuns, RunSummary } from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PageHeader } from "@/components/PageHeader";

export default function HistoryPage() {
  const [runs, setRuns] = useState<RunSummary[] | null>(null);

  useEffect(() => {
    listAllRuns().then((r) => setRuns(r.runs)).catch(() => setRuns([]));
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader title="History" description="Every generation run across all projects, newest first." />

      {runs === null ? (
        <div className="space-y-2">{[0, 1, 2].map((i) => <Card key={i} className="h-16 animate-pulse" />)}</div>
      ) : runs.length === 0 ? (
        <Card className="p-10 text-center text-sm text-muted-foreground">
          No runs yet — generate a question to populate history.
        </Card>
      ) : (
        <div className="space-y-2">
          {runs.map((r) => (
            <Link key={r.run_id} href={`/projects/${r.project_id}/runs/${r.run_id}`} className="block">
              <Card className="flex items-center justify-between py-3 transition-colors hover:border-primary/50">
                <div className="flex min-w-0 items-center gap-3">
                  <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-muted text-muted-foreground">
                    <Activity className="h-4 w-4" />
                  </span>
                  <div className="min-w-0">
                    <div className="truncate text-sm font-medium">{r.use_case_title || "(use case unknown)"}</div>
                    <div className="truncate font-mono text-xs text-muted-foreground">
                      {r.project_id} · Q{(r.q_index ?? 0) + 1} · {r.toughness}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="hidden text-xs text-muted-foreground sm:inline">{r.ended_at?.slice(0, 16).replace("T", " ")}</span>
                  <Badge tone={r.status === "completed" ? "ok" : "bad"}>{r.status}</Badge>
                </div>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
