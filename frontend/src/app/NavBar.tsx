import { Link, useNavigate } from "react-router-dom";
import { useState } from "react";
import { useAuth } from "../context/AuthContext";
import { useSettings } from "../context/SettingsContext";
import { Toggle } from "../components/ui/Primitives";
import { Button } from "../components/ui/Button";

export default function NavBar() {
  const { user, logout } = useAuth();
  const { highContrast, toggleHighContrast } = useSettings();
  const [settingsOpen, setSettingsOpen] = useState(false);
  const navigate = useNavigate();

  return (
    <header className="bg-navy text-white sticky top-0 z-40">
      <div className="max-w-7xl mx-auto px-5 py-3 flex items-center gap-4">
        <Link to="/" className="font-display font-extrabold text-lg tracking-tight">
          RoadLog<span className="text-blue-light"> ELD</span>
        </Link>

        {user?.role === "admin" && (
          <nav className="flex items-center gap-1 ml-4">
            <Link
              to="/admin"
              className="rounded-pill px-4 py-1.5 text-sm font-semibold hover:bg-white/10 transition-colors"
            >
              Admin panel
            </Link>
          </nav>
        )}

        <div className="ml-auto flex items-center gap-2 relative">
          {user && (
            <span className="text-sm text-white/70 mr-2 hidden sm:inline">
              {user.first_name || user.username} · {user.role}
            </span>
          )}
          <button
            onClick={() => setSettingsOpen((v) => !v)}
            aria-label="Settings"
            className="h-10 w-10 rounded-full hover:bg-white/10 flex items-center justify-center transition-colors"
          >
            ⚙️
          </button>
          {settingsOpen && (
            <div className="absolute right-0 top-12 bg-white text-navy rounded-2xl shadow-soft border border-blue/10 p-4 w-64">
              <p className="font-display font-bold text-sm mb-3">Settings</p>
              <div className="flex items-center justify-between">
                <span className="text-sm">High contrast mode</span>
                <Toggle checked={highContrast} onChange={toggleHighContrast} label="High contrast" />
              </div>
              <p className="text-xs text-navy/50 mt-2">
                Improves readability with a black background and bold accents.
              </p>
              {user && (
                <Button
                  variant="secondary"
                  size="sm"
                  className="w-full mt-4"
                  onClick={() => {
                    logout();
                    navigate("/login");
                  }}
                >
                  Log out
                </Button>
              )}
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
