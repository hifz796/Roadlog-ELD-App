import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { Button } from "../../components/ui/Button";
import { Card, Field, Input } from "../../components/ui/Primitives";
import GoogleSignInButton from "./GoogleSignInButton";

export default function Login() {
  const { login, loginWithGoogle } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(username, password);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed.");
    } finally {
      setBusy(false);
    }
  }

  async function onGoogleCredential(credential: string) {
    setError("");
    try {
      await loginWithGoogle(credential);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Google sign-in failed.");
    }
  }

  return (
    <div className="min-h-screen bg-navy flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <h1 className="font-display text-3xl font-extrabold text-white">RoadLog ELD</h1>
          <p className="text-blue-light mt-1 text-sm">Hours-of-Service trip &amp; log planner</p>
        </div>
        <Card className="p-8">
          <h2 className="font-display text-xl font-bold text-navy mb-6">Sign in</h2>
          <form onSubmit={onSubmit}>
            <Field label="Username">
              <Input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                autoComplete="username"
                required
              />
            </Field>
            <Field label="Password">
              <Input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                required
              />
            </Field>
            {error && <p className="text-rose-600 text-sm mb-4">{error}</p>}
            <Button type="submit" className="w-full" disabled={busy}>
              {busy ? "Signing in…" : "Sign in"}
            </Button>
          </form>
          <GoogleSignInButton onCredential={onGoogleCredential} />
          <p className="text-sm text-navy/60 mt-6 text-center">
            New driver?{" "}
            <Link to="/signup" className="text-blue font-semibold hover:underline">
              Create an account
            </Link>
          </p>
        </Card>
        <p className="text-center text-xs text-blue-light/70 mt-6">
          Admin accounts are provisioned by dispatch — use your assigned admin credentials.
        </p>
      </div>
    </div>
  );
}
