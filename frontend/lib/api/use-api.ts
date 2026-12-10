// Hook que expõe o ApiClient com o token da sessão do NextAuth.

"use client";

import { useSession } from "next-auth/react";
import { useMemo } from "react";

import { ApiClient } from "./client";
import { ApiEndpoints } from "./endpoints";

export function useApi(): ApiEndpoints {
  const { data: session } = useSession();
  const api = useMemo(() => {
    const client = new ApiClient({
      getToken: async () => (session?.user as { accessToken?: string } | undefined)?.accessToken ?? null,
    });
    return new ApiEndpoints(client);
  }, [session]);
  return api;
}
