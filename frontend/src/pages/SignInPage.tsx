import { Link } from "react-router-dom";

export function SignInPage() {
  return (
    <div className="auth-screen">
      <section className="card auth-card sign-in-choice" aria-labelledby="sign-in-heading">
        <p className="eyebrow">Furever accounts</p>
        <h1 id="sign-in-heading" className="flow-heading">Sign in</h1>
        <p className="muted">Choose the account you use so we can take you to the right workspace.</p>
        <div className="sign-in-choice-grid">
          <Link className="sign-in-choice-card" to="/owner-login">
            <strong>Pet Dog account</strong>
            <span>Manage your Pet Dogs, photos, timeline, reminders, veterinary records, and AI assistant.</span>
            <span className="sign-in-choice-action">Continue to Pet Dogs →</span>
          </Link>
          <Link className="sign-in-choice-card" to="/veterinarian-portal">
            <strong>Veterinarian account</strong>
            <span>Open the veterinarian workspace for Pet Dogs whose owners have granted access.</span>
            <span className="sign-in-choice-action">Continue as veterinarian →</span>
          </Link>
        </div>
        <p className="auth-help">Street-dog searching, identification, sightings, and found reports do not require an account.</p>
        <Link className="btn btn-secondary auth-switch" to="/registry">Back to Registry</Link>
      </section>
    </div>
  );
}
