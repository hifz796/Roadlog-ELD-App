import { MapContainer, TileLayer, Polyline, Marker, Popup, useMap } from "react-leaflet";
import L from "leaflet";
import { useEffect } from "react";
import type { Trip } from "../../lib/types";

// Fix default marker icons (Vite + Leaflet asset path issue)
const iconFor = (color: string) =>
  new L.DivIcon({
    className: "",
    html: `<div style="
      width:18px;height:18px;border-radius:50%;
      background:${color};border:3px solid white;
      box-shadow:0 2px 6px rgba(11,31,58,0.4);
    "></div>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9],
  });

const ICONS: Record<string, L.DivIcon> = {
  current: iconFor("#1E4B8F"),
  pickup: iconFor("#22c55e"),
  dropoff: iconFor("#ef4444"),
  fuel: iconFor("#f59e0b"),
  rest: iconFor("#5AA9E6"),
};

function FitBounds({ positions }: { positions: [number, number][] }) {
  const map = useMap();
  useEffect(() => {
    if (positions.length > 1) {
      map.fitBounds(positions, { padding: [40, 40] });
    } else if (positions.length === 1) {
      map.setView(positions[0], 10);
    }
  }, [positions, map]);
  return null;
}

export default function RouteMap({ trip }: { trip: Trip | null }) {
  if (!trip || !trip.route_geometry) {
    return (
      <div className="h-full w-full rounded-2xl bg-blue-pale flex items-center justify-center text-navy/50 text-sm">
        Submit a trip to see the route here.
      </div>
    );
  }

  const routeLatLngs: [number, number][] = trip.route_geometry.map(([lng, lat]) => [lat, lng]);
  const center: [number, number] = routeLatLngs[Math.floor(routeLatLngs.length / 2)] || [39, -98];

  return (
    <MapContainer center={center} zoom={6} className="rounded-2xl">
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <Polyline
        positions={routeLatLngs}
        pathOptions={{
          color: "#1E4B8F",
          weight: 5,
          opacity: 0.85,
          dashArray: trip.route_is_approximate ? "10 8" : undefined,
        }}
      />
      <FitBounds positions={routeLatLngs} />
      {trip.stops.map((stop, i) => (
        <Marker key={i} position={[stop.lat, stop.lng]} icon={ICONS[stop.type] || ICONS.rest}>
          <Popup>
            <strong className="font-display">{stop.label}</strong>
            {stop.duration_hours !== undefined && (
              <div className="text-xs mt-1">Duration: {stop.duration_hours} h</div>
            )}
          </Popup>
        </Marker>
      ))}
    </MapContainer>
  );
}
