"use client";
import { useEffect, useState } from "react";
import { useTheme } from "next-themes";
import { API_BASE } from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Field, Select, Input } from "@/components/ui/input";
import { PageHeader } from "@/components/PageHeader";

const KEY = "cqg_settings";

export default function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const [defaultToughness, setDefaultToughness] = useState("EASY");
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
    try {
      const s = JSON.parse(localStorage.getItem(KEY) || "{}");
      if (s.defaultToughness) setDefaultToughness(s.defaultToughness);
    } catch {}
  }, []);

  function save(t: string) {
    setDefaultToughness(t);
    localStorage.setItem(KEY, JSON.stringify({ defaultToughness: t }));
  }

  return (
    <div className="max-w-xl space-y-6">
      <PageHeader title="Settings" description="Preferences (stored in your browser)." />

      <Card className="space-y-4">
        <Field label="Theme">
          <Select value={mounted ? theme : "dark"} onChange={(e) => setTheme(e.target.value)}>
            <option value="dark">Dark</option>
            <option value="light">Light</option>
          </Select>
        </Field>
        <Field label="Default toughness for new questions">
          <Select value={defaultToughness} onChange={(e) => save(e.target.value)}>
            <option>EASY</option>
            <option>MEDIUM</option>
            <option>HARD</option>
          </Select>
        </Field>
      </Card>

      <Card className="space-y-3">
        <h3 className="text-sm font-semibold">Backend</h3>
        <Field label="API base URL">
          <Input value={API_BASE} readOnly className="font-mono text-xs" />
        </Field>
        <p className="text-xs text-muted-foreground">
          Set via <code className="font-mono">NEXT_PUBLIC_API_BASE</code> in <code className="font-mono">.env.local</code>.
          Model &amp; pipeline config live in the backend <code className="font-mono">.env</code>.
        </p>
      </Card>

      <Card className="space-y-2">
        <h3 className="text-sm font-semibold">Multi-user</h3>
        <p className="text-sm text-muted-foreground">
          Single-tenant for now. Accounts &amp; per-user isolation are planned — the data layer is
          structured so sign-in can be added without migration.
        </p>
      </Card>
    </div>
  );
}
