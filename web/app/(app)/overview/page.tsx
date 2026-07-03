"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { FolderKanban, CheckCircle2, Activity, Plus, ArrowRight } from "lucide-react";
import { DollarSign } from "lucide-react";
import { listProjects, listAllRuns, getUsage, ProjectSummary, RunSummary, UsageResponse } from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/PageHeader";

export default function Overview() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [usage, setUsage] = useState<UsageResponse | null>(null);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    Promise.all([listProjects().catch(() => ({ projects: [] })), listAllRuns().catch(() => ({ runs: [] }))])
      .then(([p, r]) => {
        setProjects(p.projects);
        setRuns(r.runs);
      })
      .finally(() => setLoaded(true));
    getUsage().then(setUsage).catch(() => setUsage(null));
  }, []);

  const completed = projects.reduce((a, p) => a + p.completed, 0);
  const stats = [
    { label: "Projects", value: projects.length, icon: FolderKanban },
    { label: "Completed questions", value: completed, icon: CheckCircle2 },
    { label: "Runs", value: runs.length, icon: Activity },
  ];

  return (
    <div className="space-y-8">
      <PageHeader
        title="Overview"
        description="Your content pipeline at a glance."
        actions={<Button asChild><Link href="/projects/new"><Plus className="h-4 w-4" /> New project</Link></Button>}
      />

      <div className="grid gap-4 sm:grid-cols-3">
        {stats.map((s) => (
          <Card key={s.label} className="flex items-center gap-4">
            <span className="flex h-11 w-11 items-center justify-center rounded-lg bg-gradient-to-br from-primary/20 to-accent/20 text-primary">
              <s.icon className="h-5 w-5" />
            </span>
            <div>
              <div className="text-2xl font-semibold">{loaded ? s.value : "—"}</div>
              <div className="text-xs text-muted-foreground">{s.label}</div>
            </div>
          </Card>
        ))}
      </div>

      <Card className="space-y-3">
        <div className="flex items-center gap-2">
          <DollarSign className="h-4 w-4 text-primary" />
          <h3 className="text-sm font-semibold">Usage &amp; cost</h3>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <div className="text-xl font-semibold">{usage ? usage.pipeline.total_tokens.toLocaleString() : "—"}</div>
            <div className="text-xs text-muted-foreground">Pipeline tokens</div>
          </div>
          <div>
            <div className="text-xl font-semibold">${usage ? usage.pipeline.cost_usd.toFixed(4) : "—"}</div>
            <div className="text-xs text-muted-foreground">Est. pipeline cost</div>
          </div>
          <div>
            <div className="text-xl font-semibold">
              {usage?.account && usage.account.usage != null ? `$${Number(usage.account.usage).toFixed(4)}` : "—"}
            </div>
            <div className="text-xs text-muted-foreground">Account credits used</div>
          </div>
          <div>
            <div className="text-xl font-semibold">
              {usage?.account && usage.account.limit_remaining != null
                ? `$${Number(usage.account.limit_remaining).toFixed(2)}`
                : usage?.account?.limit == null && usage?.account && !usage.account.error
                ? "∞"
                : "—"}
            </div>
            <div className="text-xs text-muted-foreground">Credits remaining</div>
          </div>
        </div>
        {usage?.account?.error && (
          <p className="text-xs text-warn">
            Account usage unavailable ({usage.account.error}) — check the OpenRouter API key in the backend
            <code className="font-mono"> .env</code> (must start with <code className="font-mono">sk-or-v1-</code>).
          </p>
        )}
        <p className="text-xs text-muted-foreground">
          Per-run cost is estimated from token counts (configurable prices); account credits are the actual OpenRouter spend.
        </p>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <section>
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold">Recent projects</h3>
            <Link href="/projects" className="text-xs text-muted-foreground hover:text-foreground">View all →</Link>
          </div>
          <div className="space-y-2">
            {projects.slice(0, 5).map((p) => (
              <Link key={p.id} href={`/projects/${p.id}`} className="block">
                <Card className="flex items-center justify-between py-3 transition-colors hover:border-primary/50">
                  <span className="truncate text-sm font-medium">{p.name || p.id}</span>
                  <Badge tone={p.completed === p.num_questions && p.num_questions > 0 ? "ok" : "gray"}>
                    {p.completed}/{p.num_questions}
                  </Badge>
                </Card>
              </Link>
            ))}
            {loaded && !projects.length && <p className="text-sm text-muted-foreground">No projects yet.</p>}
          </div>
        </section>

        <section>
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold">Recent runs</h3>
            <Link href="/history" className="text-xs text-muted-foreground hover:text-foreground">View all →</Link>
          </div>
          <div className="space-y-2">
            {runs.slice(0, 5).map((r) => (
              <Link key={r.run_id} href={`/projects/${r.project_id}/runs/${r.run_id}`} className="block">
                <Card className="flex items-center justify-between py-3 transition-colors hover:border-primary/50">
                  <span className="truncate text-sm">{r.use_case_title || r.run_id}</span>
                  <Badge tone={r.status === "completed" ? "ok" : "bad"}>{r.status}</Badge>
                </Card>
              </Link>
            ))}
            {loaded && !runs.length && <p className="text-sm text-muted-foreground">No runs yet.</p>}
          </div>
        </section>
      </div>
    </div>
  );
}
