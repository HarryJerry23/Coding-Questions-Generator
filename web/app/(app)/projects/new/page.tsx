"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Plus } from "lucide-react";
import { apiPost } from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Field } from "@/components/ui/input";
import { PageHeader } from "@/components/PageHeader";

export default function NewProject() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [n, setN] = useState(1);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  async function create() {
    setBusy(true);
    setErr("");
    try {
      const p = await apiPost<{ id: string }>("/projects", { name, num_questions: n });
      router.push(`/projects/${p.id}`);
    } catch (e: any) {
      setErr(e.message || "Failed to create project");
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-md space-y-5">
      <PageHeader title="New project" description="Generate each question through the agentic pipeline." />
      <Card className="space-y-4">
        <Field label="Project name">
          <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Tool-calling week 3" />
        </Field>
        <Field label="Number of questions">
          <Input type="number" min={1} max={20} value={n} onChange={(e) => setN(parseInt(e.target.value || "1", 10))} />
        </Field>
        {err && <p className="text-sm text-bad">{err}</p>}
        <Button onClick={create} disabled={busy || !name} className="w-full">
          <Plus className="h-4 w-4" /> {busy ? "Creating…" : "Create & open"}
        </Button>
      </Card>
    </div>
  );
}
