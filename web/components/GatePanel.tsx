"use client";
import { useState } from "react";
import { Badge, Button, Card, Textarea } from "./ui";

export type GateInfo = { run_id: string; gate: string; state: any };

export default function GatePanel({
  gate,
  onApprove,
  onReject,
}: {
  gate: GateInfo;
  onApprove: (payload: any) => void;
  onReject: (feedback: string) => void;
}) {
  const [feedback, setFeedback] = useState("");
  const [pickedIdx, setPickedIdx] = useState<number | null>(null);
  const s = gate.state || {};

  return (
    <Card className="border-accent/50">
      <div className="mb-3 flex items-center gap-2">
        <Badge tone="accent">Human gate</Badge>
        <h3 className="text-sm font-semibold">{titleFor(gate.gate)}</h3>
      </div>

      {gate.gate === "dev_gate" && (
        <div className="space-y-2">
          {(s.use_case_candidates || []).map((c: any, i: number) => (
            <div
              key={i}
              onClick={() => setPickedIdx(i)}
              className={`cursor-pointer rounded-md border p-2 text-sm ${
                pickedIdx === i ? "border-accent bg-accent/10" : "border-border"
              }`}
            >
              <div className="flex items-center gap-2">
                <span className="font-medium">{c.title}</span>
                <Badge tone={c.recommendation === "GOOD" ? "ok" : "bad"}>{c.recommendation}</Badge>
              </div>
              <p className="mt-1 text-xs text-muted-foreground">{c.scenario}</p>
            </div>
          ))}
          <div className="flex gap-2 pt-1">
            <Button
              variant="ok"
              onClick={() => {
                const c = s.use_case_candidates?.[pickedIdx ?? 0];
                onApprove({ gate: gate.gate, action: "APPROVE", approved_use_case: c });
              }}
            >
              Approve selected
            </Button>
          </div>
        </div>
      )}

      {gate.gate === "solution_review" && (
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            {(() => {
              const st = s.sandbox_ran || (s.sandbox_ok ? "ok" : s.sandbox_error_type ? "failed" : "not_run");
              const map: Record<string, [any, string]> = {
                ok: ["ok", "sandbox: ran & ok"], failed: ["bad", "sandbox: ran & FAILED"],
                env: ["warn", "sandbox: env skip"], disabled: ["gray", "sandbox: disabled"],
                not_run: ["warn", "sandbox: not run"],
              };
              const [tone, text] = map[st] || map.not_run;
              return <Badge tone={tone}>{text}</Badge>;
            })()}
            {Object.keys(s.solution_critic_scores || {}).length ? (
              <span className="font-mono text-muted-foreground">{JSON.stringify(s.solution_critic_scores)}</span>
            ) : null}
            {(s.scope_flags || []).length ? <span>{s.scope_flags.length} scope flag(s)</span> : null}
          </div>
          <pre className="max-h-72 overflow-auto rounded-md border border-border bg-background p-2 text-xs font-mono">
            {s.solution_code || "(no code)"}
          </pre>
          {s.sandbox_stderr ? (
            <details>
              <summary className="cursor-pointer text-xs text-muted-foreground">sandbox stderr</summary>
              <pre className="max-h-40 overflow-auto rounded bg-background p-2 text-xs font-mono text-warn">{s.sandbox_stderr}</pre>
            </details>
          ) : null}
          <ApproveReject onApprove={() => onApprove({ gate: gate.gate })} onReject={onReject} feedback={feedback} setFeedback={setFeedback} />
        </div>
      )}

      {gate.gate === "test_review" && (
        <div className="space-y-2">
          {s.weak_test ? (
            <div className="rounded border border-warn/40 bg-warn/10 p-2 text-xs text-warn">
              ⚠ Weak tests flagged — some submissions weren&apos;t discriminated as expected (details below).
              Consider rejecting to regenerate stronger tests.
            </div>
          ) : null}
          <div className="text-xs text-muted-foreground">
            {(s.test_cases || []).length} test cases · <b>static structural checks</b> (string presence, not I/O execution)
            {s.reference_run?.status ? ` · reference run: ${s.reference_run.status}` : ""}
          </div>
          <div className="max-h-40 overflow-auto rounded-md border border-border bg-background p-2 text-xs">
            {(s.test_cases || []).map((t: any, i: number) => (
              <div key={i} className="font-mono">• {t.test_case_enum} — {t.name}</div>
            ))}
          </div>
          <div>
            <div className="mb-1 text-xs text-muted-foreground">Student-simulator validation (expected: correct pass all, wrong/prefilled fail some)</div>
            <div className="max-h-56 space-y-1 overflow-auto rounded-md border border-border bg-background p-2 text-xs">
              {(s.student_eval_results || []).map((r: any, i: number) => (
                <div key={i}>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge tone={r.blocking ? "bad" : r.mismatch ? "warn" : "ok"}>{r.variant_type}</Badge>
                    <span className="text-muted-foreground">{r.passed}/{r.total}</span>
                    {r.ran?.status ? <span className="text-muted-foreground">· run: {r.ran.status}</span> : null}
                    {r.blocking ? <Badge tone="bad">blocking</Badge> : r.mismatch ? <Badge tone="warn">advisory</Badge> : null}
                  </div>
                  {r.reason ? <p className="mt-0.5 text-muted-foreground">{r.reason}</p> : null}
                </div>
              ))}
            </div>
          </div>
          <ApproveReject onApprove={() => onApprove({ gate: gate.gate })} onReject={onReject} feedback={feedback} setFeedback={setFeedback} />
        </div>
      )}
    </Card>
  );
}

function ApproveReject({
  onApprove,
  onReject,
  feedback,
  setFeedback,
}: {
  onApprove: () => void;
  onReject: (f: string) => void;
  feedback: string;
  setFeedback: (v: string) => void;
}) {
  return (
    <div className="space-y-2 pt-1">
      <Textarea
        rows={2}
        placeholder="Optional feedback if rejecting…"
        value={feedback}
        onChange={(e) => setFeedback(e.target.value)}
      />
      <div className="flex gap-2">
        <Button variant="ok" onClick={onApprove}>Approve</Button>
        <Button variant="bad" onClick={() => onReject(feedback)}>Reject / regenerate</Button>
      </div>
    </div>
  );
}

function titleFor(gate: string) {
  return gate === "dev_gate"
    ? "Approve a use case"
    : gate === "solution_review"
    ? "Review the generated solution"
    : "Review the test cases";
}
