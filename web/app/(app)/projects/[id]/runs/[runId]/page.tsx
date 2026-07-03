"use client";
import { use, useEffect, useState } from "react";
import Link from "next/link";
import { getRunRecord, RunRecord } from "@/lib/api";
import { Badge, Card } from "@/components/ui";
import { PageHeader } from "@/components/PageHeader";
import PipelineStepper, { CONFIGURE_STAGE_KEYS, GENERATE_STAGE_KEYS } from "@/components/PipelineStepper";
import AgentTrace from "@/components/AgentTrace";
import ValidationSummary from "@/components/ValidationSummary";

export default function RunDetail({ params }: { params: Promise<{ id: string; runId: string }> }) {
  const { id, runId } = use(params);
  const [rec, setRec] = useState<RunRecord | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    getRunRecord(id, runId)
      .then(setRec)
      .catch((e) => setErr(e.message));
  }, [id, runId]);

  if (err) return <p className="text-sm text-bad">{err}</p>;
  if (!rec) return <p className="text-sm text-muted-foreground">Loading…</p>;

  const seen = new Set(rec.node_sequence.map((n) => n.node));
  const failed = rec.status !== "completed";
  const isConfigure = seen.has("solution_runner") || !seen.has("solution_generator");
  const stageKeys = isConfigure ? CONFIGURE_STAGE_KEYS : GENERATE_STAGE_KEYS;

  return (
    <div className="space-y-4">
      <div className="space-y-1">
        <Link href={`/projects/${id}`} className="text-xs text-muted-foreground hover:text-foreground">
          ← back to project
        </Link>
        <PageHeader
          title={`Question ${rec.q_index + 1} — run`}
          description={`Use case: ${rec.use_case_title || "(auto/unknown)"} · toughness ${rec.toughness} · ${rec.run_id}`}
          actions={<Badge tone={rec.status === "completed" ? "ok" : "bad"}>{rec.status}</Badge>}
        />
      </div>

      <Card>
        <h2 className="mb-2 text-sm font-semibold">Generation progress (node → node)</h2>
        <PipelineStepper seen={seen} failed={failed} stageKeys={stageKeys} />
      </Card>

      <ValidationSummary items={rec.node_sequence} />

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="mb-3 text-sm font-semibold">Step details</h2>
          <AgentTrace items={rec.node_sequence} />
        </Card>
        <Card className="space-y-2">
          <h2 className="text-sm font-semibold">Outcome</h2>
          {rec.output_dir ? (
            <p className="text-sm">
              Output: <span className="font-mono text-muted-foreground">{rec.output_dir}</span>
            </p>
          ) : null}
          {rec.usage ? (
            <div className="flex flex-wrap gap-2 text-xs">
              <Badge tone="accent">{rec.usage.total_tokens.toLocaleString()} tokens</Badge>
              <Badge tone="gray">≈ ${rec.usage.cost_usd.toFixed(4)}</Badge>
              {rec.usage.calls ? <Badge tone="gray">{rec.usage.calls} LLM calls</Badge> : null}
            </div>
          ) : null}
          {rec.gate_decisions?.length ? (
            <div className="text-xs text-muted-foreground">
              <div className="mb-1 font-medium text-muted-foreground">Gate decisions</div>
              {rec.gate_decisions.map((g: any, i: number) => (
                <div key={i}>• {g.gate}: {g.action}{g.use_case_title ? ` → ${g.use_case_title}` : ""}</div>
              ))}
            </div>
          ) : null}
          {rec.errors?.length ? (
            <div className="text-xs">
              <div className="mb-1 font-medium text-warn">Advisories / errors</div>
              {rec.errors.map((e, i) => (
                <div key={i} className="text-muted-foreground">• {e}</div>
              ))}
            </div>
          ) : null}
        </Card>
      </div>
    </div>
  );
}
