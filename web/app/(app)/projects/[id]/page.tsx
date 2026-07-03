"use client";
import { use, useEffect, useState } from "react";
import Link from "next/link";
import { API_BASE, apiGet, apiPost } from "@/lib/api";
import { Badge, Button, Card, Field, Input } from "@/components/ui";
import { PageHeader } from "@/components/PageHeader";

type QMeta = { index: number; status?: string; use_case_title?: string; last_run_id?: string };
type ProjectResp = {
  meta: { id: string; name: string; num_questions: number; questions?: QMeta[] };
  completed_questions: number[];
};

export default function Dashboard({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [proj, setProj] = useState<ProjectResp | null>(null);
  const [resourceId, setResourceId] = useState("");
  const [zipTitle, setZipTitle] = useState("questions");
  const [testsUrl, setTestsUrl] = useState("");
  const [agg, setAgg] = useState<any>(null);
  const [err, setErr] = useState("");

  async function refresh() {
    try {
      setProj(await apiGet<ProjectResp>(`/projects/${id}`));
    } catch (e: any) {
      setErr(e.message);
    }
  }
  useEffect(() => {
    refresh();
  }, [id]);

  async function aggregate() {
    setErr("");
    try {
      setAgg(await apiPost(`/projects/${id}/aggregate`, {
        resource_id: resourceId,
        zip_title: zipTitle,
        tests_download_url: testsUrl,
      }));
    } catch (e: any) {
      setErr(e.message);
    }
  }

  if (!proj) return <p className="text-sm text-muted-foreground">{err || "Loading…"}</p>;
  const done = new Set(proj.completed_questions);

  return (
    <div className="space-y-6">
      <PageHeader
        title={proj.meta.name}
        description={`${proj.meta.num_questions} question(s) · ${done.size} completed`}
      />

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: proj.meta.num_questions }).map((_, q) => {
          const qm = (proj.meta.questions || []).find((x) => x.index === q) || ({} as QMeta);
          const st = qm.status || (done.has(q) ? "completed" : "not_started");
          const tone = st === "completed" ? "ok" : st === "failed" ? "bad" : "gray";
          return (
            <Card key={q} className="space-y-2">
              <div className="flex items-center justify-between">
                <div className="font-medium">Question {q + 1}</div>
                <Badge tone={tone}>{st.replace("_", " ")}</Badge>
              </div>
              {qm.use_case_title ? (
                <div className="text-xs text-muted-foreground">Use case: {qm.use_case_title}</div>
              ) : null}
              <div className="flex gap-2">
                <Link href={`/projects/${id}/questions/${q}`}>
                  <Button variant="ghost">{done.has(q) ? "Re-run" : "Generate"}</Button>
                </Link>
                {qm.last_run_id ? (
                  <Link href={`/projects/${id}/runs/${qm.last_run_id}`}>
                    <Button variant="ghost">View run</Button>
                  </Link>
                ) : null}
              </div>
            </Card>
          );
        })}
      </div>

      <Card className="space-y-3">
        <h2 className="text-sm font-semibold">Aggregate & download</h2>
        <p className="text-xs text-muted-foreground">
          Combines all completed questions into the portal JSON bundle + sheets.
        </p>
        <div className="grid gap-3 sm:grid-cols-3">
          <Field label="Resource ID (question_set_id)">
            <Input value={resourceId} onChange={(e) => setResourceId(e.target.value)} />
          </Field>
          <Field label="ZIP title">
            <Input value={zipTitle} onChange={(e) => setZipTitle(e.target.value)} />
          </Field>
          <Field label="Tests download URL">
            <Input value={testsUrl} onChange={(e) => setTestsUrl(e.target.value)} />
          </Field>
        </div>
        <div className="flex items-center gap-3">
          <Button onClick={aggregate} disabled={!resourceId || done.size === 0}>
            Aggregate ({done.size})
          </Button>
          {agg && (
            <>
              <a href={`${API_BASE}/projects/${id}/bundle.zip`}>
                <Button variant="ghost">Download bundle.zip</Button>
              </a>
              <a href={`${API_BASE}/projects/${id}/sheets.xlsx`}>
                <Button variant="ghost">Download sheets.xlsx</Button>
              </a>
            </>
          )}
        </div>
        {err && <p className="text-sm text-bad">{err}</p>}
      </Card>
    </div>
  );
}
