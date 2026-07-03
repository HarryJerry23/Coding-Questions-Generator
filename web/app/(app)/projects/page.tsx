"use client";
import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Plus, Search, ArrowRight } from "lucide-react";
import { listProjects, ProjectSummary } from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PageHeader } from "@/components/PageHeader";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<ProjectSummary[] | null>(null);
  const [q, setQ] = useState("");

  useEffect(() => {
    listProjects().then((r) => setProjects(r.projects)).catch(() => setProjects([]));
  }, []);

  const filtered = useMemo(
    () => (projects || []).filter((p) => (p.name || p.id).toLowerCase().includes(q.toLowerCase())),
    [projects, q]
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Projects"
        description="All your content projects (persisted on disk)."
        actions={<Button asChild><Link href="/projects/new"><Plus className="h-4 w-4" /> New project</Link></Button>}
      />

      <div className="relative max-w-sm">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search projects…" className="pl-9" />
      </div>

      {projects === null ? (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {[0, 1, 2].map((i) => <Card key={i} className="h-20 animate-pulse" />)}
        </div>
      ) : filtered.length === 0 ? (
        <Card className="p-10 text-center text-sm text-muted-foreground">
          {projects.length ? "No projects match your search." : "No projects yet — create your first one."}
        </Card>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((p) => (
            <Link key={p.id} href={`/projects/${p.id}`} className="block">
              <Card className="group flex items-center justify-between transition-colors hover:border-primary/50">
                <div className="min-w-0">
                  <div className="truncate font-medium">{p.name || p.id}</div>
                  <div className="truncate font-mono text-xs text-muted-foreground">{p.id}</div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge tone={p.completed === p.num_questions && p.num_questions > 0 ? "ok" : "gray"}>
                    {p.completed}/{p.num_questions}
                  </Badge>
                  <ArrowRight className="h-4 w-4 text-muted-foreground transition group-hover:translate-x-0.5 group-hover:text-foreground" />
                </div>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
