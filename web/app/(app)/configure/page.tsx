"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Wand2, ArrowRight, Plus } from "lucide-react";
import { listProjects, ProjectSummary } from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Field, Select } from "@/components/ui/input";
import { PageHeader } from "@/components/PageHeader";

export default function ConfigurePage() {
  const router = useRouter();
  const [projects, setProjects] = useState<ProjectSummary[] | null>(null);
  const [projectId, setProjectId] = useState("");
  const [qIndex, setQIndex] = useState(0);
  const [toughness, setToughness] = useState("EASY");

  useEffect(() => {
    listProjects()
      .then((r) => {
        setProjects(r.projects);
        if (r.projects.length) setProjectId(r.projects[0].id);
      })
      .catch(() => setProjects([]));
    try {
      const s = JSON.parse(localStorage.getItem("cqg_settings") || "{}");
      if (s.defaultToughness) setToughness(s.defaultToughness);
    } catch {}
  }, []);

  const selected = (projects || []).find((p) => p.id === projectId);
  const numQuestions = selected?.num_questions || 1;

  function open() {
    if (!projectId) return;
    router.push(`/projects/${projectId}/questions/${qIndex}?mode=configure&toughness=${toughness}`);
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Configure existing"
        description="Bring your own solution + reading material. The pipeline validates it against the session, then generates the question, test cases, and portal artifacts — skipping use-case and solution generation."
      />

      {projects === null ? (
        <Card className="h-40 animate-pulse" />
      ) : projects.length === 0 ? (
        <Card className="space-y-3 p-10 text-center">
          <p className="text-sm text-muted-foreground">
            You need a project first. Configure mode attaches your solution to an existing project&apos;s question slot.
          </p>
          <Button asChild>
            <Link href="/projects/new"><Plus className="h-4 w-4" /> Create a project</Link>
          </Button>
        </Card>
      ) : (
        <Card className="max-w-xl space-y-4">
          <div className="flex items-center gap-2">
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-primary/20 to-accent/20 text-primary">
              <Wand2 className="h-4.5 w-4.5" />
            </span>
            <div>
              <div className="text-sm font-semibold">Pick a target</div>
              <div className="text-xs text-muted-foreground">Choose where the configured question lands.</div>
            </div>
          </div>

          <Field label="Project">
            <Select
              value={projectId}
              onChange={(e) => {
                setProjectId(e.target.value);
                setQIndex(0);
              }}
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {(p.name || p.id) + ` · ${p.completed}/${p.num_questions} done`}
                </option>
              ))}
            </Select>
          </Field>

          <div className="grid grid-cols-2 gap-3">
            <Field label="Question">
              <Select value={String(qIndex)} onChange={(e) => setQIndex(Number(e.target.value))}>
                {Array.from({ length: numQuestions }, (_, i) => (
                  <option key={i} value={i}>
                    Question {i + 1}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Toughness">
              <Select value={toughness} onChange={(e) => setToughness(e.target.value)}>
                <option>EASY</option>
                <option>MEDIUM</option>
                <option>HARD</option>
              </Select>
            </Field>
          </div>

          <Button onClick={open} disabled={!projectId}>
            Open configure workspace <ArrowRight className="h-4 w-4" />
          </Button>
          <p className="text-xs text-muted-foreground">
            Next: upload your solution <code className="font-mono">.py</code> + reading material{" "}
            <code className="font-mono">.md</code>, then run — the workspace opens pre-set to Configure mode.
          </p>
        </Card>
      )}
    </div>
  );
}
