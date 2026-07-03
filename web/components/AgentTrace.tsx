"use client";
import { motion } from "framer-motion";
import { Badge } from "@/components/ui/badge";
import { STAGES } from "./PipelineStepper";
import { cn } from "@/lib/utils";

export type TraceItem = { node: string; data: any };

const LABEL = Object.fromEntries(STAGES.map((s) => [s.key, s.label]));
const ICON = Object.fromEntries(STAGES.map((s) => [s.key, s.icon]));

const SANDBOX_CHIP: Record<string, { tone: any; text: string }> = {
  ok: { tone: "ok", text: "sandbox: ran & ok" },
  failed: { tone: "bad", text: "sandbox: ran & failed" },
  env: { tone: "warn", text: "sandbox: env skip" },
  disabled: { tone: "gray", text: "sandbox: disabled" },
  not_run: { tone: "warn", text: "sandbox: not run" },
};

function sandboxChip(data: any): { tone: any; text: string } {
  const status = data.sandbox_ran || (data.sandbox_ok ? "ok" : data.sandbox_error_type ? "failed" : "not_run");
  return SANDBOX_CHIP[status] || SANDBOX_CHIP.not_run;
}

function Chips({ node, data }: TraceItem) {
  if (!data) return null;
  const chips: { tone: any; text: string }[] = [];
  if (node === "solution_generator" || node === "solution_runner") {
    chips.push(sandboxChip(data));
    if (data.solution_lines) chips.push({ tone: "gray", text: `${data.solution_lines} lines` });
    if (data.critic_rounds) chips.push({ tone: "accent", text: `${data.critic_rounds} critic round(s)` });
  } else if (node === "scope_verifier") {
    chips.push({ tone: data.scope_verdict === "PASS" ? "ok" : "bad", text: `scope ${data.scope_verdict}` });
  } else if (node === "test_case_generator") {
    chips.push({ tone: "gray", text: `${data.test_case_count} test cases` });
  } else if (node === "dual_verifier") {
    if (data.static_check_result) chips.push({ tone: data.static_check_result === "PASS" ? "ok" : "warn", text: `static ${data.static_check_result}` });
    chips.push({ tone: data.verification_verdict === "PASS" ? "ok" : "warn", text: `judge ${data.llm_judge_result || data.verification_verdict}` });
  } else if (node === "student_simulator") {
    chips.push({ tone: data.student_sim_verdict === "PASS" ? "ok" : "warn", text: data.student_sim_verdict === "PASS" ? "tests validated" : "REGEN" });
    if (data.weak_test) chips.push({ tone: "warn", text: "weak tests" });
    if ((data.results || []).length) chips.push({ tone: "gray", text: `${data.results.length} variants` });
  } else if (node === "use_case_generator") {
    chips.push({ tone: "gray", text: `${data.candidates} candidates` });
  }
  if (!chips.length) return null;
  return (
    <div className="mt-1 flex flex-wrap gap-1">
      {chips.map((c, i) => (
        <Badge key={i} tone={c.tone}>{c.text}</Badge>
      ))}
    </div>
  );
}

export default function AgentTrace({ items }: { items: TraceItem[] }) {
  if (!items.length) {
    return <p className="text-sm text-muted-foreground">No activity yet — start a run.</p>;
  }
  return (
    <ol className="relative space-y-2 before:absolute before:left-[15px] before:top-2 before:bottom-2 before:w-px before:bg-border">
      {items.map((it, i) => {
        const Icon = ICON[it.node];
        return (
          <motion.li
            key={i}
            initial={{ opacity: 0, x: -6 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.25 }}
            className="relative flex gap-3 pl-0"
          >
            <span className={cn("z-10 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-border bg-card text-primary")}>
              {Icon ? <Icon className="h-4 w-4" /> : "●"}
            </span>
            <div className="pt-1">
              <div className="text-sm font-medium">{LABEL[it.node] || it.node}</div>
              <Chips {...it} />
            </div>
          </motion.li>
        );
      })}
    </ol>
  );
}
