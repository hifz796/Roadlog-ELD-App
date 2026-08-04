import { FormEvent, useState } from "react";
import { Button } from "../../components/ui/Button";
import { Field, Input, Spinner } from "../../components/ui/Primitives";

export interface TripFormValues {
  current_location: string;
  pickup_location: string;
  dropoff_location: string;
  current_cycle_used_hrs: number;
}

export default function TripForm({
  initial,
  onSubmit,
  busy,
  error,
  collapsedByDefault = false,
}: {
  initial?: Partial<TripFormValues>;
  onSubmit: (values: TripFormValues) => void;
  busy: boolean;
  error?: string;
  collapsedByDefault?: boolean;
}) {
  const [expanded, setExpanded] = useState(!collapsedByDefault);
  const [values, setValues] = useState<TripFormValues>({
    current_location: initial?.current_location || "",
    pickup_location: initial?.pickup_location || "",
    dropoff_location: initial?.dropoff_location || "",
    current_cycle_used_hrs: initial?.current_cycle_used_hrs ?? 0,
  });

  function set<K extends keyof TripFormValues>(key: K, val: TripFormValues[K]) {
    setValues((v) => ({ ...v, [key]: val }));
  }

  function submit(e: FormEvent) {
    e.preventDefault();
    onSubmit(values);
    setExpanded(false);
  }

  if (!expanded) {
    return (
      <div className="flex flex-wrap items-center gap-3 bg-white rounded-2xl shadow-soft border border-blue/10 px-5 py-3">
        <SummaryChip label="From" value={values.current_location} />
        <SummaryChip label="Pickup" value={values.pickup_location} />
        <SummaryChip label="Drop-off" value={values.dropoff_location} />
        <SummaryChip label="Cycle used" value={`${values.current_cycle_used_hrs} h`} />
        <div className="ml-auto">
          <Button variant="secondary" size="sm" onClick={() => setExpanded(true)}>
            Edit trip
          </Button>
        </div>
      </div>
    );
  }

  return (
    <form
      onSubmit={submit}
      className="bg-white rounded-2xl shadow-soft border border-blue/10 p-5 lg:p-6"
    >
      <div className="flex items-center justify-between mb-4">
        <h2 className="font-display font-bold text-navy text-lg">Plan a trip</h2>
        {collapsedByDefault === false && null}
      </div>
      <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-x-4">
        <Field label="Current location">
          <Input
            placeholder="e.g. Richmond, VA"
            value={values.current_location}
            onChange={(e) => set("current_location", e.target.value)}
            required
          />
        </Field>
        <Field label="Pickup location">
          <Input
            placeholder="e.g. Baltimore, MD"
            value={values.pickup_location}
            onChange={(e) => set("pickup_location", e.target.value)}
            required
          />
        </Field>
        <Field label="Drop-off location">
          <Input
            placeholder="e.g. Newark, NJ"
            value={values.dropoff_location}
            onChange={(e) => set("dropoff_location", e.target.value)}
            required
          />
        </Field>
        <Field label="Current cycle used (hrs)">
          <Input
            type="number"
            min={0}
            max={70}
            step={0.25}
            value={values.current_cycle_used_hrs}
            onChange={(e) => set("current_cycle_used_hrs", Number(e.target.value))}
            required
          />
        </Field>
      </div>
      {error && <p className="text-rose-600 text-sm mb-3">{error}</p>}
      <div className="flex items-center gap-3">
        <Button type="submit" disabled={busy}>
          <span className="inline-flex items-center gap-2">
            {busy && <Spinner className="border-white/60" />}
            {busy ? "Building schedule…" : "Generate route & logs"}
          </span>
        </Button>
        <p className="text-xs text-navy/50">
          Assumes a 70-hr/8-day property-carrying driver, 1 hr each for pickup/drop-off, fueling every ≤1,000 mi.
        </p>
      </div>
    </form>
  );
}

function SummaryChip({ label, value }: { label: string; value: string }) {
  return (
    <div className="text-sm">
      <span className="text-navy/45 mr-1.5">{label}:</span>
      <span className="font-semibold text-navy">{value || "—"}</span>
    </div>
  );
}
