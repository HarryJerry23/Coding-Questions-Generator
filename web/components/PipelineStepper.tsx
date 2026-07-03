"use client";
import { motion } from "framer-motion";
import {
  ScanSearch, Lightbulb, UserCheck, Code2, ShieldCheck, Eye, Scissors,
  FileText, ListChecks, CheckCheck, Users, ClipboardCheck, Package, Check, X, Loader2, Terminal,
} from "lucide-react";
import { cn } from "@/lib/utils";

export const STAGES: { key: string; label: string; icon: any; gate?: boolean }[] = [
  { key: "session_analyser", label: "Analyse", icon: ScanSearch },
  { key: "use_case_generator", label: "Use cases", icon: Lightbulb },
  { key: "dev_gate", label: "Dev gate", icon: UserCheck, gate: true },
  { key: "solution_generator", label: "Solution", icon: Code2 },
  { key: "scope_verifier", label: "Scope", icon: ShieldCheck },
  { key: "solution_runner", label: "Run", icon: Terminal },
  { key: "solution_review", label: "Review", icon: Eye, gate: true },
  { key: "code_splitter", label: "Split", icon: Scissors },
  { key: "question_text_generator", label: "Question", icon: FileText },
  { key: "test_case_generator", label: "Tests", icon: ListChecks },
  { key: "dual_verifier", label: "Verify", icon: CheckCheck },
  { key: "student_simulator", label: "Student-sim", icon: Users },
  { key: "test_review", label: "Test review", icon: ClipboardCheck, gate: true },
  { key: "output_packager", label: "Package", icon: Package },
];

// Generate mode: everything except the configure-only sandbox runner (solution runs inside Solution).
export const GENERATE_STAGE_KEYS = STAGES.map((s) => s.key).filter((k) => k !== "solution_runner");

// Configure mode skips use-case + solution generation, but DOES run the provided solution (solution_runner).
export const CONFIGURE_STAGE_KEYS = [
  "session_analyser", "scope_verifier", "solution_runner", "solution_review", "code_splitter",
  "question_text_generator", "test_case_generator", "dual_verifier", "student_simulator",
  "test_review", "output_packager",
];

export default function PipelineStepper({
  seen,
  active,
  failed,
  stageKeys,
}: {
  seen: Set<string>;
  active?: string | null;
  failed?: boolean;
  stageKeys?: string[];
}) {
  const keys = stageKeys || GENERATE_STAGE_KEYS;
  const stages = STAGES.filter((s) => keys.includes(s.key));
  return (
    <div className="overflow-x-auto pb-1">
      <ol className="flex min-w-max items-center gap-1">
        {stages.map((s, i) => {
          const done = seen.has(s.key);
          const isActive = active === s.key;
          const Icon = failed && isActive ? X : isActive ? Loader2 : done ? Check : s.icon;
          const state = isActive ? (failed ? "failed" : "active") : done ? "done" : "todo";
          return (
            <li key={s.key} className="flex items-center gap-1">
              <motion.div
                initial={false}
                animate={{ scale: isActive ? 1.05 : 1 }}
                className={cn(
                  "flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs transition-colors",
                  state === "done" && "border-ok/40 bg-ok/10 text-ok",
                  state === "active" && "border-primary bg-primary/10 text-primary shadow-glow",
                  state === "failed" && "border-bad bg-bad/10 text-bad",
                  state === "todo" && "border-border bg-card/40 text-muted-foreground",
                  s.gate && state === "todo" && "border-dashed"
                )}
              >
                <Icon className={cn("h-3.5 w-3.5", isActive && !failed && "animate-spin")} />
                <span className="font-medium">{s.label}</span>
                {s.gate ? <span className="opacity-60">★</span> : null}
              </motion.div>
              {i < stages.length - 1 && (
                <span className={cn("h-px w-3", seen.has(stages[i + 1].key) || done ? "bg-ok/50" : "bg-border")} />
              )}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
