import { Link } from "react-router-dom";

type JourneyStep = "find" | "identify" | "register" | "passport";

const steps: { id: JourneyStep; label: string; path: string }[] = [
  { id: "find", label: "Find", path: "/registry" },
  { id: "identify", label: "Identify", path: "/find-dog" },
  { id: "register", label: "Register", path: "/report" },
  { id: "passport", label: "Care passport", path: "/registry" },
];

export function RegistryJourney({ active, passportPath = "/registry" }: { active: JourneyStep; passportPath?: string }) {
  const journeySteps = steps.map((step) =>
    step.id === "passport" ? { ...step, path: passportPath } : step,
  );

  return (
    <nav className="registry-journey" aria-label="Street-dog registry journey">
      <ol>
        {journeySteps.map((step, index) => (
          <li className={step.id === active ? "registry-journey-active" : undefined} key={step.id}>
            {step.id === active ? (
              <span aria-current="step">
                <span className="registry-journey-number" aria-hidden="true">{index + 1}</span>
                {step.label}
              </span>
            ) : (
              <Link to={step.path}>
                <span className="registry-journey-number" aria-hidden="true">{index + 1}</span>
                {step.label}
              </Link>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
}
