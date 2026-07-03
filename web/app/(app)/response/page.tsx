"use client";
import { useState } from "react";
import { FileUp, Copy, Check } from "lucide-react";
import { parseResponseZip, remapTestCases } from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Textarea, Field } from "@/components/ui/input";
import { PageHeader } from "@/components/PageHeader";

type Q = { question_id: string; short_text: string; ide_session_ids: string[]; test_cases: any[] };

export default function ResponseImport() {
  const [questions, setQuestions] = useState<Q[] | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [pasted, setPasted] = useState<Record<number, string>>({});
  const [remapped, setRemapped] = useState<Record<number, string>>({});
  const [copied, setCopied] = useState<number | null>(null);

  async function onUpload(file: File) {
    setBusy(true);
    setErr("");
    setQuestions(null);
    try {
      const r = await parseResponseZip(file);
      setQuestions(r.questions);
    } catch (e: any) {
      setErr(e.message || "Failed to parse response.zip");
    } finally {
      setBusy(false);
    }
  }

  async function doRemap(i: number, q: Q) {
    try {
      const local = JSON.parse(pasted[i] || "[]");
      const arr = Array.isArray(local) ? local : local.test_cases || [];
      const r = await remapTestCases(q.test_cases, arr);
      setRemapped((m) => ({ ...m, [i]: r.escaped }));
    } catch (e: any) {
      setRemapped((m) => ({ ...m, [i]: `// error: ${e.message}` }));
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Response import"
        description="After loading questions to the portal, upload the returned response.zip to remap your test-case IDs to the real portal IDs."
      />

      <Card className="space-y-3">
        <Field label="Portal response.zip">
          <input
            type="file"
            accept=".zip"
            onChange={(e) => e.target.files?.[0] && onUpload(e.target.files[0])}
            className="block w-full text-sm file:mr-3 file:rounded-md file:border-0 file:bg-primary file:px-3 file:py-1.5 file:text-primary-foreground"
          />
        </Field>
        {busy && <p className="text-sm text-muted-foreground">Parsing…</p>}
        {err && <p className="text-sm text-bad">{err}</p>}
      </Card>

      {questions?.map((q, i) => (
        <Card key={i} className="space-y-3">
          <div className="flex items-center gap-2">
            <Badge tone="accent">Q{i + 1}</Badge>
            <h3 className="text-sm font-semibold">{q.short_text || q.question_id}</h3>
          </div>
          <div className="grid gap-2 text-xs">
            <div><span className="text-muted-foreground">question_id:</span> <span className="font-mono">{q.question_id}</span></div>
            <div><span className="text-muted-foreground">ide_session_ids:</span> <span className="font-mono">{q.ide_session_ids.join(", ")}</span></div>
            <div className="text-muted-foreground">{q.test_cases.length} portal test cases</div>
          </div>

          <Field label="Paste your local test cases JSON (array or {test_cases:[…]})">
            <Textarea
              rows={4}
              value={pasted[i] || ""}
              onChange={(e) => setPasted((m) => ({ ...m, [i]: e.target.value }))}
              placeholder='[ { "test_case_enum": "IMPORT_OS", ... } ]'
            />
          </Field>
          <Button variant="ghost" onClick={() => doRemap(i, q)} disabled={!pasted[i]}>
            Remap IDs
          </Button>

          {remapped[i] && (
            <div className="relative">
              <Button
                size="sm"
                variant="ghost"
                className="absolute right-2 top-2"
                onClick={() => {
                  navigator.clipboard.writeText(remapped[i]);
                  setCopied(i);
                  setTimeout(() => setCopied(null), 1200);
                }}
              >
                {copied === i ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
              </Button>
              <pre className="max-h-72 overflow-auto rounded-md border border-border bg-background p-3 text-xs font-mono">
                {remapped[i]}
              </pre>
            </div>
          )}
        </Card>
      ))}

      {questions && !questions.length && (
        <Card className="p-8 text-center text-sm text-muted-foreground">
          No questions found in the response.zip.
        </Card>
      )}
    </div>
  );
}
