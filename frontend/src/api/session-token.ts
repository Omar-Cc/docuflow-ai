/**
 * D03 compliant in-memory JWT storage.
 *
 * - Never writes JWT tokens to localStorage, sessionStorage, or cookies.
 * - Initial TTL is 15 minutes (900s), without refresh token.
 * - Logout clears memory immediately and triggers TanStack Query cache reset.
 */

export interface InMemorySessionToken {
  readonly accessToken: string;
  readonly issuedAtMs: number;
  readonly expiresAtMs: number;
}

class MemoryTokenStore {
  private current: InMemorySessionToken | null = null;

  get(): InMemorySessionToken | null {
    if (!this.current) {
      return null;
    }
    if (Date.now() >= this.current.expiresAtMs) {
      this.current = null;
      return null;
    }
    return this.current;
  }

  getAccessToken(): string | null {
    return this.get()?.accessToken ?? null;
  }

  getRemainingMs(): number {
    const token = this.get();
    if (!token) {
      return 0;
    }
    return Math.max(0, token.expiresAtMs - Date.now());
  }

  hasValidToken(): boolean {
    return this.get() !== null;
  }

  set(accessToken: string, expiresInSeconds = 900): InMemorySessionToken {
    const issuedAtMs = Date.now();
    const safeTtlSeconds = Math.max(1, expiresInSeconds);
    this.current = {
      accessToken,
      issuedAtMs,
      expiresAtMs: issuedAtMs + safeTtlSeconds * 1000,
    };
    return this.current;
  }

  clear(): void {
    this.current = null;
  }
}

export const sessionTokenStore = new MemoryTokenStore();
