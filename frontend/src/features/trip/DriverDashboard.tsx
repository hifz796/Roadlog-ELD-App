import { useState } from "react";
import { api, extractErrorMessage } from "../../lib/api";
import type { Trip } from "../../lib/types";
import TripForm, { TripFormValues } from "../trip/TripForm";
import RouteMap from "../map/RouteMap";
import LogSheetViewer from "../logsheet/LogSheetViewer";
import { Button } from "../../components/ui/Button";
import { Badge, Card } from "../../components/ui/Primitives";

export default function DriverDashboard() {
  const [trip, setTrip] = useState<Trip | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [showLogs, setShowLogs] = useState(false);

  async function handleSubmit(values: TripFormValues) {
    setBusy(true);
    setError(undefined);
    try {
      const { data } = await api.post<Trip>("/trips/", values);
      setTrip(data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-7xl mx-auto px-5 py-6 space-y-5">
      <TripForm
        onSubmit={handleSubmit}
        busy={busy}
        error={error}
        initial={trip ? {
          current_location: trip.current_location,
          pickup_location: trip.pickup_location,
          dropoff_location: trip.dropoff_location,
          current_cycle_used_hrs: trip.current_cycle_used_hrs,
        } : undefined}
        collapsedByDefault={false}
      />

      {trip && (
        <div className="flex flex-wrap items-center gap-3">
          <Badge tone={trip.status === "scheduled" ? "green" : trip.status === "failed" ? "red" : "amber"}>
            {trip.status}
          </Badge>
          {trip.total_distance_miles !== null && (
            <span className="text-sm text-navy/60">
              {trip.total_distance_miles.toFixed(0)} mi · {trip.total_drive_duration_hours?.toFixed(1)} h driving
            </span>
          )}
          {trip.route_is_approximate && (
            <Badge tone="amber">Approximate route — routing service unavailable</Badge>
          )}
          <div className="ml-auto">
            <Button
              variant="secondary"
              onClick={() => setShowLogs(true)}
              disabled={trip.daily_log_ids.length === 0}
            >
              View log sheet{trip.daily_log_ids.length > 1 ? "s" : ""} ({trip.daily_log_ids.length})
            </Button>
          </div>
        </div>
      )}

      <Card className="h-[560px] overflow-hidden">
        <RouteMap trip={trip} />
      </Card>

      {trip?.stops && trip.stops.length > 0 && (
        <Card className="p-5">
          <h3 className="font-display font-bold text-navy mb-3">Stops &amp; rest points</h3>
          <ul className="space-y-2">
            {trip.stops.map((s, i) => (
              <li key={i} className="flex items-center justify-between text-sm border-b border-blue/5 last:border-0 pb-2">
                <span className="font-semibold text-navy">{s.label}</span>
                {s.duration_hours !== undefined && (
                  <span className="text-navy/50">{s.duration_hours} h</span>
                )}
              </li>
            ))}
          </ul>
        </Card>
      )}

      {showLogs && trip && <LogSheetViewer tripId={trip.id} onClose={() => setShowLogs(false)} />}
    </div>
  );
}
