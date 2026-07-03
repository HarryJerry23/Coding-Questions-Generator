"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, FolderKanban, Plus, History, Settings, Sparkles, User, FileUp, Wand2 } from "lucide-react";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/overview", label: "Overview", icon: LayoutDashboard },
  { href: "/projects", label: "Projects", icon: FolderKanban },
  { href: "/projects/new", label: "New Project", icon: Plus },
  { href: "/configure", label: "Configure existing", icon: Wand2 },
  { href: "/history", label: "History", icon: History },
  { href: "/response", label: "Response import", icon: FileUp },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();
  return (
    <aside className="hidden w-60 shrink-0 flex-col border-r border-border/70 bg-card/40 backdrop-blur-xl md:flex">
      <Link href="/" className="flex h-14 items-center gap-2 border-b border-border/70 px-5">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-primary to-accent text-primary-foreground shadow-glow">
          <Sparkles className="h-4 w-4" />
        </span>
        <span className="text-sm font-semibold tracking-tight">Content Pipeline</span>
      </Link>

      <nav className="flex-1 space-y-1 px-3 py-2">
        {NAV.map((item) => {
          const active =
            item.href === "/projects"
              ? pathname === "/projects" || (pathname.startsWith("/projects/") && pathname !== "/projects/new")
              : pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-2.5 rounded-md px-3 py-2 text-sm transition-colors",
                active
                  ? "bg-primary/15 text-primary"
                  : "text-muted-foreground hover:bg-muted/60 hover:text-foreground"
              )}
            >
              <item.icon className="h-4 w-4" />
              {item.label}
            </Link>
          );
        })}
      </nav>

      {/* Reserved for future auth / user menu (multi-user-ready) */}
      <div className="border-t border-border/70 px-3 py-3">
        <div className="flex items-center gap-2.5 rounded-md px-3 py-2 text-sm text-muted-foreground">
          <span className="flex h-7 w-7 items-center justify-center rounded-full bg-muted">
            <User className="h-3.5 w-3.5" />
          </span>
          <span className="text-xs">Single-tenant · sign-in coming soon</span>
        </div>
      </div>
    </aside>
  );
}
