"use client";
import { Suspense, use, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { UploadCloud, Play, CheckCircle2 } from "lucide-react";
import { postStream, ingestSession, getRunQuota, RunQuota } from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, Field, Select } from "@/components/ui/input";
import { PageHeader } from "@/components/PageHeader";
import AgentTrace, { TraceItem } from "@/components/AgentTrace";
import GatePanel, { GateInfo } from "@/components/GatePanel";
import PipelineStepper, { CONFIGURE_STAGE_KEYS } from "@/components/PipelineStepper";
import ValidationSummary from "@/components/ValidationSummary";

export default function WorkspacePage({ params }: { params: Promise<{ id: string; q: string }> }) {
  return (
    <Suspense fallback={null}>
      <Workspace params={params} />
    </Suspense>
  );
}

function Workspace({ params }: { params: Promise<{ id: string; q: string }> }) {
  const { id, q } = use(params);
  const search = useSearchParams();
  const [sessionId, setSessionId] = useState(`${id}-q${Number(q) + 1}`);
  const [toughness, setToughness] = useState(search.get("toughness") || "EASY");
  const [mode, setMode] = useState<"generate" | "configure">(
    search.get("mode") === "configure" ? "configure" : "generate"
  );
  const [pyFile, setPyFile] = useState<File | null>(null);
  const [mdFile, setMdFile] = useState<File | null>(null);
  const [ingested, setIngested] = useState<{ py_path: string; md_path: string } | null>(null);
  const [ingesting, setIngesting] = useState(false);

  const [trace, setTrace] = useState<TraceItem[]>([]);
  const [seen, setSeen] = useState<Set<string>>(new Set());
  const [active, setActive] = useState<string | null>(null);
  const [gate, setGate] = useState<GateInfo | null>(null);
  const [status, setStatus] = useState<"idle" | "running" | "gate" | "done" | "error">("idle");
  const [msg, setMsg] = useState("");
  const [quota, setQuota] = useState<RunQuota | null>(null);
  const abort = useRef<AbortController | null>(null);

  // Default toughness from Settings — unless the launcher already passed one via ?toughness=.
  useEffect(() => {
    if (search.get("toughness")) return;
    try {
      const s = JSON.parse(localStorage.getItem("cqg_settings") || "{}");
      if (s.defaultToughness) setToughness(s.defaultToughness);
    } catch {}
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const refreshQuota = () => getRunQuota(id, q).then(setQuota).catch(() => setQuota(null));
  useEffect(() => {
    refreshQuota();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, q]);

  const exhausted = !!quota && !quota.unlimited && (quota.remaining ?? 0) <= 0;

  async function ingest() {
    if (!pyFile || !mdFile) return;
    setIngesting(true);
    setMsg("");
    try {
      const r = await ingestSession(sessionId, Number(q) + 1, pyFile, mdFile);
      setIngested({ py_path: r.py_path, md_path: r.md_path });
      setSessionId(r.session_id);
    } catch (e: any) {
      setMsg(e.message || "Ingest failed");
    } finally {
      setIngesting(false);
    }
  }

  async function consume(gen: AsyncGenerator<any>) {
    setGate(null);
    setStatus("running");
    for await (const ev of gen) {
      if (ev.event === "node") {
        setTrace((t) => [...t, { node: ev.data.node, data: ev.data.data }]);
        setSeen((s) => new Set(s).add(ev.data.node));
        setActive(ev.data.node);
      } else if (ev.event === "gate_open") {
        setGate({ run_id: ev.data.run_id, gate: ev.data.gate, state: ev.data.state });
        setActive(ev.data.gate);
        setStatus("gate");
      } else if (ev.event === "done") {
        setActive(null);
        setStatus("done");
        const u = ev.data.usage;
        setMsg(
          `✅ Complete. Output in ${ev.data.output_dir || "output/<run_id>"}. Aggregate on the dashboard to download the portal bundle + sheets.` +
            (u ? ` · ${Number(u.total_tokens || 0).toLocaleString()} tokens ≈ $${Number(u.cost_usd || 0).toFixed(4)}` : "")
        );
      } else if (ev.event === "failed") {
        setStatus("error");
        setMsg(`❌ Run did not complete (no output). ${(ev.data.errors || []).join(" · ") || "Retries exhausted."}`);
      } else if (ev.event === "error") {
        setStatus("error");
        setMsg(ev.data.message || "Pipeline error");
      }
    }
  }

  async function start() {
    if (!ingested) return;
    setTrace([]);
    setSeen(new Set());
    setActive(null);
    setMsg("");
    abort.current = new AbortController();
    try {
      await consume(
        postStream(
          `/projects/${id}/questions/${q}/run`,
          {
            session_id: sessionId,
            session_number: Number(q) + 1,
            py_path: ingested.py_path,
            md_path: ingested.md_path,
            toughness,
            mode,
          },
          abort.current.signal
        )
      );
    } catch (e: any) {
      setStatus("error");
      setMsg(e.message);
    } finally {
      refreshQuota();
    }
  }

  async function resume(payload: any) {
    if (!gate) return;
    try {
      await consume(postStream(`/runs/${gate.run_id}/gate`, { ...payload, gate: gate.gate }));
    } catch (e: any) {
      setStatus("error");
      setMsg(e.message);
    } finally {
      refreshQuota();
    }
  }

  return (
    <div className="space-y-4">
      <div className="space-y-1">
        <Link href={`/projects/${id}`} className="text-xs text-muted-foreground hover:text-foreground">
          ← back to project
        </Link>
        <PageHeader title={`Question ${Number(q) + 1}`} actions={<StatusBadge status={status} />} />
      </div>

      <Card>
        <h2 className="mb-3 text-sm font-semibold">Generation progress (node → node)</h2>
        <PipelineStepper
          seen={seen}
          active={active}
          failed={status === "error"}
          stageKeys={mode === "configure" ? CONFIGURE_STAGE_KEYS : undefined}
        />
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="space-y-3">
          <h2 className="text-sm font-semibold">Session input</h2>
          <Field label="Mode">
            <div className="grid grid-cols-2 gap-2">
              {(["generate", "configure"] as const).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setMode(m)}
                  className={`rounded-md border px-3 py-2 text-left text-xs transition-colors ${
                    mode === m ? "border-primary bg-primary/10 text-primary" : "border-border text-muted-foreground hover:bg-muted/60"
                  }`}
                >
                  <div className="font-medium">{m === "generate" ? "Generate from use case" : "Configure existing solution"}</div>
                  <div className="mt-0.5 opacity-70">
                    {m === "generate" ? "Pick a use case → generate a solution" : "Validate your solution → question + tests"}
                  </div>
                </button>
              ))}
            </div>
          </Field>
          <Field label="Session ID">
            <Input value={sessionId} onChange={(e) => setSessionId(e.target.value)} />
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Solution code (.py)">
              <Input
                type="file"
                accept=".py"
                onChange={(e) => { setPyFile(e.target.files?.[0] || null); setIngested(null); }}
                className="file:mr-2 file:rounded file:border-0 file:bg-muted file:px-2 file:py-1 file:text-xs"
              />
            </Field>
            <Field label="Reading material (.md)">
              <Input
                type="file"
                accept=".md,.markdown,.txt"
                onChange={(e) => { setMdFile(e.target.files?.[0] || null); setIngested(null); }}
                className="file:mr-2 file:rounded file:border-0 file:bg-muted file:px-2 file:py-1 file:text-xs"
              />
            </Field>
          </div>
          <Field label="Toughness">
            <Select value={toughness} onChange={(e) => setToughness(e.target.value)}>
              <option>EASY</option>
              <option>MEDIUM</option>
              <option>HARD</option>
            </Select>
          </Field>

          {ingested ? (
            <div className="flex items-center gap-2 text-sm text-ok">
              <CheckCircle2 className="h-4 w-4" /> Session ingested — ready to run.
            </div>
          ) : (
            <Button variant="ghost" onClick={ingest} disabled={!pyFile || !mdFile || ingesting}>
              <UploadCloud className="h-4 w-4" /> {ingesting ? "Ingesting…" : "Ingest session"}
            </Button>
          )}

          <Button onClick={start} disabled={!ingested || exhausted || status === "running" || status === "gate"}>
            <Play className="h-4 w-4" /> {status === "running" ? "Running…" : "Run pipeline"}
          </Button>
          {quota && (
            <p className={`text-xs ${exhausted ? "text-bad" : "text-muted-foreground"}`}>
              {quota.unlimited
                ? `${quota.used} run${quota.used === 1 ? "" : "s"} used · no limit`
                : exhausted
                ? `Rerun limit reached (${quota.used}/${quota.limit}). Raise MAX_RUNS_PER_QUESTION in the backend .env to allow more.`
                : `${quota.used}/${quota.limit} runs used · ${quota.remaining} left (cost guard)`}
            </p>
          )}
          {msg && <p className={`text-sm ${status === "error" ? "text-bad" : "text-muted-foreground"}`}>{msg}</p>}
        </Card>

        <Card>
          <h2 className="mb-3 text-sm font-semibold">Agent trace</h2>
          <AgentTrace items={trace} />
        </Card>
      </div>

      {trace.length > 0 && <ValidationSummary items={trace} />}

      {gate && status === "gate" && (
        <GatePanel
          gate={gate}
          onApprove={(payload) => resume(payload)}
          onReject={(feedback) => resume({ action: "REGENERATE", feedback })}
        />
      )}
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, any> = {
    idle: ["gray", "idle"],
    running: ["accent", "running"],
    gate: ["warn", "awaiting review"],
    done: ["ok", "complete"],
    error: ["bad", "error"],
  };
  const [tone, label] = map[status] || map.idle;
  return <Badge tone={tone}>{label}</Badge>;
}
