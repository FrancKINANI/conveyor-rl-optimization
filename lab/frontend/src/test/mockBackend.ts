import { vi } from "vitest";

export interface MockResult {
  status?: number;
  body?: unknown;
}

export type MockHandler = (
  url: string,
  init?: RequestInit,
) => MockResult | undefined;

export interface FetchCall {
  url: string;
  method: string;
  body: unknown;
}

export function installMockFetch(handler: MockHandler) {
  const calls: FetchCall[] = [];
  const fn = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === "string" ? input : input.toString();
    const method = (init?.method ?? "GET").toUpperCase();
    let body: unknown = undefined;
    if (typeof init?.body === "string") {
      body = JSON.parse(init.body);
    }
    calls.push({ url, method, body });
    const result = handler(url, init) ?? {
      status: 404,
      body: {
        errors: [
          {
            code: "introuvable",
            champ: "",
            message: "Ressource introuvable.",
          },
        ],
      },
    };
    const status = result.status ?? 200;
    return {
      ok: status >= 200 && status < 300,
      status,
      json: async () => result.body,
    } as Response;
  });
  vi.stubGlobal("fetch", fn);
  return { calls, fn };
}
