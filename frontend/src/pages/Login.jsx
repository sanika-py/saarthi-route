import { Navigate } from "react-router-dom";
import { Show, SignIn, SignUp } from "@clerk/react";

const Frame = ({ children }) => (
  <section className="flex w-full flex-col items-center gap-6 sa-enter" data-testid="screen-sign-in">
    <div className="text-center">
      <p className="text-sa-section font-bold tracking-tight">SAARTHI</p>
      <p className="text-sa-caption text-sa-muted-strong">Emergency Intelligence &amp; Coordination System</p>
    </div>
    {children}
    <p className="max-w-sm text-center text-sa-caption text-sa-muted-strong">
      New accounts have no access until an administrator assigns a role.
    </p>
  </section>
);

export default function Login() {
  return (
    <Frame>
      <Show when="signed-in"><Navigate to="/console" replace /></Show>
      <SignIn routing="path" path="/sign-in" signUpUrl="/sign-up" withSignUp />
    </Frame>
  );
}

export function Register() {
  return (
    <Frame>
      <SignUp routing="path" path="/sign-up" signInUrl="/sign-in" />
    </Frame>
  );
}
