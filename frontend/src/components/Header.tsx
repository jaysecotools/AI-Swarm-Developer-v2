import { Link, useLocation } from "react-router-dom";

export default function Header() {
  const { pathname } = useLocation();
  return (
    <header className="border-b border-ink-700 bg-ink-900/80 backdrop-blur sticky top-0 z-10">
      <div className="max-w-[1600px] mx-auto px-6 h-14 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2">
          <div className="w-6 h-6 rounded bg-accent-500 flex items-center justify-center text-ink-900 font-bold text-xs">
            S
          </div>
          <span className="font-medium text-white">AI Swarm Developer</span>
          <span className="text-xs text-slate-500 font-mono ml-1">v2.1</span>
        </Link>
        <nav className="flex items-center gap-1 text-sm">
          <NavLink to="/" active={pathname === "/"}>New</NavLink>
          <NavLink to="/runs" active={pathname.startsWith("/runs")}>Runs</NavLink>
        </nav>
      </div>
    </header>
  );
}

function NavLink({ to, active, children }: { to: string; active: boolean; children: React.ReactNode }) {
  return (
    <Link
      to={to}
      className={`px-3 py-1.5 rounded transition-colors ${
        active ? "bg-ink-700 text-white" : "text-slate-400 hover:text-white"
      }`}
    >
      {children}
    </Link>
  );
}