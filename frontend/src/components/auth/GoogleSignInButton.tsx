"use client";

import * as React from "react";
import { GoogleLogin, type CredentialResponse } from "@react-oauth/google";
import { getGoogleClientId } from "@/lib/env";

interface GoogleSignInButtonProps {
  onCredential: (credential: string) => Promise<void>;
  onError: (message: string) => void;
  text?: "signin_with" | "signup_with" | "continue_with";
}

export function GoogleSignInButton({
  onCredential,
  onError,
  text = "continue_with",
}: GoogleSignInButtonProps) {
  const clientId = getGoogleClientId();
  const wrapperRef = React.useRef<HTMLDivElement | null>(null);
  const [buttonWidth, setButtonWidth] = React.useState(340);

  React.useEffect(() => {
    const node = wrapperRef.current;
    if (!node) return;

    const update = () => {
      const available = node.clientWidth - 16;
      setButtonWidth(Math.max(200, Math.min(400, Math.floor(available))));
    };

    update();

    if (typeof ResizeObserver === "undefined") {
      window.addEventListener("resize", update);
      return () => window.removeEventListener("resize", update);
    }

    const observer = new ResizeObserver(update);
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  if (!clientId) {
    return null;
  }

  const handleSuccess = async (response: CredentialResponse) => {
    if (!response.credential) {
      onError("Could not complete Google Sign-In. Please try again.");
      return;
    }
    try {
      await onCredential(response.credential);
    } catch (err) {
      onError(err instanceof Error ? err.message : "Google Sign-In failed.");
    }
  };

  return (
    <div
      ref={wrapperRef}
      className="relative mx-auto w-full max-w-[356px] rounded-xl border border-emerald-100 bg-white p-2 shadow-sm transition duration-200 hover:-translate-y-0.5 hover:border-emerald-200 hover:shadow-md active:translate-y-0"
    >
      <div
        className="absolute inset-x-8 top-0 h-px bg-emerald-200"
        aria-hidden="true"
      />
      <div className="relative flex min-h-11 items-center justify-center">
        <GoogleLogin
          onSuccess={handleSuccess}
          onError={() =>
            onError("Google Sign-In was cancelled or could not be completed.")
          }
          text={text}
          shape="rectangular"
          theme="outline"
          size="large"
          width={buttonWidth}
          logo_alignment="left"
        />
      </div>
    </div>
  );
}
