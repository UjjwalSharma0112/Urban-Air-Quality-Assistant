"use client";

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
      onError(
        err instanceof Error ? err.message : "Google Sign-In failed."
      );
    }
  };

  return (
    <div className="flex justify-center">
      <GoogleLogin
        onSuccess={handleSuccess}
        onError={() => onError("Google Sign-In was cancelled or could not be completed.")}
        text={text}
        shape="rectangular"
        theme="outline"
        size="large"
        width="340"
      />
    </div>
  );
}
