import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, LockKeyhole } from "lucide-react";
import { login, storeSession } from "../api/client";
import { Button } from "../components/ui/Button";
import { Field } from "../components/ui/Field";
import { GlassPanel } from "../components/ui/GlassPanel";

export default function Login() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setPending(true);
    try {
      storeSession(await login(email, password));
      navigate("/", { replace: true });
    } catch (err: any) {
      setError(err.message || "Unable to sign in.");
    } finally {
      setPending(false);
    }
  };

  return (
    <main className="grid min-h-screen place-items-center px-4 py-10">
      <GlassPanel strong className="w-full max-w-md p-8 shadow-2xl shadow-indigo-500/10">
        <div className="mb-7 flex items-center gap-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 via-blue-600 to-purple-600 text-base font-black tracking-wider text-white shadow-lg shadow-blue-500/25">
            WIP
          </div>
          <div>
            <h1 className="text-2xl font-black text-obsidian-900 dark:text-white">Welcome back</h1>
            <p className="text-xs font-medium text-obsidian-400">Sign in to Website Intelligence console.</p>
          </div>
        </div>
        <form className="space-y-4" onSubmit={submit}>
          <Field label="Email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" required />
          <Field label="Password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" required />
          {error ? <p className="rounded-2xl bg-rose-500/10 p-3 text-xs font-bold text-rose-700 dark:text-rose-300">{error}</p> : null}
          <Button className="w-full rounded-xl bg-blue-600 text-white font-bold" variant="primary" disabled={pending} icon={<ArrowRight aria-hidden className="h-4 w-4" />}>
            {pending ? "Signing in..." : "Sign in"}
          </Button>
        </form>
        <p className="mt-6 text-center text-xs font-medium text-obsidian-500">
          New workspace? <Link className="font-extrabold text-blue-600 hover:underline" to="/register">Create an account</Link>
        </p>
      </GlassPanel>
    </main>
  );
}
