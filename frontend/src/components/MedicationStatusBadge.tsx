import type { MedicationStatus } from "../lib/medicationsApi";

const LABELS: Record<MedicationStatus, string> = {
  active: "Active",
  completed: "Completed",
  discontinued: "Discontinued",
  unconfirmed: "Unconfirmed",
};

/**
 * One of the four medication states (Task 2.2's active / completed / discontinued /
 * unconfirmed). The colour is carried by the class, not chosen here.
 */
export function MedicationStatusBadge({ status }: { status: MedicationStatus }) {
  return <span className={`med-status med-status-${status}`}>{LABELS[status]}</span>;
}
