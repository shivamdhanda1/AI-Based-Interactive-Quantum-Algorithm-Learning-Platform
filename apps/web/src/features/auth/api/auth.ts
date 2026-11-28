import { randomBytes, scryptSync, timingSafeEqual } from "node:crypto";

import { PrismaClient, type Role } from "@prisma/client";
import { SignJWT } from "jose";
import NextAuth, { type DefaultSession, type NextAuthConfig } from "next-auth";
import Credentials from "next-auth/providers/credentials";
import { z } from "zod";

declare module "next-auth" {
  interface User {
    id: string;
    role: Role;
  }

  interface Session {
    user: {
      id: string;
      role: Role;
    } & DefaultSession["user"];
  }
}

export const DEFAULT_ENGINE_JWT_TTL_SECONDS = 60;
export const MAX_ENGINE_JWT_TTL_SECONDS = 300;
export const ENGINE_JWT_ISSUER = "quantum-web";
export const ENGINE_JWT_AUDIENCE = "quantum-engine";

export type ApiErrorShape = {
  error: {
    code: string;
    message: string;
    details?: Record<string, unknown>;
  };
};

export type EngineJwtClaims = {
  userId: string;
  email: string;
  role: Role;
};

export class AuthError extends Error {
  readonly code: string;
  readonly status: number;
  readonly details?: Record<string, unknown>;

  constructor(
    code: string,
    message: string,
    status: number,
    details?: Record<string, unknown>,
  ) {
    super(message);
    this.name = "AuthError";
    this.code = code;
    this.status = status;
    this.details = details;
  }

  toResponseBody(): ApiErrorShape {
    return {
      error: {
        code: this.code,
        message: this.message,
        ...(this.details ? { details: this.details } : {}),
      },
    };
  }
}

const credentialsSchema = z.object({
  email: z.string().trim().email(),
  password: z.string().min(1),
});

const globalForPrisma = globalThis as unknown as {
  prisma?: PrismaClient;
};

function getPrismaClient(): PrismaClient {
  if (!globalForPrisma.prisma) {
    globalForPrisma.prisma = new PrismaClient();
  }
  return globalForPrisma.prisma;
}

export function getAuthSecret(): string {
  const secret = process.env.AUTH_SECRET;
  if (!secret || secret.length < 32) {
    throw new AuthError(
      "AUTH_CONFIG_ERROR",
      "AUTH_SECRET environment variable must be set and at least 32 characters",
      500,
    );
  }
  return secret;
}

export function getEngineJwtSecret(): Uint8Array {
  const secret = process.env.ENGINE_JWT_SECRET;
  if (!secret || secret.length < 32) {
    throw new AuthError(
      "AUTH_CONFIG_ERROR",
      "ENGINE_JWT_SECRET environment variable must be set and at least 32 characters",
      500,
    );
  }
  return new TextEncoder().encode(secret);
}

export function hashPassword(password: string): string {
  const salt = randomBytes(16).toString("hex");
  const derived = scryptSync(password, salt, 64).toString("hex");
  return `scrypt:${salt}:${derived}`;
}

export function verifyPassword(password: string, storedHash: string): boolean {
  const parts = storedHash.split(":");
  if (parts.length !== 3 || parts[0] !== "scrypt") {
    return false;
  }
  const [, salt, expectedHex] = parts;
  if (!salt || !expectedHex) {
    return false;
  }
  const expectedBuf = Buffer.from(expectedHex, "hex");
  const actualBuf = scryptSync(password, salt, 64);
  if (expectedBuf.length !== actualBuf.length) {
    return false;
  }
  return timingSafeEqual(expectedBuf, actualBuf);
}

export const authConfig: NextAuthConfig = {
  session: {
    strategy: "jwt",
    maxAge: 60 * 60 * 24,
  },
  pages: {
    signIn: "/",
  },
  providers: [
    Credentials({
      credentials: {
        email: { label: "Email", type: "email" },
        password: { label: "Password", type: "password" },
      },
      async authorize(rawCredentials) {
        const parsed = credentialsSchema.safeParse(rawCredentials);
        if (!parsed.success) {
          return null;
        }
        const prisma = getPrismaClient();
        const user = await prisma.user.findUnique({
          where: { email: parsed.data.email.toLowerCase() },
        });
        if (!user?.passwordHash) {
          return null;
        }
        if (!verifyPassword(parsed.data.password, user.passwordHash)) {
          return null;
        }
        return {
          id: user.id,
          email: user.email,
          name: user.name,
          role: user.role,
        };
      },
    }),
  ],
  callbacks: {
    jwt({ token, user }) {
      if (user) {
        token.userId = user.id;
        token.role = user.role;
      }
      return token;
    },
    session({ session, token }) {
      if (typeof token.userId === "string") {
        session.user.id = token.userId;
      }
      if (token.role === "student" || token.role === "instructor") {
        session.user.role = token.role;
      }
      return session;
    },
  },
};

export const { handlers, auth, signIn, signOut } = NextAuth(authConfig);

/** Sign a short-lived HS256 JWT for server-to-server Web -> Engine calls. */
export async function signEngineJwt(
  claims: EngineJwtClaims,
  ttlSeconds: number = DEFAULT_ENGINE_JWT_TTL_SECONDS,
): Promise<string> {
  if (!Number.isInteger(ttlSeconds) || ttlSeconds < 1 || ttlSeconds > MAX_ENGINE_JWT_TTL_SECONDS) {
    throw new AuthError(
      "INVALID_TTL",
      `Engine JWT TTL must be an integer between 1 and ${MAX_ENGINE_JWT_TTL_SECONDS} seconds`,
      400,
    );
  }
  const secretKey = getEngineJwtSecret();
  return new SignJWT({
    email: claims.email,
    role: claims.role,
  })
    .setProtectedHeader({ alg: "HS256", typ: "JWT" })
    .setSubject(claims.userId)
    .setIssuer(ENGINE_JWT_ISSUER)
    .setAudience(ENGINE_JWT_AUDIENCE)
    .setIssuedAt()
    .setExpirationTime(`${ttlSeconds}s`)
    .sign(secretKey);
}

/** Mint an Engine Bearer token from the active NextAuth session. */
export async function mintEngineJwtForSession(): Promise<string> {
  const session = await auth();
  if (!session?.user?.id || !session.user.email) {
    throw new AuthError("UNAUTHORIZED", "Authentication required", 401);
  }
  return signEngineJwt({
    userId: session.user.id,
    email: session.user.email,
    role: session.user.role,
  });
}
