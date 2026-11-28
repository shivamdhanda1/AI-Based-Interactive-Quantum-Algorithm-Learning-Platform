export {
  handlers,
  auth,
  signIn,
  signOut,
  signEngineJwt,
  mintEngineJwtForSession,
  hashPassword,
  verifyPassword,
  getAuthSecret,
  getEngineJwtSecret,
  AuthError,
  authConfig,
  DEFAULT_ENGINE_JWT_TTL_SECONDS,
  MAX_ENGINE_JWT_TTL_SECONDS,
  ENGINE_JWT_ISSUER,
  ENGINE_JWT_AUDIENCE,
} from "./api/auth";

export type {
  ApiErrorShape,
  EngineJwtClaims,
} from "./api/auth";
