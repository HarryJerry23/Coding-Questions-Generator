export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export type SSEEvent = { event: string; data: any };

/** POST a JSON body and stream back Server-Sent Events (EventSource can't POST). */
export async function* postStream(
  path: string,
  body: unknown,
  signal?: AbortSignal
): AsyncGenerator<SSEEvent> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  if (!res.ok || !res.body) {
    let detail = "";
    try {
      detail = (await res.clone().json()).detail || "";
    } catch {}
    throw new Error(detail || `Request failed: ${res.status} ${res.statusText}`);
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    // SSE frames are separated by a blank line (\n\n or \r\n\r\n).
    let idx = buf.search(/\r?\n\r?\n/);
    while (idx >= 0) {
      const frame = buf.slice(0, idx);
      buf = buf.slice(idx + (buf[idx] === "\r" ? 4 : 2));
      const evt = parseFrame(frame);
      if (evt) yield evt;
      idx = buf.search(/\r?\n\r?\n/);
    }
  }
}

function parseFrame(frame: string): SSEEvent | null {
  let event = "message";
  let data = "";
  for (const line of frame.split(/\r?\n/)) {
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) data += line.slice(5).trim();
  }
  if (!data) return null;
  try {
    return { event, data: JSON.parse(data) };
  } catch {
    return { event, data };
  }
}

export async function apiPost<T = any>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`POST ${path} failed: ${res.status}`);
  return res.json();
}

export async function apiGet<T = any>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(`GET ${path} failed: ${res.status}`);
  return res.json();
}

export type ProjectSummary = {
  id: string;
  name: string;
  num_questions: number;
  completed: number;
  questions: { index: number; status: string; use_case_title?: string; last_run_id?: string }[];
};

export type RunRecord = {
  run_id: string;
  project_id: string;
  q_index: number;
  toughness: string;
  use_case_title: string;
  status: string;
  node_sequence: { node: string; data: any }[];
  gate_decisions: any[];
  output_dir: string;
  bundle_zip_path: string;
  errors: string[];
  usage?: { prompt_tokens: number; completion_tokens: number; total_tokens: number; calls?: number; cost_usd: number };
  ended_at?: string;
};

export type RunSummary = {
  run_id: string;
  project_id: string;
  q_index: number;
  use_case_title: string;
  toughness: string;
  status: string;
  ended_at: string;
};

export type Usage = {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  calls?: number;
  cost_usd: number;
};

export type UsageResponse = {
  pipeline: Usage & { runs: number };
  account: { usage?: number; limit?: number | null; limit_remaining?: number | null; is_free_tier?: boolean; error?: string } | null;
};

export const listProjects = () => apiGet<{ projects: ProjectSummary[] }>("/projects");
export const listAllRuns = () => apiGet<{ runs: RunSummary[] }>("/runs");
export const getUsage = () => apiGet<UsageResponse>("/usage");

async function postForm<T = any>(path: string, form: FormData): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { method: "POST", body: form });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail || detail;
    } catch {}
    throw new Error(`${path} failed: ${detail}`);
  }
  return res.json();
}

export type IngestResult = { session_id: string; py_path: string; md_path: string; chunks: any };
export function ingestSession(sessionId: string, sessionNumber: number, py: File, md: File) {
  const fd = new FormData();
  fd.set("session_id", sessionId);
  fd.set("session_number", String(sessionNumber));
  fd.set("py_file", py);
  fd.set("md_file", md);
  return postForm<IngestResult>("/ingest", fd);
}

export function parseResponseZip(file: File) {
  const fd = new FormData();
  fd.set("file", file);
  return postForm<{ questions: any[] }>("/response/parse", fd);
}
export const remapTestCases = (response_test_cases: any[], local_test_cases: any[]) =>
  apiPost<{ test_cases: any[]; escaped: string }>("/response/remap", { response_test_cases, local_test_cases });
export type RunQuota = { used: number; limit: number; unlimited: boolean; remaining: number | null };
export const getRunQuota = (id: string, q: number | string) =>
  apiGet<RunQuota>(`/projects/${id}/questions/${q}/quota`);
export const getRuns = (id: string) => apiGet<{ runs: RunRecord[] }>(`/projects/${id}/runs`);
export const getRunRecord = (id: string, runId: string) =>
  apiGet<RunRecord>(`/projects/${id}/runs/${runId}`);
