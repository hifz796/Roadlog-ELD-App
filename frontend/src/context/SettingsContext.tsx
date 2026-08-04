import { createContext, useContext, useEffect, useState, ReactNode } from "react";

interface SettingsContextValue {
  highContrast: boolean;
  toggleHighContrast: () => void;
}

const SettingsContext = createContext<SettingsContextValue | undefined>(undefined);

export function SettingsProvider({ children }: { children: ReactNode }) {
  const [highContrast, setHighContrast] = useState<boolean>(
    () => localStorage.getItem("hc_theme") === "1"
  );

  useEffect(() => {
    document.documentElement.classList.toggle("hc", highContrast);
    localStorage.setItem("hc_theme", highContrast ? "1" : "0");
  }, [highContrast]);

  return (
    <SettingsContext.Provider
      value={{ highContrast, toggleHighContrast: () => setHighContrast((v) => !v) }}
    >
      {children}
    </SettingsContext.Provider>
  );
}

export function useSettings() {
  const ctx = useContext(SettingsContext);
  if (!ctx) throw new Error("useSettings must be used within SettingsProvider");
  return ctx;
}
