"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, FolderKanban, Plus, History, Settings, FileUp, Wand2 } from "lucide-react";
import { Sidebar } from "@/components/Sidebar";
import { ThemeToggle } from "@/components/ThemeToggle";
import { cn } from "@/lib/utils";

const MOBILE_NAV = [
  { href: "/overview", label: "Overview", icon: LayoutDashboard },
  { href: "/projects", label: "Projects", icon: FolderKanban },
  { href: "/projects/new", label: "New", icon: Plus },
  { href: "/configure", label: "Configure", icon: Wand2 },
  { href: "/history", label: "History", icon: History },
  { href: "/response", label: "Response", icon: FileUp },
  { href: "/settings", label: "Settings", icon: Settings },
];

function crumb(pathname: string): string {
  if (pathname.startsWith("/overview")) return "Overview";
  if (pathname === "/projects/new") return "Projects / New";
  if (pathname.startsWith("/projects")) return "Projects";
  if (pathname.startsWith("/configure")) return "Configure existing";
  if (pathname.startsWith("/history")) return "History";
  if (pathname.startsWith("/response")) return "Response import";
  if (pathname.startsWith("/settings")) return "Settings";
  return "";
}

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Slim utility bar — breadcrumb (not the page title) + theme toggle. Page title lives in PageHeader. */}
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-border/70 bg-background/70 px-5 backdrop-blur-xl">
          <span className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{crumb(pathname)}</span>
          <ThemeToggle />
        </header>

        {/* Mobile nav (sidebar hidden < md) */}
        <nav className="flex gap-1 overflow-x-auto border-b border-border/70 px-3 py-2 md:hidden">
          {MOBILE_NAV.map((n) => {
            const active = pathname === n.href;
            return (
              <Link
                key={n.href}
                href={n.href}
                className={cn(
                  "flex items-center gap-1.5 whitespace-nowrap rounded-md px-3 py-1.5 text-xs",
                  active ? "bg-primary/15 text-primary" : "text-muted-foreground"
                )}
              >
                <n.icon className="h-3.5 w-3.5" />
                {n.label}
              </Link>
            );
          })}
        </nav>

        <main className="mx-auto w-full max-w-6xl flex-1 px-5 py-8">{children}</main>
      </div>
    </div>
  );
}
