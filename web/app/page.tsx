"use client";
import Link from "next/link";
import {
  Sparkles, Bot, TerminalSquare, Users, ShieldCheck, Table2, History, ArrowRight, LayoutDashboard, Plus,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ThemeToggle } from "@/components/ThemeToggle";

const FEATURES = [
  { icon: Bot, title: "Multi-agent critic loops", desc: "Generator → critic → reviser refines use cases, solutions & tests." },
  { icon: TerminalSquare, title: "Real sandbox execution", desc: "Every solution is actually run before it's accepted." },
  { icon: Users, title: "Student-simulator", desc: "Simulated submissions self-validate the test cases." },
  { icon: ShieldCheck, title: "Scope + memory", desc: "Stays within taught concepts; learns from past approvals." },
  { icon: Table2, title: "3-sheet portal export", desc: "Portal JSON bundle + ide_sessions / prompt / eval sheets." },
  { icon: History, title: "History & replay", desc: "Every run's node-by-node progression is saved and replayable." },
];

export default function Landing() {
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 border-b border-border/70 bg-background/70 backdrop-blur-xl">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-5">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-primary to-accent text-primary-foreground shadow-glow">
              <Sparkles className="h-4 w-4" />
            </span>
            <span className="text-sm font-semibold tracking-tight">Content Pipeline</span>
          </div>
          <div className="flex items-center gap-2">
            <Button asChild variant="ghost" size="sm"><Link href="/overview">Open dashboard</Link></Button>
            <ThemeToggle />
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-16 px-5 py-12">
        <section className="relative overflow-hidden rounded-2xl border border-border bg-card/40 px-6 py-16 text-center sm:px-10">
          <div className="animate-fade-up">
            <Badge tone="accent" className="mx-auto mb-4 w-fit"><Sparkles className="h-3 w-3" /> agentic · sandbox · self-validating</Badge>
            <h1 className="mx-auto max-w-3xl text-4xl font-bold tracking-tight sm:text-5xl">
              Agentic <span className="gradient-text">coding-question</span> generation
            </h1>
            <p className="mx-auto mt-4 max-w-2xl text-muted-foreground">
              From a session's solution code to portal-ready questions — multi-agent critic loops, a real
              execution sandbox, self-validating test cases, and one-click portal export.
            </p>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
              <Button asChild size="lg"><Link href="/projects/new"><Plus className="h-4 w-4" /> Create project</Link></Button>
              <Button asChild variant="ghost" size="lg"><Link href="/overview"><LayoutDashboard className="h-4 w-4" /> Open dashboard</Link></Button>
            </div>
          </div>
        </section>

        <section>
          <h2 className="mb-5 text-lg font-semibold">Everything in one pipeline</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f, i) => (
              <div key={f.title} className="animate-fade-up" style={{ animationDelay: `${i * 60}ms` }}>
                <Card className="h-full transition-colors hover:border-primary/50">
                  <span className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-gradient-to-br from-primary/20 to-accent/20 text-primary">
                    <f.icon className="h-5 w-5" />
                  </span>
                  <h3 className="font-medium">{f.title}</h3>
                  <p className="mt-1 text-sm text-muted-foreground">{f.desc}</p>
                </Card>
              </div>
            ))}
          </div>
          <div className="mt-8 flex justify-center">
            <Button asChild variant="ghost"><Link href="/overview">Go to the app <ArrowRight className="h-4 w-4" /></Link></Button>
          </div>
        </section>
      </main>
    </div>
  );
}
