import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import type { Trip, User } from "../../lib/types";
import { Card, Badge, Spinner } from "../../components/ui/Primitives";
import { Button } from "../../components/ui/Button";
import LogSheetViewer from "../logsheet/LogSheetViewer";

export default function AdminDashboard() {
  const [drivers, setDrivers] = useState<User[]>([]);
  const [selectedDriver, setSelectedDriver] = useState<User | null>(null);
  const [trips, setTrips] = useState<Trip[]>([]);
  const [loadingDrivers, setLoadingDrivers] = useState(true);
  const [loadingTrips, setLoadingTrips] = useState(false);
  const [viewingTripId, setViewingTripId] = useState<number | null>(null);

  useEffect(() => {
    api
      .get<User[]>("/auth/admin/drivers/")
      .then(({ data }) => setDrivers(data))
      .finally(() => setLoadingDrivers(false));
  }, []);

  function selectDriver(driver: User) {
    setSelectedDriver(driver);
    setLoadingTrips(true);
    api
      .get<Trip[]>(`/trips/admin/driver/${driver.id}/`)
      .then(({ data }) => setTrips(data))
      .finally(() => setLoadingTrips(false));
  }

  return (
    <div className="max-w-7xl mx-auto px-5 py-6">
      <h1 className="font-display font-extrabold text-2xl text-navy mb-1">Admin panel</h1>
      <p className="text-navy/50 text-sm mb-6">View every driver's trips and Hours-of-Service logs.</p>

      <div className="grid lg:grid-cols-[280px_1fr] gap-5">
        <Card className="p-4 h-fit">
          <h2 className="font-display font-bold text-sm uppercase tracking-wide text-navy/60 mb-3">
            Drivers ({drivers.length})
          </h2>
          {loadingDrivers ? (
            <Spinner />
          ) : (
            <ul className="space-y-1">
              {drivers.map((d) => (
                <li key={d.id}>
                  <button
                    onClick={() => selectDriver(d)}
                    className={`w-full text-left rounded-xl px-3 py-2 text-sm transition-colors ${
                      selectedDriver?.id === d.id
                        ? "bg-blue text-white font-semibold"
                        : "hover:bg-blue-pale text-navy"
                    }`}
                  >
                    {d.first_name || d.username} {d.last_name}
                    <div
                      className={`text-xs ${
                        selectedDriver?.id === d.id ? "text-white/70" : "text-navy/40"
                      }`}
                    >
                      {d.profile?.carrier_name || d.email}
                    </div>
                  </button>
                </li>
              ))}
              {drivers.length === 0 && <p className="text-sm text-navy/40">No drivers yet.</p>}
            </ul>
          )}
        </Card>

        <Card className="p-5">
          {!selectedDriver && (
            <p className="text-navy/50 text-sm">Select a driver to view their trips and log sheets.</p>
          )}
          {selectedDriver && (
            <>
              <h2 className="font-display font-bold text-lg text-navy mb-4">
                {selectedDriver.first_name || selectedDriver.username}'s trips
              </h2>
              {loadingTrips ? (
                <Spinner />
              ) : trips.length === 0 ? (
                <p className="text-sm text-navy/40">No trips recorded for this driver.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="text-left text-navy/50 border-b border-blue/10">
                        <th className="py-2 pr-4">Route</th>
                        <th className="py-2 pr-4">Distance</th>
                        <th className="py-2 pr-4">Status</th>
                        <th className="py-2 pr-4">Created</th>
                        <th className="py-2 pr-4">Logs</th>
                      </tr>
                    </thead>
                    <tbody>
                      {trips.map((t) => (
                        <tr key={t.id} className="border-b border-blue/5 last:border-0">
                          <td className="py-3 pr-4 font-semibold text-navy">
                            {t.pickup_location} → {t.dropoff_location}
                          </td>
                          <td className="py-3 pr-4 text-navy/60">
                            {t.total_distance_miles ? `${t.total_distance_miles.toFixed(0)} mi` : "—"}
                          </td>
                          <td className="py-3 pr-4">
                            <Badge tone={t.status === "scheduled" ? "green" : t.status === "failed" ? "red" : "amber"}>
                              {t.status}
                            </Badge>
                          </td>
                          <td className="py-3 pr-4 text-navy/60">
                            {new Date(t.created_at).toLocaleDateString()}
                          </td>
                          <td className="py-3 pr-4">
                            <Button
                              size="sm"
                              variant="secondary"
                              disabled={t.daily_log_ids.length === 0}
                              onClick={() => setViewingTripId(t.id)}
                            >
                              View ({t.daily_log_ids.length})
                            </Button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </Card>
      </div>

      {viewingTripId && <LogSheetViewer tripId={viewingTripId} onClose={() => setViewingTripId(null)} />}
    </div>
  );
}
