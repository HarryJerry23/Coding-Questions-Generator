"use client";
import { useState } from "react";
import { Terminal, ShieldCheck, ListChecks, Users, ChevronRight, AlertTriangle } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { TraceItem } from "@/components/AgentTrace";

/** Explains the pipeline's "proceed" flags — sandbox, scope, test-case checks, and the
 * student-simulator weak-test signal — so a run isn't an opaque green "completed". */
export default function ValidationSummary({ items }: { items: TraceItem[] }) {
  const byNode = (n: string) => items.find((i) => i.node === n)?.data as any | undefined;
  const sandbox = byNode("solution_runner") || byNode("solution_generator");
  const scope = byNode("scope_verifier");
  const verify = byNode("dual_verifier");
  const sim = byNode("student_simulator");

  if (!sandbox && !scope && !verify && !sim) return null;

  return (
    <Card className="space-y-4">
      <h2 className="text-sm font-semibold">Validation summary — why this run proceeded</h2>
      <SandboxRow data={sandbox} ran={!!byNode("solution_generator") || !!byNode("solution_runner")} />
      <ScopeRow data={scope} />
      <TestRow data={verify} />
      <StudentRow data={sim} />
    </Card>
  );
}

const SANDBOX_LABEL: Record<string, { tone: any; text: string }> = {
  ok: { tone: "ok", text: "ran & passed" },
  failed: { tone: "bad", text: "ran & FAILED" },
  env: { tone: "warn", text: "couldn't run (missing lib/key)" },
  disabled: { tone: "gray", text: "sandbox disabled" },
  not_run: { tone: "warn", text: "not executed" },
};

function Section({ icon: Icon, title, right, children }: any) {
  return (
    <div className="rounded-lg border border-border/70 p-3">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-medium">
          <Icon className="h-4 w-4 text-muted-foreground" />
          {title}
        </div>
        {right}
      </div>
      {children ? <div className="mt-2">{children}</div> : null}
    </div>
  );
}

function SandboxRow({ data, ran }: { data: any; ran: boolean }) {
  const [open, setOpen] = useState(false);
  const status: string = !ran ? "not_run" : data?.sandbox_ran || (data?.sandbox_ok ? "ok" : "failed");
  const meta = SANDBOX_LABEL[status] || SANDBOX_LABEL.not_run;
  const stderr = data?.sandbox_stderr || "";
  const stdout = data?.sandbox_stdout || "";
  return (
    <Section icon={Terminal} title="Sandbox execution" right={<Badge tone={meta.tone}>{meta.text}</Badge>}>
      <p className="text-xs text-muted-foreground">
        {status === "ok" && "The solution was executed in a real subprocess and exited cleanly."}
        {status === "failed" && `The solution raised an error at runtime${data?.sandbox_error_type ? ` (${data.sandbox_error_type})` : ""}.`}
        {status === "env" && "Execution was skipped because a required library or API key is missing on the host — not the solution's fault (non-blocking)."}
        {status === "disabled" && "Sandbox execution is turned off (ENABLE_SANDBOX=false)."}
        {status === "not_run" && "No node executed the solution in this run."}
      </p>
      {(stderr || stdout) && (
        <button onClick={() => setOpen((v) => !v)} className="mt-1 flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground">
          <ChevronRight className={cn("h-3 w-3 transition-transform", open && "rotate-90")} /> output
        </button>
      )}
      {open && (
        <pre className="mt-1 max-h-48 overflow-auto rounded bg-background p-2 text-[11px] font-mono text-muted-foreground">
          {stdout ? `stdout:\n${stdout}\n` : ""}{stderr ? `stderr:\n${stderr}` : ""}
        </pre>
      )}
    </Section>
  );
}

function ScopeRow({ data }: { data: any }) {
  const [open, setOpen] = useState(false);
  if (!data) return null;
  const verdict = data.scope_verdict || "?";
  const flags: any[] = data.scope_flags || [];
  const revise = flags.filter((f) => f.verdict === "REVISE").length;
  return (
    <Section
      icon={ShieldCheck}
      title="Scope check"
      right={<Badge tone={verdict === "PASS" ? "ok" : "bad"}>{verdict}{revise ? ` · ${revise} to revise` : ""}</Badge>}
    >
      <p className="text-xs text-muted-foreground">
        Each element of the solution is checked against what the session taught (KEEP / ALLOW_WITH_NOTE / REVISE).
      </p>
      {flags.length > 0 && (
        <>
          <button onClick={() => setOpen((v) => !v)} className="mt-1 flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground">
            <ChevronRight className={cn("h-3 w-3 transition-transform", open && "rotate-90")} /> {flags.length} elements
          </button>
          {open && (
            <div className="mt-1 max-h-56 space-y-1 overflow-auto">
              {flags.map((f, i) => (
                <div key={i} className="rounded border border-border/60 p-1.5 text-[11px]">
                  <div className="flex items-center gap-2">
                    <Badge tone={f.verdict === "REVISE" ? "bad" : f.verdict === "ALLOW_WITH_NOTE" ? "warn" : "gray"}>{f.verdict}</Badge>
                    <span className="font-medium">{f.element}</span>
                  </div>
                  <p className="mt-0.5 text-muted-foreground">{f.reason}</p>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </Section>
  );
}

function TestRow({ data }: { data: any }) {
  const [open, setOpen] = useState(false);
  if (!data) return null;
  const scores: any[] = data.evaluation_scores || [];
  const passed = scores.filter((s) => s.static_pass).length;
  return (
    <Section
      icon={ListChecks}
      title="Test-case checks"
      right={
        <div className="flex gap-1">
          <Badge tone={data.static_check_result === "PASS" ? "ok" : "warn"}>static {data.static_check_result || "?"}</Badge>
          <Badge tone={data.llm_judge_result === "PASS" ? "ok" : "warn"}>judge {data.llm_judge_result || "?"}</Badge>
        </div>
      }
    >
      <p className="text-xs text-muted-foreground">
        These are <b>static structural checks</b> — each test verifies a required string is present in the code
        (not behavioral I/O execution). {scores.length ? `${passed}/${scores.length} present in the reference solution.` : ""}
      </p>
      {scores.length > 0 && (
        <>
          <button onClick={() => setOpen((v) => !v)} className="mt-1 flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground">
            <ChevronRight className={cn("h-3 w-3 transition-transform", open && "rotate-90")} /> {scores.length} test cases
          </button>
          {open && (
            <div className="mt-1 max-h-56 space-y-1 overflow-auto">
              {scores.map((s, i) => (
                <div key={i} className="flex items-center justify-between gap-2 rounded border border-border/60 p-1.5 text-[11px]">
                  <span className="min-w-0 truncate">{s.name || s.id}</span>
                  <div className="flex shrink-0 items-center gap-1">
                    <span className="text-muted-foreground">w{s.weightage}</span>
                    <Badge tone={s.static_pass ? "ok" : "bad"}>{s.static_pass ? "present" : "missing"}</Badge>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </Section>
  );
}

const RAN_TONE: Record<string, any> = { ok: "ok", failed: "bad", env: "warn", disabled: "gray", not_run: "gray" };

function StudentRow({ data }: { data: any }) {
  if (!data) return null;
  const results: any[] = data.results || [];
  const weak = !!data.weak_test;
  const ref = data.reference_run || {};
  return (
    <Section
      icon={Users}
      title="Student-simulator (weak-test detection)"
      right={<Badge tone={weak ? "warn" : "ok"}>{weak ? "weak tests flagged" : "tests discriminate"}</Badge>}
    >
      {weak && (
        <div className="mb-2 flex items-start gap-1.5 rounded border border-warn/40 bg-warn/10 p-2 text-[11px] text-warn">
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>
            Some submissions weren&apos;t discriminated as expected (see below). On non-final attempts this forces a
            test regeneration; on the final attempt the run finalizes with this advisory.
          </span>
        </div>
      )}
      <p className="text-xs text-muted-foreground">
        Simulated submissions scored against the tests. <b>Expected:</b> COMPLETE/EXTRA pass all; PARTIAL/WRONG/PREFILLED should fail some.
        {ref.status ? ` Reference solution execution: ${ref.status}.` : ""}
      </p>
      <div className="mt-1 space-y-1">
        {results.map((r, i) => (
          <div key={i} className="rounded border border-border/60 p-1.5 text-[11px]">
            <div className="flex flex-wrap items-center gap-1.5">
              <Badge tone={r.blocking ? "bad" : r.mismatch ? "warn" : "ok"}>{r.variant_type}</Badge>
              <span className="text-muted-foreground">{r.passed}/{r.total} passed</span>
              {r.expected ? <span className="text-muted-foreground">· expect {r.expected === "ALL_PASS" ? "all pass" : "some fail"}</span> : null}
              {r.ran?.status ? <Badge tone={RAN_TONE[r.ran.status] || "gray"}>run: {r.ran.status}</Badge> : null}
              {r.blocking ? <Badge tone="bad">blocking</Badge> : r.mismatch ? <Badge tone="warn">advisory</Badge> : null}
            </div>
            {r.reason ? <p className="mt-0.5 text-muted-foreground">{r.reason}</p> : null}
          </div>
        ))}
      </div>
    </Section>
  );
}
